#!/usr/bin/env python3
"""Run gradia's agent_eval over every shard and write the bench scorecard, or freeze a baseline.
Credit: Gradia (https://www.gradiahq.com), an independent AI research lab; its evaluation harness is called by path, no code copied.

    python3 bench/report.py --cases bench/out/<run_id>/cases --slot candidate [--baseline <sha>]
                            [--out bench/reports/<run_id>] [--workers 16]
    python3 bench/report.py --cases bench/out/<run_id>/cases --slot baseline     # freeze
                            [--from-report bench/reports/<run_id>]               # reuse that report's attempts

Candidate: each shard goes through `python3 <gradia>/gradia/agent_eval.py --cases <shard> --agent
bench/adapter.py:grade --slot candidate --output <fresh>` (shards run concurrently). The frozen baseline
attempts are joined by case id into a merged dataset (expected values must agree), then
gradia.evaluation_checks.evaluate, imported by file path, scores baseline vs candidate. Writes
<out>/REPORT.md, <out>/scorecard.json, results/, merged/, evaluations/.

Baseline: same runner with --slot baseline into bench/baselines/<pack_sha>/shards/, plus manifest.json
(fingerprints) and bench/baselines/current (the sha the gate compares against by default). Write-once:
an existing baseline folder or output file is never replaced. With --from-report the attempts are taken from a
finished candidate report of the same run (same pack, data, keys and cases) instead of grading every case again.

Nothing is written inside gradia-main (bytecode writing is off for the import and the runner).
Stdlib only, Python 3.10+.
"""
import argparse
import concurrent.futures
import importlib.util
import json
import os
import statistics
import subprocess
import sys
import time

BENCH = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BENCH)
sys.path.insert(0, BENCH)
import adapter  # noqa: E402

DEFAULT_GRADIA = os.environ.get("GRADIA_HOME", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gradia-main"))
CLASSES = ("recall", "decoy", "messy", "numeric", "robust")
SLICE_TAGS = ("motion", "model", "era", "size_band", "crm_style", "currency")
STATES = ("pass", "fail", "missing", "error", "unscorable")


class Refused(Exception):
    pass


def rel(path):
    p = os.path.abspath(path)
    r = os.path.relpath(p, REPO)
    return p if r.startswith("..") else r.replace(os.sep, "/")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False) + "\n")


