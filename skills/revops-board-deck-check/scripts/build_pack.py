#!/usr/bin/env python3
"""Build a QBR, board pack or board deck from the RevOps skills' output folders, with every number checked.

Each number placed in the pack is read from a source file and recorded as a claim. Before anything final is
written, check_claims.py re-reads the built pack.md and the source files and recomputes every claim. The build
fails closed: unless every claim is TRUE, totals foot, no metric has two values, no number lacks a source and
the narrative rules pass, it writes only build_failures.md and build_failures.json. Read-only on its inputs.
Standard library only.

    python3 build_pack.py --kind qbr --pipeline pipeline-forecast/ --revenue revenue/ \
        [--deal-desk ...] [--data-audit ...] [--icp ...] [--territories ...] [--commentary c.json] --out pack/
"""

import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_claims as cc  # noqa: E402
import revops_labels as rl  # noqa: E402  (shared with the other RevOps skills; keep the copies identical)

TEMPLATES = os.path.join(HERE, "..", "templates")
KINDS = ("qbr", "board_pack", "board_deck")
TITLES = cc.SECTION_TITLES
DEFAULTS = {"currency_symbol": "$", "summary_word_limit": 475, "percent_tolerance_pt": 0.5,
            "fiscal_year_start_month": 1, "small_sample_n": 30}
FINAL = ("pack.md", "deck.html", "claims.json", "claim_check.md", "claim_check_summary.json", "claim_results.csv",
         "pack_summary.json", "pack.pptx")
INPUTS = {"pipeline": ("pipeline_summary.json", "Pipeline forecast output"),
          "deal_desk": ("deal_desk_summary.json", "Deal desk output"),
          "data_audit": ("audit_summary.json", "Data audit output"),
          "icp": ("scored_prospects.csv", "ICP scoring output"),
          "territories": ("territories_summary.json", "Territories output"),
          "revenue": ("revenue_retention.csv", "Revenue CSVs"),
          "renewals": ("renewals_summary.json", "Renewals output")}
PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")
MARK = re.compile("\x01([A-Za-z0-9_]+)\x02")


class InputError(ValueError):
    pass


# ---------- formatting (half up, the same rule the checker applies) ----------

