"""Score fixed-horizon forecast intervals and renewal health probabilities."""

import argparse
import csv
import json
import math
import statistics
from pathlib import Path


def number(value):
    if value in (None, ""):
        return None
    if isinstance(value, bool):
        raise ValueError("expected a number, got a boolean")
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError(f"expected a finite number: {value!r}")
    return parsed


def mean(values):
    return statistics.fmean(values) if values else None


def forecast_summary(quarters, coverage=0.8):
    """P10–P90 interval coverage and score, in one company's reporting currency."""
    if not 0 < coverage < 1:
        raise ValueError("nominal coverage must be between 0 and 1")
    widths, scores = [], []
    below = above = missing = 0
    seen = set()
    for row in quarters:
        key = row["quarter"], row["checkpoint"]
        if key in seen:
            raise ValueError(f"duplicate forecast snapshot {key}")
        seen.add(key)
        actual, lower, upper = (number(row.get(field)) for field in ("actual", "p10", "p90"))
        if None in (actual, lower, upper):
            missing += 1
            continue
        if lower > upper:
            raise ValueError(f"forecast bounds cross for {key}")
        miss = max(lower - actual, actual - upper, 0)
        width = upper - lower
        widths.append(width)
        scores.append(width + 2 * miss / (1 - coverage))
        below += actual < lower
        above += actual > upper
    n = len(widths)
    return {"snapshots": n + missing, "scored": n, "missing": missing, "nominal_coverage": coverage,
            "inside": n - below - above, "below": below, "above": above,
            "observed_coverage": (n - below - above) / n if n else None,
            "mean_width": mean(widths), "mean_interval_score": mean(scores)}


def health_summary(rows):
    """Keep unscored accounts in coverage and compute a Brier score only for probabilities."""
    bands, probabilities, errors = {}, [], []
    seen = set()
    mature = missing_outcomes = unscored = unscored_churns = churns = 0
    for row in rows:
        key = row["case_id"]
        if not key or key in seen:
            raise ValueError(f"duplicate or blank renewal case ID {key!r}")
        seen.add(key)
        outcome = number(row.get("churned"))
        if outcome is None:
            missing_outcomes += 1
            continue
        if outcome not in (0, 1):
            raise ValueError(f"{key}: churned must be 0 or 1")
        mature += 1
        churns += int(outcome)
        raw_band = (row.get("band") or "").strip().lower()
        probability = number(row.get("probability"))
        band_name = raw_band if raw_band and raw_band != "unknown" else "unknown"
        if band_name == "unknown" and probability is None:
            unscored += 1
            unscored_churns += int(outcome)
        band = bands.setdefault(band_name, {"accounts": 0, "churns": 0})
        band["accounts"] += 1
        band["churns"] += int(outcome)
        if probability is not None:
            if not 0 <= probability <= 1:
                raise ValueError(f"{key}: probability must be between 0 and 1")
            probabilities.append((probability, outcome))
            errors.append((probability - outcome) ** 2)
    base = churns / mature if mature else None
    for band in bands.values():
        rate = band["churns"] / band["accounts"]
        band.update(observed_churn_rate=rate, lift=rate / base if base else None)
    bins = []
    for i in range(5):
        start, end = i / 5, (i + 1) / 5
        pairs = [(p, y) for p, y in probabilities if start <= p < end or p == end == 1]
        bins.append({"lower": start, "upper": end, "n": len(pairs),
                     "mean_probability": mean([p for p, _ in pairs]), "observed_churn_rate": mean([y for _, y in pairs])})
    return {"mature_outcomes": mature, "missing_outcomes": missing_outcomes, "unscored": unscored,
            "churns": churns, "unscored_churns": unscored_churns, "base_churn_rate": base, "bands": bands,
            "probabilities_scored": len(probabilities), "mean_brier_score": mean(errors),
            "probability_bins": bins if probabilities else []}


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    forecast = sub.add_parser("forecast", help="use one or more backtest_summary.json files")
    forecast.add_argument("backtests", nargs="+", type=Path)
    health = sub.add_parser("health", help="use one CSV with case_id, churned, band and optional probability")
    health.add_argument("observations", type=Path)
    args = parser.parse_args()
    try:
        if args.mode == "forecast":
            results = []
            for path in args.backtests:
                data = json.loads(path.read_text(encoding="utf-8"))
                score = forecast_summary(data["quarters"])
                score.update(file=str(path), checkpoint_day=data["checkpoint_day"],
                             quarters_requested=data["quarters_requested"], not_replayed=len(data["not_replayed"]))
                results.append(score)
            all_scored = sum(row["scored"] for row in results)
            inside = sum(row["inside"] for row in results)
            checkpoints = sorted({row["checkpoint_day"] for row in results})
            result = {"series": results, "checkpoint_days": checkpoints, "scored": all_scored,
                      "inside": inside, "observed_coverage": inside / all_scored if all_scored and len(checkpoints) == 1 else None}
        else:
            result = health_summary(read_rows(args.observations))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
