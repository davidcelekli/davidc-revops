#!/usr/bin/env python3
"""Backtest the pipeline forecast: replay it at the same point in past quarters and score each method.

For each of the last N completed quarters the forecast is run as it stood on a checkpoint day (by default
day 14, the start of week 3) and again on the quarter's last day, whose "closed won to date" is what the
quarter actually closed. Every method is then scored against that actual: its error, its bias, how often the
actual landed inside the commit-to-best-case range, and how often it landed inside the simulated P10-P90
band, which the forecast report labels "not back-tested". This is that test.

Read-only, like the forecast. It runs pipeline_forecast.py once per checkpoint and once per quarter end with
the same files and config, so every number uses the forecast's own definitions and its as-of rebuild.

Usage (from the pack root):
  python3 skills/revops-pipeline-health-forecast/scripts/backtest.py \\
    --opportunities sample-data/pipeline_opportunities.csv --targets sample-data/pipeline_targets.csv \\
    --stage-history sample-data/pipeline_stage_history.csv --snapshots sample-data/pipeline_snapshots.csv \\
    --close-date-history sample-data/pipeline_close_date_history.csv \\
    --forecast-calls sample-data/pipeline_forecast_calls.csv --as-of 2026-11-30 --quarters 4 --out backtest/
"""

import argparse
import datetime as dt
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline_forecast as pf  # noqa: E402

FORECAST = os.path.join(HERE, "pipeline_forecast.py")
# The methods scored, in report order. Range rows and "closed won to date" are context, not forecasts.
METHODS = ("rep roll-up: commit", "rep roll-up: best case", "rep call", "stage-weighted", "category-weighted",
           "historical conversion", "simulated (P50)", "point estimate")
PASS_THROUGH = ("stage_history", "snapshots", "close_date_history", "forecast_calls", "config")
P_BAND = 0.8     # P10 to P90 should hold the actual about 8 quarters in 10
MIN_QUARTERS = 3   # [pack default] fewer quarters than this and no method is called better than another