def fmt(x, kind, sym="$"):
    d = cc._dec(x)
    if kind == "money":
        a, sign = abs(d), "-" if d < 0 else ""
        if a >= Decimal(1000000):
            q = (a / Decimal(1000000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            return f"{sign}{sym}{q}M"
        if a >= Decimal(10000):
            q = (a / Decimal(1000)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
            return f"{sign}{sym}{q}k"
        return f"{sign}{sym}{a.quantize(Decimal(1), rounding=ROUND_HALF_UP):,}"
    if kind == "pct":
        return f"{d.quantize(Decimal(1), rounding=ROUND_HALF_UP)}%"
    if kind == "pct1":
        return f"{d.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%"
    if kind == "mult":
        return f"{d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}x"
    if kind == "count":
        return f"{d.quantize(Decimal(1), rounding=ROUND_HALF_UP):,}"
    raise ValueError(kind)


UNITS = {"money": "currency", "pct": "percent", "pct1": "percent", "mult": "multiple", "count": "number"}


class Numbers:
    """Every number the pack can show: read once from its source, with the claim that will check it."""

    def __init__(self, root, cfg, labels):
        self.root, self.cfg = root, cfg
        self.src = cc.Sources(root, labels)
        self.ccfg = {k: cfg[k] for k in ("percent_tolerance_pt", "fiscal_year_start_month", "small_sample_n")}
        self.vals, self.problems = {}, []

    def rel(self, path):
        return os.path.relpath(path, self.root).replace(os.sep, "/")

    def add(self, key, metric, spec, kind, period=None, segment="", role=None):
        r = cc.compute(spec, period, self.src, self.ccfg)
        if r.problem or r.value is None:
            self.problems.append({"key": key, "problem": r.problem or "no value"})
            return None
        unit = UNITS[kind]
        x = cc._scaled(r, spec, unit)
        shown = fmt(x, kind, self.cfg["currency_symbol"])
        claim = {"metric": metric, "value": shown, "unit": unit, "period": period or r.data_period or "",
                 "segment": segment, "source": spec}
        if role:   # an interval bound or sample size: shown with its metric, not counted as a metric of its own
            claim["role"] = role
        self.vals[key] = {"shown": shown, "claim": claim, "raw": x}
        return shown

    def add_label(self, key, metric, spec):
        """A name from a source (a lead source, a segment), shown cleaned and checked as a label claim."""
        data, problem = self.src.json(spec["json"])
        val, _, problem = (None, None, problem) if problem else cc.resolve(data, spec["path"])
        shown = cc.clean_label(val) if isinstance(val, str) and not problem else ""
        if not shown:
            self.problems.append({"key": key, "problem": problem or "no name"})
            return None
        self.vals[key] = {"shown": shown, "raw": shown,
                          "claim": {"kind": "label", "metric": metric, "value": shown, "unit": "label",
                                    "period": "", "segment": "", "source": spec}}
        return shown

    def raw(self, key):
        return self.vals[key]["raw"] if key in self.vals else None


def read_json(path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as e:
        raise InputError(f"{os.path.basename(path)} could not be read: {type(e).__name__}")
    bad = cc.non_finite(data)
    if bad:
        raise InputError(f"bad input: {os.path.basename(path)}: {bad[0]} is {bad[1]}, not a number")
    return data


def clean_strings(x):
    """Commentary with control characters removed (they break PPTX XML and can fake a number marker)."""
    if isinstance(x, str):
        return cc.strip_illegal(x)
    if isinstance(x, list):
        return [clean_strings(v) for v in x]
    if isinstance(x, dict):
        return {k: clean_strings(v) for k, v in x.items()}
    return x


def retention_window(nums, path, period):
    """(window, problem): the window revenue_retention.csv states for the period's row, or why there is none.
    Period labels are matched as the checker matches them ('Q4 2026' is 2026-Q4)."""
    heads, rows, problem = nums.src.table(nums.rel(path))
    if problem:
        return "", problem
    if "window" not in (heads or []):
        return "", "no_window"
    want = cc.norm_period(period)
    ws = {str(r.get("window") or "").strip() for r in rows or []
          if cc.norm_period(r.get("quarter")) == want}
    if not ws:
        return "", "no_row"
    ws.discard("")
    if len(ws) != 1:
        return "", "no_window" if not ws else "several"
    return ws.pop(), ""


def fiscal_labels(nums, path):
    """{"quarters": "fiscal"} for the revenue files: their documented quarters are fiscal, with or without FY.
    Nothing when a window_end in revenue_retention.csv falls outside the fiscal quarter its row is labelled with:
    those labels follow another calendar, so they can't stand for fiscal quarters."""
    _, rows, _ = nums.src.table(nums.rel(path))
    start = nums.cfg["fiscal_year_start_month"]
    for r in rows or []:
        end = cc.row_periods(str(r.get("window_end") or ""), start) or {}
        label = cc.row_periods(str(r.get("quarter") or ""), start) or {}
        if end.get("quarter") and label.get("quarter") and end["quarter"] != label["quarter"]:
            return {}
    return {"quarters": "fiscal"}


def retention_words(ctx, p):
    """How a sentence names the retention window, in words with no digits (a digit would be an unclaimed number)."""
    w = cc.window_key(ctx.get("retention_window"))
    if w == "trailing 12 months":
        return f"over the trailing year to {p}"
    if w == "quarter":
        return f"for {p} alone"
    return f"in {p} (window as stated in revenue_retention.csv)"


def collect(inputs, nums):
    """Fill nums from whichever inputs were given. Returns (context, data gaps)."""
    ctx, gaps, as_of = {}, [], {}
    P = inputs.get("pipeline")
    if P:
        pj = os.path.join(P, "pipeline_summary.json")
        ps = read_json(pj)
        f = nums.rel(pj)
        J = lambda path, **kw: {"json": f, "path": path, **kw}  # noqa: E731
        ctx["period"], ctx["next"] = ps.get("current_quarter"), ps.get("next_quarter")
        as_of["pipeline forecast"] = ps.get("as_of")
        nums.add("bookings_qtd", "bookings won to date", J("coverage.current.won"), "money")
        nums.add("bookings_target", "bookings target", J("coverage.current.target"), "money")
        nums.add("bookings_attainment", "bookings vs target",
                 {"agg": "ratio", "numerator": J("coverage.current.won"),
                  "denominator": J("coverage.current.target"), "scale": 100}, "pct", period=ctx["period"])
        nums.add("open_pipeline", "open pipeline", J("coverage.current.open_pipeline"), "money")
        nums.add("coverage_to_go", "coverage of what is left to win", J("coverage.current.to_go"), "mult")
        nums.add("coverage_needed", "coverage needed at own conversion", J("coverage.target_coverage"), "mult")
        nums.add("next_open_pipeline", "open pipeline", J("coverage.next.open_pipeline"), "money")
        nums.add("next_target", "bookings target", J("coverage.next.target"), "money")
        nums.add("next_coverage", "coverage", J("coverage.next.total"), "mult")
        if (ps.get("coverage", {}).get("next") or {}).get("gap") is not None:
            nums.add("next_gap", "pipeline gap", J("coverage.next.gap"), "money")
        nums.add("win_rate", "win rate", J("win_rate.used_count", scale=100), "pct")
        nums.add("win_rate_low", "win rate interval low", J("win_rate.used_low", scale=100), "pct",
                 role="interval_low")
        nums.add("win_rate_high", "win rate interval high", J("win_rate.used_high", scale=100), "pct",
                 role="interval_high")
        nums.add("win_rate_n", "win rate deals", J("win_rate.used_n"), "count", role="sample_size")
        nums.add("forecast_low", "forecast: commit roll-up", J("forecast.current.low"), "money")
        nums.add("forecast_high", "forecast: best case roll-up", J("forecast.current.high"), "money")
        for key, method, metric in (("forecast_stage_weighted", "stage-weighted", "forecast: stage-weighted"),
                                    ("forecast_category", "category-weighted", "forecast: category-weighted"),
                                    ("forecast_rep_call", "rep call", "forecast: rep call"),
                                    ("forecast_hist", "historical conversion", "forecast: historical conversion")):
            nums.add(key, metric, J(f"forecast.current.rows[method={method}].amount",
                                    period_path="forecast.current.period"), "money")
        nums.add("forecast_vs_target", "stage-weighted forecast vs target",
                 {"agg": "ratio", "numerator": J("forecast.current.rows[method=stage-weighted].amount",
                                                 period_path="forecast.current.period"),
                  "denominator": J("coverage.current.target"), "scale": 100}, "pct", period=ctx["period"])
        nums.add("sim_p10", "simulated P10", J("forecast.current.simulation.p10"), "money")
        nums.add("sim_p90", "simulated P90", J("forecast.current.simulation.p90"), "money")
        nums.add("sim_runs", "simulation runs", J("forecast.current.simulation.runs"), "count",
                 role="sample_size")
        nums.add("commit_close_rate", "commit close rate", J("commit_quality.rate", scale=100), "pct")
        nums.add("commit_low", "commit close rate interval low", J("commit_quality.low", scale=100), "pct",
                 role="interval_low")
        nums.add("commit_high", "commit close rate interval high", J("commit_quality.high", scale=100), "pct",
                 role="interval_high")
        nums.add("commit_n", "commit deals", J("commit_quality.n"), "count", role="sample_size")
        nums.add("commit_close_goal", "commit close goal", J("config.commit_close_goal", scale=100), "pct")
        nums.add("aged_flagged", "deals aged past twice the stage median", J("aging.flag"), "count")
        nums.add("slipped_out", "deals pushed out of the quarter", J("slippage.out_of_quarter"), "count")
        conc = (ps.get("by_source") or {}).get("concentrated") or {}
        if conc.get("source") and nums.add_label("source_name", "concentrated lead source",
                                                 J("by_source.concentrated.source")):
            nums.add("source_share", "open pipeline from one source", J("by_source.concentrated.share", scale=100),
                     "pct")
        ctx["commit_below_goal"] = bool((ps.get("commit_quality") or {}).get("below_goal"))
        ctx["win_small"] = bool((ps.get("win_rate") or {}).get("used_small_sample"))
        # the window and basis of the pipeline forecast's rate (wiki metrics/opportunity-win-rate.md: say which)
        hw = (ps.get("history") or {}).get("window") or []
        ctx["win_window"] = f"{hw[0]} to {hw[-1]}" if hw else None
        ctx["win_basis"] = (ps.get("win_rate") or {}).get("used")
        if (ps.get("history") or {}).get("indicative_only"):
            gaps.append("Pipeline forecast: closed history is thin, so its rates are indicative only.")
    else:
        gaps.append("Pipeline forecast output not supplied: bookings, coverage and the forecast range are left out.")

    D = inputs.get("deal_desk")
    if D:
        dj = os.path.join(D, "deal_desk_summary.json")
        ds = read_json(dj)
        f = nums.rel(dj)
        as_of["deal desk"] = ds.get("as_of")
        nums.add("under_approved", "won deals above their approval level",
                 {"json": f, "path": "rule_counts.under_approved"}, "count")
        nums.add("won_deals", "won deals checked", {"json": f, "path": "won_deals"}, "count", role="sample_size")
        nums.add("price_errors", "deals with price errors", {"json": f, "path": "rule_counts.price_errors"}, "count")
        nums.add("weighted_discount", "weighted average discount", {"json": f, "path": "discounts.weighted_discount"},
                 "pct1")
        if ds.get("indicative_only"):
            gaps.append("Deal desk: too few won deals, so its rates are indicative only.")
    else:
        gaps.append("Deal desk output not supplied: discount and approval risks are left out.")

    A = inputs.get("data_audit")
    if A:
        aj = os.path.join(A, "audit_summary.json")
        a_s = read_json(aj)
        f = nums.rel(aj)
        as_of["data audit"] = a_s.get("as_of")
        nums.add("audit_issues", "CRM data issues", {"json": f, "path": "issue_counts", "agg": "sum"}, "count")
        nums.add("audit_issue_types", "CRM data checks with issues", {"json": f, "path": "issue_counts",
                                                                      "agg": "count"}, "count")
        if a_s.get("not_assessed"):
            gaps.append("Data audit: some checks were not assessed (see its report).")
    else:
        gaps.append("Data audit output not supplied: CRM data quality is left out.")

    I = inputs.get("icp")
    if I:
        f = nums.rel(os.path.join(I, "scored_prospects.csv"))
        nums.add("icp_top", "prospects in the top tier", {"file": f, "filter": {"tier": "Tier 1"}, "agg": "count"},
                 "count")
        nums.add("icp_scored", "prospects scored", {"file": f, "agg": "count"}, "count", role="sample_size")

    T = inputs.get("territories")
    if T:
        tj = os.path.join(T, "territories_summary.json")
        ts = read_json(tj)
        f = nums.rel(tj)
        as_of["territories"] = ts.get("as_of")
        nums.add("rebalance_segments", "territory segments to rebalance",
                 {"json": f, "path": "balance.before", "filter": {"verdict": "rebalance"}, "agg": "count"}, "count")
        nums.add("territory_segments", "territory segments", {"json": f, "path": "balance.before", "agg": "count"},
                 "count", role="sample_size")

    R = inputs.get("revenue")
    if R:
        rq = ctx.get("period")
        ret = os.path.join(R, "revenue_retention.csv")
        if not rq:
            heads, rows, problem = nums.src.table(nums.rel(ret))
            labels = sorted(r.get("quarter", "") for r in (rows or []) if r.get("quarter"))
            rq = labels[-1] if labels else None
            ctx["period"] = rq
        ctx["revenue_period"] = rq
        fiscal = fiscal_labels(nums, ret) if nums.cfg["fiscal_year_start_month"] != 1 else {}

        def csvv(name, measure, metric, kind, key, flt=None, scale=None, agg="value", pc="quarter"):
            spec = {"file": nums.rel(os.path.join(R, name)), "period_column": pc, "agg": agg, **fiscal}
            if measure:
                spec["measure"] = measure
            if flt:
                spec["filter"] = flt
            if scale is not None:
                spec["scale"] = scale
            nums.add(key, metric, spec, kind, period=rq)

        # NRR and GRR are shown only with a stated window, and the checker judges them against the agreed one
        # (trailing 12 months unless --definitions says otherwise): a quarter's figure never meets an annual goal.
        window, why = retention_window(nums, ret, rq)
        if window:
            ctx["retention_window"] = window
            csvv("revenue_retention.csv", "nrr_pct", "net revenue retention", "pct1", "nrr")
            csvv("revenue_retention.csv", "grr_pct", "gross revenue retention", "pct1", "grr")
            csvv("revenue_targets.csv", "target", "net revenue retention target", "pct1", "nrr_target",
                 flt={"metric": "nrr_pct"}, pc="period")
            csvv("revenue_targets.csv", "target", "gross revenue retention target", "pct1", "grr_target",
                 flt={"metric": "grr_pct"}, pc="period")
        elif why == "no_row":
            gaps.append(f"Net and gross revenue retention are not shown: revenue_retention.csv has no row for {rq}.")
        elif why == "several":
            gaps.append(f"Net and gross revenue retention are not shown: revenue_retention.csv gives {rq} on more "
                        "than one window. Keep one row per period, or the one the board agreed.")
        elif why == "no_window":
            gaps.append("Net and gross revenue retention are not shown: revenue_retention.csv doesn't say their "
                        "window. Add a window column (the usual one is the trailing year; a single quarter is not "
                        "comparable with annual targets or benchmarks).")
        csvv("revenue_retention.csv", "logos_churned", "logos churned", "count", "logos_churned")
        csvv("revenue_retention.csv", "logos_start", "logos at quarter start", "count", "logos_start")
        csvv("revenue_targets.csv", "target", "ARR target", "money", "arr_target", flt={"metric": "arr"}, pc="period")
        csvv("revenue_targets.csv", "target", "net new ARR target", "money", "net_new_target",
             flt={"metric": "net_new_arr"}, pc="period")
        for col, key, metric, scale in (("start", "arr_start", "ARR at quarter start", None),
                                        ("end", "arr_end", "ARR", None), ("new", "arr_new", "new ARR", None),
                                        ("expansion", "arr_expansion", "expansion ARR", None),
                                        ("contraction", "arr_contraction", "contraction ARR", -1),
                                        ("churn", "arr_churn", "churned ARR", -1),
                                        ("net_new", "arr_net_new", "net new ARR", None)):
            csvv("revenue_arr_bridge.csv", col, metric, "money", key, scale=scale)
        bridge = nums.rel(os.path.join(R, "revenue_arr_bridge.csv"))
        targets = nums.rel(os.path.join(R, "revenue_targets.csv"))
        nums.add("arr_attainment", "ARR vs target",
                 {"agg": "ratio", "scale": 100, **fiscal,
                  "numerator": {"file": bridge, "period_column": "quarter", "measure": "end", "agg": "value"},
                  "denominator": {"file": targets, "period_column": "period", "filter": {"metric": "arr"},
                                  "measure": "target", "agg": "value"}}, "pct", period=rq)
        nums.add("net_new_attainment", "net new ARR vs target",
                 {"agg": "ratio", "scale": 100, **fiscal,
                  "numerator": {"file": bridge, "period_column": "quarter", "measure": "net_new", "agg": "value"},
                  "denominator": {"file": targets, "period_column": "period", "filter": {"metric": "net_new_arr"},
                                  "measure": "target", "agg": "value"}}, "pct", period=rq)
        risk = nums.rel(os.path.join(R, "revenue_at_risk.csv"))
        nums.add("arr_at_risk", "ARR lost or contracting",
                 {"file": risk, "period_column": "month", "measure": "arr_lost", "agg": "sum"}, "money", period=rq)
        nums.add("at_risk_accounts", "accounts losing or contracting ARR",
                 {"file": risk, "period_column": "month", "agg": "count"}, "count", period=rq)
    else:
        gaps.append("Revenue CSVs not supplied: ARR, retention and the ARR bridge are left out.")
    N = inputs.get("renewals")
    if N:
        nj = os.path.join(N, "renewals_summary.json")
        ns = read_json(nj)
        f = nums.rel(nj)
        as_of["renewals"] = ns.get("as_of")
        nums.add("renewals_open", "open renewal contracts", {"json": f, "path": "open"}, "count")
        nums.add("renewals_missed", "renewals past their notice window",
                 {"json": f, "path": "traps.missed_window", "agg": "count"}, "count")
        nums.add("renewals_at_risk", "renewals at risk", {"json": f, "path": "at_risk", "agg": "count"}, "count")
    else:
        gaps.append("Renewals: no renewals output supplied, so renewals due and renewed in the quarter are not shown"
                    + ("; retention comes from the revenue CSVs." if R else "."))
    dates = {k: v for k, v in as_of.items() if v}
    if len(set(dates.values())) > 1:
        gaps.append("Sources have different as-of dates: " + ", ".join(f"{k} {v}" for k, v in sorted(dates.items()))
                    + ".")
    ctx["as_of"] = dates.get("pipeline forecast") or (max(dates.values()) if dates else None)
    if ctx.get("win_small"):
        gaps.append("The win rate rests on a small sample.")
    for p in nums.problems:
        gaps.append(f"Not shown: {p['key'].replace('_', ' ')} (its source could not give it; see pack_summary.json).")
    return ctx, gaps


# ---------- the pack as blocks ----------

def sections(ctx, gaps, commentary, brief, vals):
    """{section id: [items]}; an item is (kind, payload, flags). Text holds {{key}} placeholders."""
    p, np_ = ctx.get("period") or "the quarter", ctx.get("next") or "next quarter"
    S = {}
    # executive summary
    s = []
    if commentary:
        s.append(("p", "**Situation.** " + commentary.get("situation", ""), {"required": True}))
        s.append(("p", "**Complication.**", {}))
        for f in commentary.get("findings") or []:
            s.append(("b", f, {"required": True, "finding": True}))
        s.append(("p", "**Resolution.** " + commentary.get("resolution", ""), {"required": True}))
    else:
        rp0 = ctx.get("revenue_period") or p
        situation = first_filled(vals, [
            f"Bookings for {p} stand at {{{{bookings_qtd}}}}, {{{{bookings_attainment}}}} of the {{{{bookings_target}}}} "
            "target.",
            f"ARR at the end of {rp0} is {{{{arr_end}}}}, {{{{arr_attainment}}}} of the {{{{arr_target}}}} target.",
            "{{won_deals}} won deals were checked against the discount policy.",
            "The CRM data audit found {{audit_issues}} open issues.",
            "{{territory_segments}} territory segments were checked for balance.",
            "{{icp_scored}} prospects were scored against the ideal customer profile.",
        ], "Not written: no input gives a headline number.")
        s.append(("p", "**Situation.** " + situation, {}))
        s.append(("p", "**Complication.**", {}))
        if ctx.get("commit_below_goal"):
            s.append(("b", "Deals marked Commit have closed {{commit_close_rate}} of the time against a "
                           "{{commit_close_goal}} goal.", {"finding": True}))
        s.append(("b", f"{np_} has {{{{next_open_pipeline}}}} of open pipeline against a {{{{next_target}}}} target "
                       "({{next_coverage}} coverage).", {"finding": True}))
        s.append(("b", "{{under_approved}} of {{won_deals}} won deals carried a discount above their approval level.",
                  {"finding": True}))
        s.append(("b", f"Net revenue retention {retention_words(ctx, ctx.get('revenue_period') or p)} was {{{{nrr}}}} "
                       "against {{nrr_target}} in the targets file.", {"finding": True}))
        resolution = first_filled(vals, [
            f"The scenario range for {p} runs from {{{{forecast_low}}}} (commit) to {{{{forecast_high}}}} (best case); "
            "the stage-weighted forecast is {{forecast_stage_weighted}}.",
        ], "Not written: there is no forecast and nobody has said what happens next.")
        s.append(("p", "**Resolution.** " + resolution, {}))
    s.append(("p", "**Recommendations.**", {}))
    recs = (commentary or {}).get("recommendations") or []
    if recs:
        for r in recs:
            s.append(("b", f"{r.get('action', '')} ({r.get('owner', '')}, by {r.get('date', '')}). "
                           f"Expected result: {r.get('expected_result', '')}.", {"required": True}))
    else:
        s.append(("b", "No recommendations supplied: each needs an owner, a date and the expected result.", {}))
    s.append(("p", "**Data gaps.**", {}))
    s += [("b", g, {}) for g in gaps]
    S["summary"] = s

    S["headline"] = [("table", (["Metric", "Actual", "Target", "Share of target"], [
        [f"Bookings {p} to date", "{{bookings_qtd}}", "{{bookings_target}}", "{{bookings_attainment}}"],
        [f"Forecast {p}, stage-weighted", "{{forecast_stage_weighted}}", "{{bookings_target}}",
         "{{forecast_vs_target}}"],
        [f"ARR at the end of {ctx.get('revenue_period') or p}", "{{arr_end}}", "{{arr_target}}", "{{arr_attainment}}"],
        [f"Net new ARR {ctx.get('revenue_period') or p}", "{{arr_net_new}}", "{{net_new_target}}",
         "{{net_new_attainment}}"],
        [f"Net revenue retention {retention_words(ctx, ctx.get('revenue_period') or p)}", "{{nrr}}",
         "{{nrr_target}}", "-"]]), {})]

    rp = ctx.get("revenue_period") or p
    S["bookings_pipeline"] = [
        ("b", f"Won so far in {p}: {{{{bookings_qtd}}}} against a {{{{bookings_target}}}} target.", {}),
        ("b", f"Open pipeline closing in {p}: {{{{open_pipeline}}}}, {{{{coverage_to_go}}}} of what is left to win; "
              "your own conversion needs {{coverage_needed}}.", {}),
        ("b", f"{np_}: {{{{next_open_pipeline}}}} open against a {{{{next_target}}}} target ({{{{next_coverage}}}} "
              "coverage); {{next_gap}} more pipeline is needed at your conversion.", {}),
        ("b", ("Win rate on deals closed " + ctx["win_window"] if ctx.get("win_window") else "Win rate on closed deals")
              + (f" ({ctx['win_basis']}, by count)" if ctx.get("win_basis") else " (by count)")
              + ": {{win_rate}} (95% CI {{win_rate_low}} to {{win_rate_high}}, n={{win_rate_n}}).", {}),
        ("b", "{{icp_top}} of {{icp_scored}} scored prospects are in the top tier.", {"detail": True}),
        ("table", (["ARR movement", rp], [["New", "{{arr_new}}"], ["Expansion", "{{arr_expansion}}"],
                                          ["Contraction", "{{arr_contraction}}"], ["Churn", "{{arr_churn}}"],
                                          ["Total net new ARR", "{{arr_net_new}}"]]), {}),
        ("b", f"ARR moved from {{{{arr_start}}}} to {{{{arr_end}}}} in {rp}.", {}),
    ]
    S["forecast"] = [
        ("b", f"Scenario range for {p}: {{{{forecast_low}}}} (rep commit roll-up) to {{{{forecast_high}}}} (best case "
              "roll-up). This is a scenario range built from rep categories, not a statistical interval.",
         {"range": True}),
        ("b", "Stage-weighted forecast {{forecast_stage_weighted}}; rep call {{forecast_rep_call}}.", {}),
        ("b", "Category-weighted {{forecast_category}}; historical conversion {{forecast_hist}}.", {"detail": True}),
        ("b", "Simulated P10 to P90: {{sim_p10}} to {{sim_p90}} from {{sim_runs}} seeded runs of the open deals: a "
              "model range, not back-tested.", {"range": True}),
        ("b", f"Target for {p}: {{{{bookings_target}}}}.", {}),
        ("b", "Deals marked Commit have closed {{commit_close_rate}} of the time (95% CI {{commit_low}} to "
              "{{commit_high}}, n={{commit_n}}) against a {{commit_close_goal}} goal.", {}),
    ]
    S["retention"] = [
        ("b", f"Net revenue retention {retention_words(ctx, rp)}: {{{{nrr}}}} against {{{{nrr_target}}}} in "
              "the targets file; gross revenue retention {{grr}} against {{grr_target}}.", {}),
        ("b", "Logos churned: {{logos_churned}} of {{logos_start}} customers at the start of the quarter.", {}),
        ("b", f"ARR lost or contracting so far in {rp}: {{{{arr_at_risk}}}} across {{{{at_risk_accounts}}}} "
              "accounts.", {}),
        ("b", "Renewals: {{renewals_open}} open renewal contracts; {{renewals_missed}} past their notice window; "
              "{{renewals_at_risk}} accounts at risk.", {}),
    ]
    if "renewals_open" not in vals:
        S["retention"].append(("b", "Renewals: not supplied (no renewals output).", {}))
    S["risks"] = [
        ("b", "{{aged_flagged}} open deals have sat in their stage for more than twice the usual time; "
              "{{slipped_out}} were pushed out of the quarter.", {}),
        ("b", "{{source_share}} of open pipeline comes from one source ({{source_name}}).", {}),
        ("b", "{{under_approved}} of {{won_deals}} won deals carried a discount above their approval level; "
              "{{price_errors}} had price errors; weighted average discount {{weighted_discount}}.", {}),
        ("b", "CRM data audit: {{audit_issues}} open issues across {{audit_issue_types}} checks.", {}),
        ("b", "{{rebalance_segments}} of {{territory_segments}} territory segments need rebalancing.", {}),
    ]
    asks = (commentary or {}).get("asks") or []
    S["asks"] = ([("b", f"{a.get('decision', '')} ({a.get('owner', '')}, by {a.get('date', '')}).", {"required": True})
                  for a in asks] or [("b", "No asks supplied: each decision needs an owner and a date.", {})])
    if brief:
        S = {k: [i for i in v if not i[2].get("detail")] for k, v in S.items()}
    return S


def first_filled(vals, options, fallback):
    """The first sentence whose numbers all exist, else the fallback (which carries no number)."""
    for o in options:
        if all(k in vals for k in PLACEHOLDER.findall(o)):
            return o
    return fallback


def fill(text, vals, required, failures, where):
    """Text with {{key}} replaced by markers; None if an optional line lacks a value."""
    missing = [k for k in PLACEHOLDER.findall(text) if k not in vals]
    if missing:
        if required:
            failures.append(f"{where}: placeholder {{{{{missing[0]}}}}} has no value (unknown name, or its input "
                            "was not supplied)")
        return None
    return PLACEHOLDER.sub(lambda m: f"\x01{m.group(1)}\x02", text)


def render(S, order, vals, names, failures):
    """(markdown lines with markers, slides). Each slide: {title, items: [(kind, payload)]}."""
    lines, slides = [], []
    for sid in order:
        title = names.cell(TITLES[sid])
        lines += [f"## {title}", ""]
        sitems, in_list = [], False
        for kind, payload, flags in S.get(sid, []):
            where = f"{TITLES[sid]}"
            if kind == "table":
                head, rows = payload
                kept = []
                for r in rows:
                    cells = [fill(c, vals, flags.get("required"), failures, where) for c in r]
                    if all(c is not None for c in cells):
                        kept.append(cells)
                if not kept:
                    continue
                if in_list:
                    lines.append("")
                    in_list = False
                lines += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                lines += ["| " + " | ".join(r) + " |" for r in kept]
                lines.append("")
                sitems.append(("table", (head, kept)))
                continue
            t = fill(payload, vals, flags.get("required"), failures, where)
            if t is None:
                continue
            if kind == "b":
                lines.append(f"- {t}")
                in_list = True
            else:
                if in_list:
                    lines.append("")
                    in_list = False
                lines += [t, ""]
            sitems.append((kind, t))
        if in_list:
            lines.append("")
        if not sitems:
            lines += ["Not supplied: no input for this section.", ""]
            sitems.append(("p", "Not supplied: no input for this section."))
        slides.append({"id": sid, "title": title, "items": sitems})
    return lines, slides


def resolve_markers(lines, vals):
    """(final markdown, claims). Each use of a number is one claim, quoting the line it sits on."""
    out, claims, uses = [], [], {}
    for line in lines:
        keys = MARK.findall(line)
        final = MARK.sub(lambda m: vals[m.group(1)]["shown"], line)
        quote = final.strip()
        quote = re.sub(r"^(#+\s*|-\s+)", "", quote).strip()
        if quote.startswith("|"):
            quote = quote.strip("|").strip()
        for k in keys:
            uses[k] = uses.get(k, 0) + 1
            cid = k if uses[k] == 1 else f"{k}_{uses[k]}"
            claims.append({"id": cid, "text": quote, **vals[k]["claim"]})
        out.append(final)
    return "\n".join(out), claims


def unmark(text, vals):
    return MARK.sub(lambda m: vals[m.group(1)]["shown"], text)


# ---------- narrative rules ----------

ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def lint_commentary(c):
    failures = []
    if not c:
        return failures
    for i, f in enumerate(c.get("findings") or [], 1):
        if not PLACEHOLDER.search(f or ""):
            failures.append(f"finding {i} has no number: every finding is quantified with a {{{{placeholder}}}}")
    for i, r in enumerate(c.get("recommendations") or [], 1):
        if not str(r.get("owner") or "").strip():
            failures.append(f"recommendation {i} has no owner")
        d = str(r.get("date") or "")
        if not (ISO.fullmatch(d) and _is_date(d)):
            failures.append(f"recommendation {i}: date '{d}' is not a date (YYYY-MM-DD)")
        if not str(r.get("expected_result") or "").strip():
            failures.append(f"recommendation {i} has no expected result")
    for i, a in enumerate(c.get("asks") or [], 1):
        if not str(a.get("owner") or "").strip():
            failures.append(f"ask {i} has no owner")
        d = str(a.get("date") or "")
        if not (ISO.fullmatch(d) and _is_date(d)):
            failures.append(f"ask {i}: date '{d}' is not a date (YYYY-MM-DD)")
    for line in cc.instruction_lines("\n".join(_strings(c))):
        failures.append(f"commentary line reads like an instruction to an AI and is not used: \"{line['text']}\"")
    return failures


def _is_date(s):
    try:
        dt.date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _strings(x):
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        return [s for v in x.values() for s in _strings(v)]
    if isinstance(x, list):
        return [s for v in x for s in _strings(v)]
    return []


def lint_rendered(md, cfg, names):
    failures = []
    title = names.cell(TITLES["summary"])
    m = re.search(rf"^## {re.escape(title)}\n(.*?)(?=^## |\Z)", md, re.S | re.M)
    if m:
        words = len(m.group(1).split())
        if words > cfg["summary_word_limit"]:
            failures.append(f"executive summary is {words} words; the limit is {cfg['summary_word_limit']} "
                            "[pack default]: cut it")
    f = re.search(rf"^## {re.escape(names.cell(TITLES['forecast']))}\n(.*?)(?=^## |\Z)", md, re.S | re.M)
    if f and ("Scenario range" in f.group(1) and "not a statistical interval" not in f.group(1)):
        failures.append("the forecast range is not labelled a scenario range")
    return failures


# ---------- the gate ----------

def deck_text(html_text, skip_appendix=True):
    """The visible text of the deck, slide by slide, without slide numbers (and the appendix slide when asked)."""
    body = html_text
    if skip_appendix:
        body = re.sub(r'<section class="slide"[^>]*data-appendix="1".*?</section>', " ", body, flags=re.S)
    body = re.sub(r"<(script|style|footer)\b.*?</\1>", " ", body, flags=re.S)   # footers hold slide numbers
    body = re.sub(r"<[^>]+>", "\n", body)
    return html.unescape(body)


def pack_years(md_body):
    """Years the pack's own period labels and dates name: only these may stand bare as period labels."""
    return set(re.findall(r"\b(?:FY)?((?:19|20)\d\d)-(?:Q[1-4]|\d\d)\b", md_body))


def _gate(md_body, deck_html, claims_doc, root, cfg, labels=None, definitions=None):
    ccfg = {k: v for k, v in (cfg or {}).items() if k in cc.DEFAULTS or k == "columns"}
    if labels and labels.get("columns"):
        ccfg["columns"] = labels["columns"]
    years = pack_years(md_body)
    res = cc.evaluate(md_body, claims_doc, root, ccfg, years=years, definitions=definitions)
    failures = []
    for r in res["claims"]:
        if r["verdict"] != "TRUE":
            failures.append(f"{r['id']}: {r['verdict']}: {r['settle']}")
    for f in res["footing"]:
        if not f["ok"]:
            failures.append(f"{f['where']}: total does not foot")
    for c in res["conflicts"]:
        failures.append(f"{c['metric']}: stated as {', '.join(c['values'])}")
    for u in res["unclaimed_numbers"]:
        failures.append(f"pack.md line {u['line']}: {u['text']} has no source")
    for x in res["instruction_lines"]:
        failures.append(f"pack.md line {x['line']} reads like an instruction to an AI")
    if deck_html is not None:
        # the same rule as pack.md: each number in the deck needs its own TRUE claim at the line it sits on
        dres = cc.evaluate(deck_text(deck_html), {"claims": claims_doc.get("deck_claims") or []}, root, ccfg,
                           years=years, definitions=definitions)
        for r in dres["claims"]:
            if r["verdict"] != "TRUE":
                failures.append(f"deck.html {r['id']}: {r['verdict']}: {r['settle']}")
        for u in dres["unclaimed_numbers"]:
            failures.append(f"deck.html: {u['text']} has no source")
    return failures, res


def gate(md_body, deck_html, claims_doc, root, cfg, labels=None, definitions=None):
    """Every reason the pack must not be written; [] when it may."""
    return _gate(md_body, deck_html, claims_doc, root, cfg, labels, definitions)[0]


# ---------- the deck ----------

CSS = """
*{box-sizing:border-box}
html,body{margin:0;background:#e9ecef;color:#1d2433;font-family:-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
.slide{width:1280px;min-height:720px;margin:24px auto;background:#fff;padding:56px 72px;display:flex;
flex-direction:column;position:relative;box-shadow:0 1px 4px rgba(0,0,0,.15)}
.slide h1{font-size:40px;margin:0 0 8px}
.slide h2{font-size:30px;margin:0 0 24px;color:#123c69}
.slide p,.slide li{font-size:19px;line-height:1.4;margin:0 0 10px}
.slide ul{margin:0 0 12px;padding-left:24px}
.slide table{border-collapse:collapse;font-size:19px;margin:8px 0 16px}
.slide th,.slide td{border-bottom:1px solid #ccd3dc;padding:8px 18px;text-align:left}
.slide th{background:#f1f4f8}
.slide .sub{color:#4a5568;font-size:20px}
.slide footer{position:absolute;bottom:20px;right:36px;font-size:14px;color:#6b7280}
.js .slide{display:none;margin:0 auto}
.js .slide.on{display:flex}
.js body{display:flex;align-items:center;justify-content:center;min-height:100vh}
@page{size:13.333in 7.5in;margin:0}
@media print{html,body,.js body{background:#fff;display:block;min-height:0}
.slide,.js .slide{display:flex !important;width:13.333in;height:7.5in;min-height:0;margin:0;box-shadow:none;
break-after: page;page-break-after:always;overflow:hidden}}
"""

JS = """
document.documentElement.classList.add('js');
var s=[].slice.call(document.querySelectorAll('.slide')),i=0;
function go(n){i=Math.max(0,Math.min(s.length-1,n));s.forEach(function(e,j){e.classList.toggle('on',j===i)});
if(location.hash!=='#'+(i+1))history.replaceState(null,'','#'+(i+1))}
document.addEventListener('keydown',function(e){var k=e.key;
if(k==='ArrowRight'||k==='PageDown'||k===' '||k==='ArrowDown'){go(i+1);e.preventDefault()}
else if(k==='ArrowLeft'||k==='PageUp'||k==='ArrowUp'){go(i-1);e.preventDefault()}
else if(k==='Home'){go(0)}else if(k==='End'){go(s.length-1)}});
document.addEventListener('click',function(e){go(e.clientX>window.innerWidth/2?i+1:i-1)});
go((parseInt(location.hash.slice(1),10)||1)-1);
"""


def _inline(t):
    """Escaped text with **bold** kept."""
    e = html.escape(t, quote=True)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e)


def deck_html(title, sub, slides, appendix_line):
    parts = ["<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             f"<title>{html.escape(title)}</title>", f"<style>{CSS}</style>", "</head>", "<body>"]
    total = len(slides) + 2
    parts.append(f'<section class="slide" id="s1"><h1>{html.escape(title)}</h1><p class="sub">{_inline(sub)}</p>'
                 f"<footer>1 / {total}</footer></section>")
    for n, sl in enumerate(slides, 2):
        body, in_list = [], False
        for kind, payload in sl["items"]:
            if kind == "b":
                if not in_list:
                    body.append("<ul>")
                    in_list = True
                body.append(f"<li>{_inline(payload)}</li>")
                continue
            if in_list:
                body.append("</ul>")
                in_list = False
            if kind == "table":
                head, rows = payload
                body.append("<table><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in head) + "</tr>"
                            + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in rows)
                            + "</table>")
            else:
                body.append(f"<p>{_inline(payload)}</p>")
        if in_list:
            body.append("</ul>")
        parts.append(f'<section class="slide" id="s{n}"><h2>{html.escape(sl["title"])}</h2>{"".join(body)}'
                     f"<footer>{n} / {total}</footer></section>")
    parts.append(f'<section class="slide" id="s{total}" data-appendix="1"><h2>{html.escape(TITLES["appendix"])}</h2>'
                 f"<p>{_inline(appendix_line)}</p><footer>{total} / {total}</footer></section>")
    parts += [f"<script>{JS}</script>", "</body>", "</html>", ""]
    return "\n".join(parts)


# ---------- PPTX (stdlib zip + OOXML) ----------

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "application/vnd.openxmlformats-officedocument.presentationml"
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
GRP = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>'
       '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')


def _x(t):
    return html.escape(cc.strip_illegal(re.sub(r"\*\*(.+?)\*\*", r"\1", t)), quote=False)


def _shape(sid, name, x, y, cx, cy, paras, size, bold=False):
    b = ' b="1"' if bold else ""
    ps = "".join(f'<a:p><a:r><a:rPr lang="en-US" sz="{size}"{b} dirty="0"/>'
                 f"<a:t>{_x(t)}</a:t></a:r></a:p>" for t in paras) or "<a:p><a:endParaRPr/></a:p>"
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square"><a:normAutofit/></a:bodyPr><a:lstStyle/>{ps}</p:txBody></p:sp>')


THEME = (XML + '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Pack">'
         '<a:themeElements><a:clrScheme name="Pack">'
         '<a:dk1><a:srgbClr val="1D2433"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
         '<a:dk2><a:srgbClr val="123C69"/></a:dk2><a:lt2><a:srgbClr val="F1F4F8"/></a:lt2>'
         + "".join(f'<a:accent{i}><a:srgbClr val="{c}"/></a:accent{i}>' for i, c in
                   enumerate(("123C69", "2E86AB", "F6AE2D", "86BBD8", "758E4F", "B33951"), 1))
         + '<a:hlink><a:srgbClr val="2E86AB"/></a:hlink><a:folHlink><a:srgbClr val="6B7280"/></a:folHlink>'
         '</a:clrScheme><a:fontScheme name="Pack"><a:majorFont><a:latin typeface="Arial"/><a:ea typeface=""/>'
         '<a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Arial"/><a:ea typeface=""/>'
         '<a:cs typeface=""/></a:minorFont></a:fontScheme><a:fmtScheme name="Pack"><a:fillStyleLst>'
         + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>' * 3
         + '</a:fillStyleLst><a:lnStyleLst>'
         + '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>' * 3
         + '</a:lnStyleLst><a:effectStyleLst>' + '<a:effectStyle><a:effectLst/></a:effectStyle>' * 3
         + '</a:effectStyleLst><a:bgFillStyleLst>' + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>' * 3
         + '</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


def pptx_bytes(title, sub, slides, appendix_line, path):
    """Write a minimal PowerPoint file: one text slide per deck slide. Fixed timestamps: same input, same bytes."""
    deck = [(title, [sub])]
    for sl in slides:
        paras = []
        for kind, payload in sl["items"]:
            if kind == "table":
                head, rows = payload
                paras.append("  |  ".join(head))
                paras += ["  |  ".join(r) for r in rows]
            else:
                paras.append(("• " if kind == "b" else "") + payload)
        deck.append((sl["title"], paras))
    deck.append((TITLES["appendix"], [appendix_line]))
    n = len(deck)
    files = {}
    files["[Content_Types].xml"] = (
        XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f'<Override PartName="/ppt/presentation.xml" ContentType="{CT}.presentation.main+xml"/>'
        f'<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="{CT}.slideMaster+xml"/>'
        f'<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="{CT}.slideLayout+xml"/>'
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        + "".join(f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="{CT}.slide+xml"/>' for i in range(1, n + 1))
        + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        "</Types>")
    files["_rels/.rels"] = (
        XML + f'<Relationships xmlns="{PKG_REL}">'
        f'<Relationship Id="rId1" Type="{REL}/officeDocument" Target="ppt/presentation.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" '
        'Target="docProps/core.xml"/>'
        f'<Relationship Id="rId3" Type="{REL}/extended-properties" Target="docProps/app.xml"/></Relationships>')
    files["docProps/core.xml"] = (
        XML + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>' + _x(title) + "</dc:title></cp:coreProperties>")
    files["docProps/app.xml"] = (
        XML + '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        f"<Application>RevOps pack</Application><Slides>{n}</Slides></Properties>")
    files["ppt/presentation.xml"] = (
        XML + f"<p:presentation {NS}>"
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>'
        + "".join(f'<p:sldId id="{255 + i}" r:id="rId{i + 2}"/>' for i in range(1, n + 1))
        + '</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
    files["ppt/_rels/presentation.xml.rels"] = (
        XML + f'<Relationships xmlns="{PKG_REL}">'
        f'<Relationship Id="rId1" Type="{REL}/slideMaster" Target="slideMasters/slideMaster1.xml"/>'
        f'<Relationship Id="rId2" Type="{REL}/theme" Target="theme/theme1.xml"/>'
        + "".join(f'<Relationship Id="rId{i + 2}" Type="{REL}/slide" Target="slides/slide{i}.xml"/>'
                  for i in range(1, n + 1)) + "</Relationships>")
    files["ppt/slideMasters/slideMaster1.xml"] = (
        XML + f'<p:sldMaster {NS}><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg>'
        f"<p:spTree>{GRP}</p:spTree></p:cSld>"
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" '
        'accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')
    files["ppt/slideMasters/_rels/slideMaster1.xml.rels"] = (
        XML + f'<Relationships xmlns="{PKG_REL}">'
        f'<Relationship Id="rId1" Type="{REL}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        f'<Relationship Id="rId2" Type="{REL}/theme" Target="../theme/theme1.xml"/></Relationships>')
    files["ppt/slideLayouts/slideLayout1.xml"] = (
        XML + f'<p:sldLayout {NS} type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>{GRP}</p:spTree></p:cSld>'
        "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>")
    files["ppt/slideLayouts/_rels/slideLayout1.xml.rels"] = (
        XML + f'<Relationships xmlns="{PKG_REL}">'
        f'<Relationship Id="rId1" Type="{REL}/slideMaster" Target="../slideMasters/slideMaster1.xml"/></Relationships>')
    files["ppt/theme/theme1.xml"] = THEME
    for i, (t, paras) in enumerate(deck, 1):
        size = 1400 if len(paras) > 12 else 1600
        files[f"ppt/slides/slide{i}.xml"] = (
            XML + f"<p:sld {NS}><p:cSld><p:spTree>{GRP}"
            + _shape(2, "Title", 457200, 304800, 11277600, 914400, [t], 3200, bold=True)
            + _shape(3, "Body", 457200, 1295400, 11277600, 5257800, paras, size)
            + "</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>")
        files[f"ppt/slides/_rels/slide{i}.xml.rels"] = (
            XML + f'<Relationships xmlns="{PKG_REL}">'
            f'<Relationship Id="rId1" Type="{REL}/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
            "</Relationships>")
    for name, body in files.items():   # every part must parse before the deck counts as written
        try:
            ET.fromstring(body.encode("utf-8"))
        except ET.ParseError as e:
            raise InputError(f"pack.pptx not written: {name} is not well-formed XML ({e})") from None
    order = ["[Content_Types].xml"] + sorted(k for k in files if k != "[Content_Types].xml")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:   # stored: same bytes whatever the zlib build
        for name in order:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = 0o644 << 16
            z.writestr(info, files[name].encode("utf-8"))


# ---------- build ----------

def load_template(kind):
    path = os.path.join(TEMPLATES, f"{kind}.json")
    t = read_json(path)
    bad = [s for s in t.get("sections", []) if s not in TITLES or s == "appendix"]
    if bad:
        raise InputError(f"template {kind}: unknown sections {', '.join(bad)}")
    return t


def load_config(path):
    user = {}
    if path:
        user = read_json(path)
        if not isinstance(user, dict):
            raise InputError("config must be a JSON object")
    user, labels = rl.split(user)
    cfg = dict(DEFAULTS)
    cfg.update(user)
    for k in cfg:
        if k not in DEFAULTS:
            raise InputError(f"config: unknown key '{k}' (keys: {', '.join(DEFAULTS)}, columns, names)")
    if cfg["currency_symbol"] not in ("$", "€", "£"):
        raise InputError("config: currency_symbol must be $, € or £")
    w = cfg["summary_word_limit"]
    if not isinstance(w, int) or isinstance(w, bool) or w < 50:
        raise InputError("config: summary_word_limit must be a whole number, 50 or more")
    problem = cc.check_config({k: cfg[k] for k in cc.DEFAULTS}) or rl.check(
        labels, set((labels.get("columns") or {}).values()), cc.STANDARD_NAMES)
    if problem:
        raise InputError(f"config: {problem}")
    return cfg, labels


def gather_inputs(a):
    inputs = {}
    for key, (must, label) in INPUTS.items():
        d = getattr(a, key)
        if not d:
            continue
        if not os.path.isfile(os.path.join(d, must)):
            raise InputError(f"{label}: {must} not found in the folder given")
        inputs[key] = os.path.abspath(d)
    if not inputs:
        raise InputError("no input given: pass at least one of --pipeline, --deal-desk, --data-audit, --icp, "
                         "--territories, --revenue, --renewals")
    return inputs


def check_root(root, inputs):
    for k, p in inputs.items():
        rel = os.path.relpath(p, root)
        if rel == ".." or rel.startswith(".." + os.sep) or os.path.isabs(rel):
            raise InputError(f"--root must contain every input folder; it doesn't contain the {k} folder")


def build(a):
    cfg, labels = load_config(a.config)
    definitions = cc.check_definitions(read_json(a.definitions)) if a.definitions else None
    names = rl.Names(labels.get("names"))
    inputs = gather_inputs(a)
    tpl = load_template(a.kind)
    root = os.path.abspath(a.root) if a.root else os.path.commonpath(
        [os.path.dirname(p) for p in inputs.values()])
    check_root(root, inputs)
    commentary = None
    if a.commentary:
        commentary = read_json(a.commentary)
        if not isinstance(commentary, dict):
            raise InputError("commentary must be a JSON object")
        commentary = clean_strings(commentary)
    nums = Numbers(root, cfg, labels)
    ctx, gaps = collect(inputs, nums)
    for k in ("period", "next", "revenue_period", "as_of"):   # text from sources goes in headings: one clean line
        if isinstance(ctx.get(k), str):
            ctx[k] = cc.clean_label(ctx[k])
    vals = nums.vals
    failures = lint_commentary(commentary)
    S = sections(ctx, gaps, commentary, tpl.get("brief"), vals)
    order = tpl["sections"]
    title = ((commentary or {}).get("title") or "").strip() or (
        f"{tpl['title']}: {ctx['period']}" if ctx.get("period") else tpl["title"])
    sub = f"Data as of {ctx['as_of']}." if ctx.get("as_of") else "Data as of the dates in each source."
    head = [f"# {title}", "", sub + " Every number in this pack comes from a source file and was recomputed "
            "from it before the pack was written; the appendix says where each one comes from.", ""]
    body_lines, slides = render(S, order, vals, names, failures)
    md_body, claims = resolve_markers(head + body_lines, vals)
    md_body = md_body.rstrip("\n") + "\n"
    failures += lint_rendered(md_body, cfg, names)
    appendix_line = (f"All {len(claims)} numbers were recomputed from their sources and are TRUE. "
                     "Detail: claim_check.md and claims.json.")
    # the deck gets its own claims, one per number at the line it sits on, so the gate can trace each one
    html_marked = deck_html(title, sub, slides, appendix_line)
    _, deck_claims = resolve_markers(deck_text(html_marked).split("\n"), vals)
    for c in deck_claims:
        c["id"] = "deck_" + c["id"]
    html_text = unmark(html_marked, vals)
    for sl in slides:
        sl["items"] = [(k, (p[0], [[unmark(c, vals) for c in r] for r in p[1]]) if k == "table" else unmark(p, vals))
                       for k, p in sl["items"]]
    claims_doc = {"claims": claims, "deck_claims": deck_claims}
    gate_failures, res = _gate(md_body, html_text, claims_doc, root, cfg, labels, definitions)
    failures += gate_failures
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    for name in FINAL + ("build_failures.md", "build_failures.json"):
        p = os.path.join(out, name)
        if os.path.isfile(p):
            os.remove(p)
    summary = {"kind": a.kind, "title": title, "as_of": ctx.get("as_of"), "period": ctx.get("period"),
               "sections": [names.cell(TITLES[s]) for s in order],
               "inputs": {k: nums.rel(v) for k, v in sorted(inputs.items())},
               "claims": len(claims), "counts": res["counts"], "data_gaps": gaps, "not_shown": nums.problems}
    if failures:
        with open(os.path.join(out, "build_failures.json"), "w", encoding="utf-8") as fh:
            json.dump({**summary, "failures": failures}, fh, indent=2)
        with open(os.path.join(out, "build_failures.md"), "w", encoding="utf-8") as fh:
            fh.write("# Pack not written\n\nThe build fails closed: nothing final was written because of these "
                     "problems. Fix the source or the commentary and run it again.\n\n"
                     + "\n".join(f"- {f}" for f in failures) + "\n")
        print(json.dumps({"error": f"pack not written: {len(failures)} problem(s); see build_failures.md",
                          "failures": failures, "out": out}))
        return 1
    stage = tempfile.mkdtemp(prefix=".pack-", dir=out)
    try:
        appendix = ["", cc.STOP_LINE, f"## {names.cell(TITLES['appendix'])}", "",
                    f"Every number above, where it came from, and the check's verdict. All {len(claims)} claims are "
                    "TRUE. Detail: claim_check.md and claims.json.", "",
                    "| ID | As shown | Source | Verdict |", "|---|---|---|---|"]
        for r in res["claims"]:
            appendix.append(f"| {r['id']} | {cc._md(r['stated'])} | {cc._md(r['source'])} | {r['verdict']} |")
        appendix += ["", "### For whoever rebuilds this pack", "",
                     "To check it again: `python3 check_claims.py --doc pack.md --claims claims.json --data <folder the source "
                     "paths start from>`. The situation, recommendations and asks come from commentary.json."]
        with open(os.path.join(stage, "pack.md"), "w", encoding="utf-8") as fh:
            fh.write(md_body + "\n".join(appendix) + "\n")
        with open(os.path.join(stage, "deck.html"), "w", encoding="utf-8") as fh:
            fh.write(html_text)
        with open(os.path.join(stage, "claims.json"), "w", encoding="utf-8") as fh:
            json.dump(claims_doc, fh, indent=2)
        cc.write_outputs(stage, res, "pack.md", names)
        files = ["pack.md", "deck.html", "claims.json", "claim_check.md", "claim_check_summary.json",
                 "claim_results.csv"]
        if a.pptx:
            pptx_bytes(title, sub, slides, appendix_line, os.path.join(stage, "pack.pptx"))
            files.append("pack.pptx")
        with open(os.path.join(stage, "pack_summary.json"), "w", encoding="utf-8") as fh:
            json.dump({**summary, "all_true": True, "files": files + ["pack_summary.json"]}, fh, indent=2)
        files.append("pack_summary.json")
        for name in files:
            os.replace(os.path.join(stage, name), os.path.join(out, name))
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    print(json.dumps({"ok": True, "out": out, "kind": a.kind, "claims": len(claims), "all_true": True,
                      "data_gaps": len(gaps), "files": files}))
    return 0


def prep(a):
    cfg, labels = load_config(a.config)
    inputs = gather_inputs(a)
    root = os.path.abspath(a.root) if a.root else os.path.commonpath([os.path.dirname(p) for p in inputs.values()])
    check_root(root, inputs)
    nums = Numbers(root, cfg, labels)
    ctx, gaps = collect(inputs, nums)
    lines = [f"- `{{{{{k}}}}}` = {v['shown']}: {v['claim']['metric']} ({cc.describe(v['claim']['source'])})"
             for k, v in nums.vals.items()]
    files = {}
    if inputs.get("revenue"):
        files = {f: os.path.join(inputs["revenue"], f) for f in sorted(os.listdir(inputs["revenue"]))
                 if f.startswith("revenue_") and f.endswith(".csv")}
    try:
        prof, proposed = rl.profile(files, cc.ALIASES, labels) if files else ({}, {})
    except rl.PrepError as e:
        raise InputError(str(e))
    confirm = ["Write commentary.json with situation, findings, resolution, recommendations and asks; quote numbers "
               "only as {{placeholders}} from the list above (a typed number blocks the build)",
               "Each recommendation needs an owner, a date (YYYY-MM-DD) and the expected result: ask the user who owns "
               "each one"]
    if inputs.get("revenue") and inputs.get("pipeline"):
        confirm.append("Bookings and bookings targets come from the pipeline forecast output; the revenue CSVs give "
                       "ARR and retention only. Confirm that is the right source for each")
    sections_ = [("Inputs", [f"- {k}: {nums.rel(v)}" for k, v in sorted(inputs.items())]),
                 ("Numbers commentary can use", lines or ["- None: no input gives a number."]),
                 ("Data gaps the pack will flag", [f"- {g}" for g in gaps])]
    print(json.dumps(rl.write_prep(a.out, "revops-board-deck-check (build_pack)", prof,
                                   {"currency_symbol": cfg["currency_symbol"],
                                    "summary_word_limit": cfg["summary_word_limit"]}, confirm, sections_)))
    return 0


def err(msg, **extra):
    print(json.dumps({"error": msg, **extra}))
    return 1


def run():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kind", choices=KINDS)
    for key in INPUTS:
        ap.add_argument("--" + key.replace("_", "-"), dest=key)
    ap.add_argument("--commentary", help="commentary.json: situation, findings, resolution, recommendations, asks")
    ap.add_argument("--definitions", help="definitions.json for the check: metric names, aliases, formula and "
                                          "window (adds to or overrides the built-in ones, e.g. NRR on a quarter)")
    ap.add_argument("--root", help="folder the claims' source paths are written relative to (default: the inputs' "
                                   "common parent)")
    ap.add_argument("--config")
    ap.add_argument("--pptx", action="store_true", help="also write pack.pptx (structure-checked, plain text slides)")
    ap.add_argument("--prep", action="store_true", help="list the inputs and the numbers commentary can use, then stop")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.prep:
        return prep(a)
    if not a.kind:
        print("--kind is required (qbr, board_pack or board_deck)", file=sys.stderr)
        return 2
    return build(a)


def main():
    try:
        return run()
    except InputError as e:
        return err(str(e))
    except cc.InputError as e:
        return err(str(e))
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 2
    except Exception as e:  # never show a traceback: report the error as JSON
        return err(f"unexpected error ({type(e).__name__}): {e}")


if __name__ == "__main__":
    sys.exit(main())
