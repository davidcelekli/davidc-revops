#!/usr/bin/env python3
"""Bench gate (DESIGN section 4): pass/fail a scored run against its frozen baseline.

    python3 bench/gate.py --report bench/reports/<run_id> [--max-runtime 18000]

Exit 1 (with every reason listed) when:
  - no baseline was found, or its data/keys fingerprint differs from this run's (refused: re-baseline);
  - any shard regressed (baseline pass -> candidate fail; a crash is a fail via /ran, so it counts);
  - any skill job crashed, any candidate case is error, missing or unscorable, or a baseline case is absent;
  - a case's expected value differs from the baseline's;
  - the decoy false-positive rate on paired decoys rose;
  - run time (skills + grading) exceeds --max-runtime seconds (default 5 hours: 100 companies, 203,059 checks, take about three on an 8-core laptop, most of it grading).
known_gap cases are reported, never gated, except through `regressed` (a known gap that passed and now fails).
Exit 0 otherwise. Stdout: one JSON object {"verdict", "reasons", ...}. Stdlib only, Python 3.10+.
"""
import argparse
import json
import os
import sys


def judge(sc, max_runtime=18000.0):
    reasons = []
    b = sc["baseline"]
    if not b["found"]:
        reasons.append(f"no baseline found (sha {b['sha'] or 'none'}): freeze one with report.py --slot baseline")
    elif b["fingerprints_match"] is False:
        reasons.append("refused: data or keys fingerprint differs from the baseline's; re-baseline before comparing")
    t = sc["totals"]
    if t["regressed"] > 0:
        shards = sorted(n for n, s in sc["shards"].items() if s["comparison"]["regressed"])
        reasons.append(f"{t['regressed']} case(s) regressed in {', '.join(shards)}")
    bad = t["candidate_error"] + t["candidate_missing"] + t["candidate_unscorable"]
    if bad:
        reasons.append(f"{bad} candidate case(s) error/missing/unscorable "
                       f"({t['candidate_error']}/{t['candidate_missing']}/{t['candidate_unscorable']})")
    crashes = sc.get("jobs_total", {}).get("crashes", 0)
    if crashes:
        reasons.append(f"{crashes} skill job(s) crashed or did not finish")
    if sc.get("dropped_cases"):
        reasons.append(f"{len(sc['dropped_cases'])} baseline case(s) missing from this run")
    if b.get("expected_mismatch"):
        reasons.append(f"{len(b['expected_mismatch'])} case(s) expect a different result than the baseline")
    fp = sc["decoy_fp"]
    if fp.get("candidate_fp", 0) > fp.get("baseline_fp", 0):  # same paired decoys, so counts compare exactly
        reasons.append(f"decoy false positives rose on {fp['paired_decoys']} paired decoys: "
                       f"{fp['baseline_fp']} -> {fp['candidate_fp']}")
    total = sc["runtime"]["total_s"] or 0
    if total > max_runtime:
        reasons.append(f"runtime {total} s exceeds {max_runtime} s")
    return {"verdict": "fail" if reasons else "pass", "reasons": reasons, "run_id": sc["run_id"],
            "baseline": b["sha"], "regressed": t["regressed"], "improved": t["improved"],
            "known_gap_improved": sum(1 for k in sc.get("known_gap", []) if k["improved"]),
            "runtime_s": total}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Gate a scored bench run against its baseline (lane C)")
    ap.add_argument("--report", required=True, help="folder holding scorecard.json (report.py --slot candidate)")
    ap.add_argument("--max-runtime", type=float, default=18000.0)
    a = ap.parse_args(argv)
    path = os.path.join(a.report, "scorecard.json")
    if not os.path.isfile(path):
        print(json.dumps({"verdict": "fail", "reasons": [f"{path} not found"]}))
        return 1
    with open(path, encoding="utf-8") as fh:
        result = judge(json.load(fh), a.max_runtime)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["verdict"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