def run_forecast(a, as_of, out):
    """Run the forecast as at as_of. Returns (summary, None) or (None, error text)."""
    cmd = [sys.executable, FORECAST, "--opportunities", a.opportunities, "--targets", a.targets,
           "--as-of", as_of.isoformat(), "--out", out]
    for key in PASS_THROUGH:
        if getattr(a, key):
            cmd += ["--" + key.replace("_", "-"), getattr(a, key)]
    if a.fiscal_year_start:
        cmd += ["--fiscal-year-start", str(a.fiscal_year_start)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        try:
            return None, json.loads(p.stdout).get("error") or p.stdout.strip()
        except ValueError:
            return None, (p.stdout or p.stderr).strip()[-300:]
    with open(os.path.join(out, "pipeline_summary.json"), encoding="utf-8") as fh:
        return json.load(fh), None


def method_amounts(summary):
    """{method: amount} for the current quarter, plus the range, the point and the simulated band."""
    f = summary["forecast"]["current"]
    got = {r["method"]: r["amount"] for r in f["rows"]}
    got["point estimate"] = f.get("point")
    sim = f.get("simulation") or {}
    return got, {"low": f.get("low"), "high": f.get("high"), "p10": sim.get("p10"), "p90": sim.get("p90")}


def score_quarter(label, checkpoint, forecast_summary, actual):
    """One row per method for one quarter, and the quarter's range and band results."""
    got, bands = method_amounts(forecast_summary)
    rows = []
    for m in METHODS:
        fc = got.get(m)
        row = {"quarter": label, "checkpoint": checkpoint.isoformat(), "method": m, "forecast": fc, "actual": actual,
               "error": None, "pct_error": None}
        if fc is not None and actual is not None:
            row["error"] = round(fc - actual, 2)
            row["pct_error"] = round((fc - actual) / actual, 4) if actual else None
        rows.append(row)

    def inside(lo, hi):
        if lo is None or hi is None or actual is None:
            return None
        return lo - 0.005 <= actual <= hi + 0.005

    return rows, {"quarter": label, "checkpoint": checkpoint.isoformat(), "actual": actual,
                  "range_low": bands["low"], "range_high": bands["high"], "in_range": inside(bands["low"], bands["high"]),
                  "p10": bands["p10"], "p90": bands["p90"], "in_band": inside(bands["p10"], bands["p90"]),
                  "below_commit": (actual < bands["low"] - 0.005) if bands["low"] is not None and actual is not None
                  else None}


def summarise(rows, quarters):
    """Per method: quarters scored, mean absolute % error, mean signed % error (bias), worst miss, best count."""
    by = {m: [r for r in rows if r["method"] == m and r["pct_error"] is not None] for m in METHODS}
    best = {}
    for q in quarters:
        scored = [r for r in rows if r["quarter"] == q["quarter"] and r["pct_error"] is not None
                  and r["method"] != "point estimate"]
        if scored:
            win = min(scored, key=lambda r: (abs(r["pct_error"]), METHODS.index(r["method"])))
            best[win["method"]] = best.get(win["method"], 0) + 1
    out = []
    for m in METHODS:
        e = [r["pct_error"] for r in by[m]]
        out.append({"method": m, "quarters": len(e),
                    "mape": round(math.fsum(abs(x) for x in e) / len(e), 4) if e else None,
                    "bias": round(math.fsum(e) / len(e), 4) if e else None,
                    "worst": max(e, key=abs) if e else None,
                    "closest_in": best.get(m, 0) if m != "point estimate" else None})
    return out


def band_result(quarters, key):
    seen = [q[key] for q in quarters if q[key] is not None]
    hits = sum(seen)
    low_high = pf.wilson(hits, len(seen)) if seen else None
    return {"quarters": len(seen), "hits": hits, "rate": round(hits / len(seen), 4) if seen else None,
            "low": round(low_high[0], 4) if low_high else None, "high": round(low_high[1], 4) if low_high else None}


def verdicts(methods, band, rng, n_quarters):
    lines = []
    ranked = [m for m in methods if m["mape"] is not None and m["method"] != "point estimate"
              and m["quarters"] == n_quarters]
    ranked.sort(key=lambda m: m["mape"])
    point = next((m for m in methods if m["method"] == "point estimate"), None)
    if n_quarters < MIN_QUARTERS:
        lines.append(f"Only {n_quarters} quarter(s) could be replayed; at least {MIN_QUARTERS} are needed before one "
                     "method is called more accurate than another. Read the table as a first look.")
    elif ranked:
        top = ranked[0]
        lines.append(f"Closest over {n_quarters} quarters: {top['method']}, off by {top['mape']:.0%} on average "
                     f"({'over' if top['bias'] > 0 else 'under'}-forecasting by {abs(top['bias']):.0%} on balance).")
        if point and point["mape"] is not None and point["quarters"] == n_quarters and top["mape"] < point["mape"] - 0.02:
            lines.append(f"The point estimate (median of the model methods) was off by {point['mape']:.0%}: "
                         f"{top['method']} beat it here. Worth asking whether it should lead the forecast call.")
    for m in methods:
        if m["quarters"] >= MIN_QUARTERS and m["bias"] is not None and abs(m["bias"]) >= 0.15:
            lines.append(f"{m['method']} leaned {'high' if m['bias'] > 0 else 'low'} by {abs(m['bias']):.0%} on average.")
    if band["quarters"]:
        lines.append(f"The simulated P10-P90 band held the actual in {band['hits']} of {band['quarters']} quarter(s) "
                     f"(an honest 80% band holds about {P_BAND * band['quarters']:.1f}); 95% interval "
                     f"{band['low']:.0%}-{band['high']:.0%}." +
                     (" It is narrower than the outcomes: it counts each deal's chance but not slips, new deals or "
                      "amount changes, so read it as too confident." if band['high'] < P_BAND else ""))
    if rng["quarters"]:
        lines.append(f"The commit-to-best-case range held the actual in {rng['hits']} of {rng['quarters']} quarter(s).")
    return lines


def checkpoints(as_of, n, day, fy):
    """(label, start, end, checkpoint) for the last n quarters that ended before as_of, oldest first."""
    label, _, _ = pf.fiscal_quarter(as_of, fy)
    out = []
    for k in range(n, 0, -1):
        q, start, end = pf.shift_quarter(label, -k, fy)
        cp = start + dt.timedelta(days=day)
        if cp <= end:
            out.append((q, start, end, cp))
    return out


def fmt_money(x):
    return "n/a" if x is None else pf.money(x)


def fmt_pct(x):
    return "n/a" if x is None else f"{x:+.0%}"


def write_report(path, a, as_of, quarter_rows, methods, band, rng, notes, lines, failures):
    L = ["# Forecast backtest", "",
         f"As of {as_of}. Each of the last {a.quarters} completed quarter(s) was replayed as it stood on day "
         f"{a.checkpoint_day} (checkpoint) and scored against what it closed by its last day. The forecast's own "
         "as-of rebuild sets aside deals, closes, history and calls dated after each checkpoint.", ""]
    L += ["## What the backtest says", ""] + [f"- {x}" for x in lines] + [""]
    L += ["## Accuracy by method", "",
          "| Method | Quarters | Mean abs. error | Bias | Worst miss | Closest in |", "|---|---|---|---|---|---|"]
    for m in methods:
        mape = "n/a" if m["mape"] is None else f"{m['mape']:.0%}"
        L.append(f"| {m['method']} | {m['quarters']} | {mape} | "
                 f"{fmt_pct(m['bias'])} | {fmt_pct(m['worst'])} | "
                 f"{'' if m['closest_in'] is None else m['closest_in']} |")
    L += ["", "Bias is forecast minus actual, as a share of actual: positive means the method called it high.", ""]
    L += ["## Quarter by quarter", "",
          "| Quarter | Checkpoint | Actual | Commit-best case | In range | P10-P90 | In band |", "|---|---|---|---|---|---|---|"]
    for q in quarter_rows:
        L.append(f"| {q['quarter']} | {q['checkpoint']} | {fmt_money(q['actual'])} | {fmt_money(q['range_low'])} - "
                 f"{fmt_money(q['range_high'])} | {'n/a' if q['in_range'] is None else 'yes' if q['in_range'] else 'no'} | "
                 f"{fmt_money(q['p10'])} - {fmt_money(q['p90'])} | "
                 f"{'n/a' if q['in_band'] is None else 'yes' if q['in_band'] else 'no'} |")
    if failures:
        L += ["", "## Not replayed", ""] + [f"- {q}: {e}" for q, e in failures]
    L += ["", "## How to read it", "",
          "- A quarter's forecast can only be as good as the files' memory of that quarter. Without weekly snapshots, "
          "open deals keep today's amount and forecast category, which flatters every method; the replay notes below "
          "say how much was rebuilt.",
          f"- {a.quarters} quarters is a small sample. A method that was closest twice in four quarters may just have "
          "been lucky; look for the same lean (bias) quarter after quarter before changing how the call is made.",
          "- Scores use the forecast's own definitions, so a change to the stage order, the categories or the "
          "thresholds changes the backtest too: run it again after one."]
    if notes:
        L += ["", "## Replay notes", ""] + [f"- {x}" for x in notes]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def fail(msg):
    print(json.dumps({"error": msg}, indent=1))
    return 2


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--opportunities", required=True)
    ap.add_argument("--targets", required=True)
    ap.add_argument("--stage-history", dest="stage_history")
    ap.add_argument("--snapshots")
    ap.add_argument("--close-date-history", dest="close_date_history")
    ap.add_argument("--forecast-calls", dest="forecast_calls")
    ap.add_argument("--config")
    ap.add_argument("--fiscal-year-start", type=int, dest="fiscal_year_start")
    ap.add_argument("--as-of", required=True, help="the backtest replays quarters that ended before this date")
    ap.add_argument("--quarters", type=int, default=4, help="completed quarters to replay (default 4)")
    ap.add_argument("--checkpoint-day", type=int, default=14,
                    help="days into each quarter to replay the forecast (default 14: the start of week 3)")
    ap.add_argument("--keep-runs", action="store_true", help="keep each replayed forecast under OUT/runs/")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    as_of = pf.to_date(a.as_of)
    if not as_of:
        return fail(f"--as-of '{a.as_of}' is not a date; use YYYY-MM-DD")
    if not 1 <= a.quarters <= 12:
        return fail("--quarters must be between 1 and 12")
    if not 0 <= a.checkpoint_day <= 88:
        return fail("--checkpoint-day must be between 0 and 88")
    fy = a.fiscal_year_start
    if not fy and a.config:
        try:
            with open(a.config, encoding="utf-8") as fh:
                fy = json.load(fh).get("fiscal_year_start_month")
        except (OSError, ValueError) as e:
            return fail(f"config could not be read: {e}")
    fy = int(fy or 1)
    if not 1 <= fy <= 12:
        return fail("fiscal year start month must be 1-12")

    os.makedirs(a.out, exist_ok=True)
    # The replays hold full forecast outputs (deal-level CRM data); without --keep-runs they go in a temporary
    # folder that is removed however the run ends.
    scratch = None if a.keep_runs else tempfile.TemporaryDirectory(prefix="backtest-")
    try:
        return replay(a, as_of, fy, os.path.join(a.out, "runs") if scratch is None else scratch.name)
    finally:
        if scratch is not None:
            scratch.cleanup()


def replay(a, as_of, fy, runs):
    rows, quarter_rows, failures, notes = [], [], [], []
    for label, start, end, cp in checkpoints(as_of, a.quarters, a.checkpoint_day, fy):
        s_cp, e1 = run_forecast(a, cp, os.path.join(runs, label, "checkpoint"))
        s_end, e2 = run_forecast(a, end, os.path.join(runs, label, "quarter_end"))
        if e1 or e2:
            failures.append((label, e1 or e2))
            continue
        if s_cp["current_quarter"] != label or s_end["current_quarter"] != label:
            failures.append((label, "the forecast placed the checkpoint in another quarter; check the fiscal year"))
            continue
        actual = next((r["amount"] for r in s_end["forecast"]["current"]["rows"] if r["method"] == "closed won to date"),
                      None)
        r, q = score_quarter(label, cp, s_cp, actual)
        rows += r
        quarter_rows.append(q)
        rb = s_cp.get("as_of_rebuild") or {}
        later = sum(v for k, v in (s_cp.get("rows") or {}).items() if k.endswith("_after_as_of"))
        notes.append(f"{label} at {cp}: {rb.get('dropped_created_after', 0)} later deals left out, "
                     f"{rb.get('reopened_closed_after', 0)} later closes reopened, {later} later history rows ignored"
                     + ("" if a.snapshots else "; no snapshots, so open deals keep today's amount and category") + ".")

    if not quarter_rows:
        return fail("no quarter could be replayed: " + "; ".join(f"{q}: {e}" for q, e in failures) if failures
                    else "no completed quarter before --as-of")
    methods = summarise(rows, quarter_rows)
    band, rng = band_result(quarter_rows, "in_band"), band_result(quarter_rows, "in_range")
    lines = verdicts(methods, band, rng, len(quarter_rows))

    pf.write_csv(os.path.join(a.out, "backtest.csv"), rows,
                 ["quarter", "checkpoint", "method", "forecast", "actual", "error", "pct_error"])
    pf.write_csv(os.path.join(a.out, "backtest_quarters.csv"), quarter_rows,
                 ["quarter", "checkpoint", "actual", "range_low", "range_high", "in_range", "p10", "p90", "in_band",
                  "below_commit"])
    summary = {"as_of": as_of.isoformat(), "fiscal_year_start_month": fy, "checkpoint_day": a.checkpoint_day,
               "quarters_requested": a.quarters, "quarters_replayed": len(quarter_rows), "methods": methods,
               "simulated_band": band, "commit_best_case_range": rng, "quarters": quarter_rows,
               "not_replayed": [{"quarter": q, "error": e} for q, e in failures], "replay_notes": notes,
               "verdicts": lines}
    with open(os.path.join(a.out, "backtest_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    write_report(os.path.join(a.out, "backtest.md"), a, as_of, quarter_rows, methods, band, rng, notes, lines, failures)
    print(json.dumps({"out": a.out, "quarters_replayed": len(quarter_rows), "not_replayed": len(failures)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