def load_evaluate(gradia_home):
    """gradia.evaluation_checks.evaluate, imported from its file (it imports gradia.* siblings)."""
    path = os.path.join(gradia_home, "gradia", "evaluation_checks.py")
    if not os.path.isfile(path):
        raise Refused(f"gradia not found at {gradia_home}")
    sys.dont_write_bytecode = True
    if gradia_home not in sys.path:
        sys.path.insert(0, gradia_home)
    spec = importlib.util.spec_from_file_location("gradia.evaluation_checks", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.evaluate


def run_agent_eval(gradia_home, shard_path, slot, output, timeout):
    if os.path.exists(output):
        raise Refused(f"{rel(output)} exists; agent_eval outputs are write-once")
    os.makedirs(os.path.dirname(output), exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    argv = [sys.executable, os.path.join(gradia_home, "gradia", "agent_eval.py"), "--cases", shard_path,
            "--agent", os.path.join(BENCH, "adapter.py") + ":grade", "--slot", slot, "--output", output,
            "--timeout", str(timeout)]
    r = subprocess.run(argv, capture_output=True, text=True, env=env, cwd=REPO)
    if not os.path.isfile(output):
        raise Refused(f"agent_eval wrote no output for {os.path.basename(shard_path)}: {r.stderr.strip()[-300:]}")
    return r.returncode


def run_shards(gradia_home, cases_dir, names, slot, out_dir, workers, timeout):
    outputs = {n: os.path.join(out_dir, f"{n}.{slot}.json") for n in names}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futs = {pool.submit(run_agent_eval, gradia_home, os.path.join(cases_dir, f"{n}.json"), slot, outputs[n],
                            timeout): n for n in names}
        codes = {futs[f]: f.result() for f in concurrent.futures.as_completed(futs)}
    return {n: adapter.load_json(outputs[n]) for n in sorted(names)}, codes


# ------------------------------------------------------------------ baseline

def baseline_root(baselines):
    return adapter.resolve(baselines or os.path.join(BENCH, "baselines"))


def resolve_baseline(baselines, sha):
    root = baseline_root(baselines)
    if not sha:
        cur = os.path.join(root, "current")
        if not os.path.isfile(cur):
            return None, None
        with open(cur, encoding="utf-8") as fh:
            sha = fh.read().strip()
    d = os.path.join(root, sha)
    if not os.path.isfile(os.path.join(d, "manifest.json")):
        return sha, None
    return sha, d


def write_lines(path, ds):
    """One case per line: a baseline of 200,000 cases stays small and its diffs stay readable."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    head = {k: v for k, v in ds.items() if k != "cases"}
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(head, sort_keys=True, ensure_ascii=False)[:-1] + ', "cases": [\n')
        fh.write(",\n".join(json.dumps(c, sort_keys=True, ensure_ascii=False) for c in ds["cases"]) + "\n]}\n")


def attempts_from_report(report_dir, index):
    """shard -> dataset whose baseline attempts are a finished report's candidate attempts, after checking that
    the report graded exactly this run: same pack, data, keys, shards, cases and expected values."""
    sc = adapter.load_json(os.path.join(report_dir, "scorecard.json"))
    for k in ("pack_sha", "data_fingerprint", "keys_fingerprint", "run_dir"):
        if sc.get(k) != index[k]:
            raise Refused(f"{rel(report_dir)} graded another run: {k} differs")
    if sorted(sc["shards"]) != sorted(index["shards"]):
        raise Refused(f"{rel(report_dir)} graded other shards")
    out, seen = {}, set()
    for name in sorted(index["shards"]):
        ds = adapter.load_json(os.path.join(report_dir, "results", f"{name}.candidate.json"))
        cases = []
        for c in ds["cases"]:
            if "candidate" not in c or c["id"] not in index["cases"]:
                raise Refused(f"{name}: case {c['id']} has no attempt or is not in this run")
            seen.add(c["id"])
            cases.append({"id": c["id"], "expected": c["expected"], "baseline": c["candidate"]})
        out[name] = dict({k: v for k, v in ds.items() if k != "cases"}, cases=cases)
    if len(seen) != len(index["cases"]):
        raise Refused(f"{rel(report_dir)} has {len(seen)} of {len(index['cases'])} cases")
    return out


def freeze_baseline(a, index, gradia_home):
    sha = index["pack_sha"]
    root = baseline_root(a.baselines)
    d = os.path.join(root, sha)
    if os.path.exists(d):
        raise Refused(f"baseline {rel(d)} exists; baselines are write-once")
    names = sorted(index["shards"])
    if a.from_report:
        results = attempts_from_report(a.from_report, index)
        for name in names:
            write_lines(os.path.join(d, "shards", f"{name}.baseline.json"), results[name])
    else:
        results, _ = run_shards(gradia_home, a.cases, names, "baseline", os.path.join(d, "shards"), a.workers,
                                a.timeout)
    counts = {s: 0 for s in ("completed", "error")}
    for ds in results.values():
        for c in ds["cases"]:
            counts[c["baseline"]["status"]] = counts.get(c["baseline"]["status"], 0) + 1
    manifest = {"schema": "revops-bench.baseline.v1", "pack_sha": sha, "run_dir": index["run_dir"],
                "data_fingerprint": index["data_fingerprint"], "keys_fingerprint": index["keys_fingerprint"],
                "shards": names, "cases": len(index["cases"]), "attempts": counts}
    if a.from_report:
        manifest["run_dir"] = "bench/out/" + os.path.basename(adapter.resolve(index["run_dir"]).rstrip("/"))
        manifest["frozen_from"] = "the candidate attempts of this run's report"
    write_json(os.path.join(d, "manifest.json"), manifest)
    with open(os.path.join(root, "current"), "w", encoding="utf-8") as fh:
        fh.write(sha + "\n")
    return manifest


def baseline_attempts(bdir):
    """case id -> (expected, baseline attempt) across every frozen shard."""
    out = {}
    sd = os.path.join(bdir, "shards")
    for name in sorted(os.listdir(sd)):
        if name.endswith(".baseline.json"):
            for c in adapter.load_json(os.path.join(sd, name))["cases"]:
                if "baseline" in c:
                    out[c["id"]] = (c["expected"], c["baseline"])
    return out


# ------------------------------------------------------------------ metrics

def rate(num, den):
    return round(num / den, 4) if den else None


def is_fp(output, row):
    """A decoy false positive: the skill ran and the located result differs from the decoy's expected hit
    (most decoys expect hit false; a positive decoy such as flag == 'Within cap' expects hit true)."""
    out = output or {}
    return out.get("ran") is True and out.get("hit") is not row["exp_hit"]


def metrics(rows):
    """rows: dicts with class, candidate status, candidate output. known_gap rows must be filtered out first."""
    m = {"cases": len(rows), "passed": sum(r["status"] == "pass" for r in rows)}
    m["pass_rate"] = rate(m["passed"], m["cases"])
    for cls in CLASSES:
        sub = [r for r in rows if r["class"] == cls]
        m[cls] = {"n": len(sub), "pass": sum(r["status"] == "pass" for r in sub)}
    m["recall"]["rate"] = rate(m["recall"]["pass"], m["recall"]["n"])
    decoys = [r for r in rows if r["class"] == "decoy"]
    fp = sum(1 for r in decoys if is_fp(r.get("output"), r))
    m["decoy"].update(fp=fp, fp_rate=rate(fp, len(decoys)))
    for cls in ("messy", "numeric", "robust"):
        m[cls]["rate"] = rate(m[cls]["pass"], m[cls]["n"])
    m["not_ran"] = sum(1 for r in rows if (r.get("output") or {}).get("ran") is False or r["status"] == "error")
    return m


def job_stats(run_root, manifest):
    by_skill = {}
    for j in manifest["jobs"]:
        rp = os.path.join(run_root, j["slug"], j["skill"], j["run"], "run.json")
        rec = adapter.load_json(rp) if os.path.isfile(rp) else {}
        crash = bool(rec.get("traceback") or rec.get("timed_out") or rec.get("harness_error")
                     or (rec.get("exit_code") is None and not rec.get("skipped")))
        s = by_skill.setdefault(j["skill"], {"jobs": 0, "crashes": 0, "nonzero": 0, "skipped": 0, "runtimes": []})
        s["jobs"] += 1
        s["crashes"] += crash
        s["skipped"] += bool(rec.get("skipped"))
        s["nonzero"] += rec.get("exit_code") not in (0, None)
        s["runtimes"].append(float(rec.get("runtime_s") or 0.0))
    out = {}
    for skill in sorted(by_skill):
        s = by_skill[skill]
        out[skill] = {"jobs": s["jobs"], "crashes": s["crashes"], "crash_rate": rate(s["crashes"], s["jobs"]),
                      "nonzero_exit": s["nonzero"], "skipped": s["skipped"],
                      "runtime_p50_s": round(statistics.median(s["runtimes"]), 3) if s["runtimes"] else None,
                      "runtime_max_s": round(max(s["runtimes"]), 3) if s["runtimes"] else None}
    allj = [x for s in by_skill.values() for x in s["runtimes"]]
    crashes = sum(s["crashes"] for s in by_skill.values())
    jobs = sum(s["jobs"] for s in by_skill.values())
    total = {"jobs": jobs, "crashes": crashes, "crash_rate": rate(crashes, jobs),
             "runtime_p50_s": round(statistics.median(allj), 3) if allj else None,
             "runtime_max_s": round(max(allj), 3) if allj else None}
    return out, total


def why(row, index):
    """One line on a failed case from the adapter output (never file contents)."""
    out = row.get("output") or {}
    if row["status"] != "fail":
        return f"{row['status']}: {row['reason']}"
    if out.get("error"):
        return f"adapter error {out['error']}"
    if out.get("ran") is False:
        return "not ran: nonzero exit, output file missing, or `requires` not met"
    exp = index["cases"][row["id"]]["expect"]
    if "rel_tol" in exp:
        return f"value {out.get('value')} vs expected {exp['value']} (rel_err {out.get('rel_err')})"
    if "at_least" in exp:
        return f"value {out.get('value')} below at_least {exp['at_least']}"
    return f"hit {out.get('hit')} but expected {exp.get('hit')}"


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def render_md(sc):
    L = [f"# revops bench report: {sc['run_id']}", "",
         f"Pack `{sc['pack_sha']}`; data `{sc['data_fingerprint'][:12]}`; keys `{sc['keys_fingerprint'][:12]}`; "
         f"baseline `{sc['baseline']['sha'] or 'none'}` ({'found' if sc['baseline']['found'] else 'missing'}"
         f"{'' if sc['baseline']['fingerprints_match'] in (True, None) else ', FINGERPRINT MISMATCH'}).", "",
         f"Runtime: skills {sc['runtime']['run_skills_wall_s']} s, grading {sc['runtime']['report_wall_s']} s, "
         f"total {sc['runtime']['total_s']} s.", "",
         "Scores exclude known_gap cases (listed at the end). Descriptive supplied-output checks via gradia; "
         "not a native task grade.", "", "## Per skill", "",
         "| Skill | Cases | Recall | Decoy FP | Messy | Numeric | Robust | Crash rate | p50 s | max s |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for skill, m in list(sc["per_skill"].items()) + [("**overall**", sc["overall"])]:
        js = sc["jobs"].get(skill) if skill in sc["jobs"] else sc["jobs_total"] if skill == "**overall**" else {}
        js = js or {}
        L.append(f"| {skill} | {m['cases']} | {pct(m['recall']['rate'])} ({m['recall']['pass']}/{m['recall']['n']}) | "
                 f"{pct(m['decoy']['fp_rate'])} ({m['decoy']['fp']}/{m['decoy']['n']}) | {pct(m['messy']['rate'])} | "
                 f"{pct(m['numeric']['rate'])} | {pct(m['robust']['rate'])} | {pct(js.get('crash_rate'))} | "
                 f"{js.get('runtime_p50_s', 'n/a')} | {js.get('runtime_max_s', 'n/a')} |")
    L += ["", "## Slices (pass rate, recall, decoy FP)", ""]
    for tag in SLICE_TAGS:
        vals = sc["slices"].get(tag, {})
        if not vals:
            continue
        L.append(f"- **{tag}**: " + "; ".join(
            f"{v} {pct(m['pass_rate'])} (n={m['cases']}, recall {pct(m['recall']['rate'])}, "
            f"FP {pct(m['decoy']['fp_rate'])})" for v, m in vals.items()))
    t = sc["totals"]
    L += ["", "## Baseline comparison", "",
          f"Paired {t['paired']}, unpaired {t['unpaired']}, improved {t['improved']}, regressed {t['regressed']}; "
          f"candidate fail {t['candidate_fail']}, error {t['candidate_error']}, missing {t['candidate_missing']}, unscorable "
          f"{t['candidate_unscorable']}; decoy FP baseline {pct(sc['decoy_fp']['baseline'])} vs candidate "
          f"{pct(sc['decoy_fp']['candidate'])} on {sc['decoy_fp']['paired_decoys']} paired decoys; "
          f"baseline cases missing from this run: {len(sc['dropped_cases'])}.", "",
          "| Shard | Cases | Candidate pass/fail/err | Baseline pass/fail | Improved | Regressed |", "|---|---|---|---|---|---|"]
    for name, s in sc["shards"].items():
        c, b = s["candidate"], s["baseline"]
        L.append(f"| {name} | {s['total']} | {c['pass']}/{c['fail']}/{c['error'] + c['missing'] + c['unscorable']} | "
                 f"{b['pass']}/{b['fail']} | {s['comparison']['improved']} | {s['comparison']['regressed']} |")
    L += ["", "## Failing cases (candidate)", ""]
    fails = sc["failing_cases"]
    L += [f"- `{f['id']}` ({f['class']}, {f['finding_type']}): {f['reason']}" for f in fails[:200]] or ["None."]
    if len(fails) > 200:
        L.append(f"- ... {len(fails) - 200} more in scorecard.json")
    L += ["", "## Known gaps", ""]
    L += [f"- `{k['id']}` ({k['known_gap']}): candidate {k['candidate']}, baseline {k['baseline']}"
          f"{' - IMPROVED' if k['improved'] else ''}" for k in sc["known_gap"]] or ["None."]
    return "\n".join(L) + "\n"


def score(a, index, gradia_home, evaluate, out_dir, started):
    names = sorted(index["shards"])
    results, _ = run_shards(gradia_home, a.cases, names, "candidate", os.path.join(out_dir, "results"), a.workers,
                            a.timeout)
    sha, bdir = resolve_baseline(a.baselines, a.baseline)
    bman = adapter.load_json(os.path.join(bdir, "manifest.json")) if bdir else None
    battempts = baseline_attempts(bdir) if bdir else {}
    rows, shard_out, mismatched = [], {}, []
    totals = {"paired": 0, "unpaired": 0, "improved": 0, "regressed": 0, "candidate_fail": 0, "candidate_error": 0,
              "candidate_missing": 0, "candidate_unscorable": 0}
    for name in names:
        ds = results[name]
        for c in ds["cases"]:
            if c["id"] in battempts:
                bexp, batt = battempts[c["id"]]
                if bexp != c["expected"]:
                    mismatched.append(c["id"])
                else:
                    c["baseline"] = batt
        write_json(os.path.join(out_dir, "merged", f"{name}.json"), ds)
        config = index["shards"][name]["config"]
        ev = evaluate(ds, config, [c["id"] for c in ds["cases"]])
        write_json(os.path.join(out_dir, "evaluations", f"{name}.json"), ev)
        shard_out[name] = {"total": ev["selected"], "candidate": ev["candidate"], "baseline": ev["baseline"],
                           "comparison": ev["comparison"]}
        for k in ("paired", "unpaired", "improved", "regressed"):
            totals[k] += ev["comparison"][k]
        for k in ("fail", "error", "missing", "unscorable"):
            totals[f"candidate_{k}"] += ev["candidate"][k]
        by_id = {c["id"]: c for c in ds["cases"]}
        for row in ev["rows"]:
            meta = index["cases"][row["id"]]
            att = by_id[row["id"]].get("candidate") or {}
            batt = by_id[row["id"]].get("baseline") or {}
            rows.append({"id": row["id"], "skill": meta["skill"], "class": meta["class"],
                         "exp_hit": bool(meta["expect"].get("hit", True)),
                         "finding_type": meta["finding_type"], "known_gap": meta.get("known_gap"),
                         "tags": meta["tags"], "status": row["candidate"]["status"],
                         "reason": row["candidate"].get("reason", ""), "baseline_status": row["baseline"]["status"],
                         "output": att.get("output"), "baseline_output": batt.get("output")})
    scored = [r for r in rows if not r["known_gap"]]
    per_skill = {s: metrics([r for r in scored if r["skill"] == s]) for s in sorted({r["skill"] for r in rows})}
    slices = {}
    for tag in SLICE_TAGS:
        vals = sorted({str(r["tags"].get(tag)) for r in scored})
        slices[tag] = {v: metrics([r for r in scored if str(r["tags"].get(tag)) == v]) for v in vals}
    paired_decoys = [r for r in scored if r["class"] == "decoy" and r["baseline_status"] in ("pass", "fail")
                     and r["status"] in ("pass", "fail")]
    cfp = sum(is_fp(r["output"], r) for r in paired_decoys)
    bfp = sum(is_fp(r["baseline_output"], r) for r in paired_decoys)
    decoy_fp = {"paired_decoys": len(paired_decoys), "candidate_fp": cfp, "baseline_fp": bfp,
                "candidate": rate(cfp, len(paired_decoys)), "baseline": rate(bfp, len(paired_decoys))}
    run_root = adapter.resolve(index["run_dir"])
    manifest = adapter.load_json(os.path.join(run_root, "manifest.json"))
    jobs, jobs_total = job_stats(run_root, manifest)
    current_ids = set(index["cases"])
    report_wall = round(time.monotonic() - started, 3)
    fp_match = None if not bman else (bman["data_fingerprint"] == index["data_fingerprint"]
                                      and bman["keys_fingerprint"] == index["keys_fingerprint"])
    sc = {"schema": "revops-bench.scorecard.v1", "run_id": os.path.basename(run_root.rstrip("/")),
          "run_dir": index["run_dir"], "pack_sha": index["pack_sha"], "data_fingerprint": index["data_fingerprint"],
          "keys_fingerprint": index["keys_fingerprint"],
          "baseline": {"sha": sha, "found": bool(bman), "fingerprints_match": fp_match,
                       "data_fingerprint": bman["data_fingerprint"] if bman else None,
                       "keys_fingerprint": bman["keys_fingerprint"] if bman else None,
                       "expected_mismatch": sorted(mismatched)},
          "runtime": {"run_skills_wall_s": manifest.get("wall_time_s"), "report_wall_s": report_wall,
                      "total_s": round((manifest.get("wall_time_s") or 0) + report_wall, 3)},
          "overall": metrics(scored), "per_skill": per_skill, "slices": slices, "jobs": jobs,
          "jobs_total": jobs_total, "shards": shard_out, "totals": totals, "decoy_fp": decoy_fp,
          "dropped_cases": sorted(set(battempts) - current_ids),
          "failing_cases": [{"id": r["id"], "class": r["class"], "finding_type": r["finding_type"],
                             "status": r["status"], "reason": why(r, index)}
                            for r in sorted(scored, key=lambda r: r["id"]) if r["status"] != "pass"],
          "known_gap": [{"id": r["id"], "skill": r["skill"], "known_gap": r["known_gap"], "candidate": r["status"],
                         "baseline": r["baseline_status"], "improved": r["status"] == "pass"}
                        for r in sorted(rows, key=lambda r: r["id"]) if r["known_gap"]]}
    write_json(os.path.join(out_dir, "scorecard.json"), sc)
    with open(os.path.join(out_dir, "REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write(render_md(sc))
    return sc


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score a bench run with gradia (lane C)")
    ap.add_argument("--cases", required=True, help="folder written by make_cases.py")
    ap.add_argument("--slot", required=True, choices=("candidate", "baseline"))
    ap.add_argument("--out", help="fresh report folder (candidate; default bench/reports/<run_id>)")
    ap.add_argument("--baseline", help="baseline pack sha (default: bench/baselines/current)")
    ap.add_argument("--baselines", help="baselines root (default bench/baselines)")
    ap.add_argument("--from-report", help="with --slot baseline: freeze this finished candidate report's attempts")
    ap.add_argument("--gradia", default=DEFAULT_GRADIA)
    ap.add_argument("--workers", type=int, default=min(16, 2 * (os.cpu_count() or 2)),
                    help="concurrent shards (agent_eval is latency-bound: ~1 s per case on one worker)")
    ap.add_argument("--timeout", type=float, default=60.0, help="agent_eval per-case seconds (<= 300)")
    a = ap.parse_args(argv)
    started = time.monotonic()
    try:
        index = adapter.load_json(os.path.join(a.cases, "index.json"))
        evaluate = load_evaluate(a.gradia)
        if a.from_report and a.slot != "baseline":
            raise Refused("--from-report goes with --slot baseline")
        if a.slot == "baseline":
            m = freeze_baseline(a, index, a.gradia)
            print(json.dumps({"baseline": m["pack_sha"], "shards": len(m["shards"]), "cases": m["cases"],
                              "attempts": m["attempts"]}, sort_keys=True))
            return 0
        run_id = os.path.basename(adapter.resolve(index["run_dir"]).rstrip("/"))
        out = a.out or os.path.join(BENCH, "reports", run_id)
        if os.path.isdir(out) and os.listdir(out):
            raise Refused(f"{rel(out)} is not empty; reports are write-once")
        sc = score(a, index, a.gradia, evaluate, out, started)
    except Refused as e:
        print(json.dumps({"error": str(e)}))
        return 2
    o = sc["overall"]
    print(json.dumps({"report": rel(os.path.join(out, "REPORT.md")), "cases": o["cases"], "pass_rate": o["pass_rate"],
                      "recall": o["recall"]["rate"], "decoy_fp_rate": o["decoy"]["fp_rate"],
                      "regressed": sc["totals"]["regressed"], "baseline_found": sc["baseline"]["found"],
                      "runtime_total_s": sc["runtime"]["total_s"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
