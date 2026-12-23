#!/usr/bin/env python3
"""Before/after check for the dashboard metric guard and the data audit's placeholder-date check.

Credit: Gradia (https://www.gradiahq.com), an independent AI research lab. Its calibration statistics
(Wilson intervals, Cohen's kappa) are called by path, no code copied, and its promotion-gate method is
followed: a change counts only if it beats a do-nothing control and a refuse-everything control, against an
oracle that is right by construction.

Two skills roots are compared: --before (e.g. a checkout of main) and --after (this branch). Each part runs
the skills' own code from that root in a subprocess.

1. Wiki x simulated data. For every metric in the wiki's catalogue, four widget shapes over seeded
   simulated data: one row per period (line), one row per segment per period (column, segment as a filter),
   a tile over every period and segment (counter, period as a date filter), and segments stacked
   (stacked_column). The truth is arithmetic, not a label: each CSV is made from simulated numerators and
   denominators (rates), amounts (totals) or levels at dates (balances); the number the page would show is
   the widget's default aggregation (a sum) of the CSV; the true number is the metric's definition applied
   to the raw parts. A case "shows a wrong number" when they differ by more than 0.5%. A spec is accepted
   when validation returns no errors. The before arm cannot read "metric", so it is given the spec without
   it: what an author gets today.
2. No harm. With "metric" left out, the after arm must decide every case as the before arm does, and every
   example dashboard (examples/<skill> folders and the templates) must build to the same page apart from
   notes the after arm adds.
3. Data audit. sample-data/crm_opportunities.csv as given, and a copy with placeholder dates planted in a
   seeded 10% of deals; findings per arm.

    python3 bench/guard_ab.py --before ../revops-skills-base --after . [--gradia DIR] [--out FILE]
Exit 0 when the after arm passes the gate, 1 otherwise.
"""
import argparse
import csv
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
BENCH = os.path.dirname(os.path.abspath(__file__))
DEFAULT_GRADIA = os.environ.get("GRADIA_HOME", os.path.join(os.path.dirname(os.path.dirname(BENCH)), "gradia-main"))
SEED = 20261222
PERIODS = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31", "2026-06-30"]
SEGMENTS = ["SMB", "Mid-market", "Enterprise"]
TOL = 0.005


# ---------------------------------------------------------------- simulated data with known truth

def simulate(rec, rng):
    """Per (period, segment): the parts the metric is made of, the value a CSV row would hold, and the truth."""
    parts = {}
    for p in PERIODS:
        for s in SEGMENTS:
            if rec["additivity"] == "non_additive":
                den = rng.randint(40, 400)
                num = round(den * rng.uniform(0.2, 1.3), 2)
                parts[(p, s)] = {"num": num, "den": den, "value": round(100 * num / den, 4)}
            else:
                parts[(p, s)] = {"value": round(rng.uniform(1e4, 5e5), 2)}
    return parts


def truth(rec, parts, periods, segments):
    """The metric over a group of cells, by its definition."""
    cells = [parts[(p, s)] for p in periods for s in segments]
    if rec["additivity"] == "non_additive":
        return 100 * sum(c["num"] for c in cells) / sum(c["den"] for c in cells)
    if rec["additivity"] == "balance":
        last = max(periods)     # a level: the latest date's, summed across segments
        return sum(parts[(last, s)]["value"] for s in segments)
    return sum(c["value"] for c in cells)


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def make_cases(recs, root):
    """Four widget shapes per metric; each with the number the page shows and the true number per group."""
    rng = random.Random(SEED)
    cases = []
    for rec in recs:
        parts = simulate(rec, rng)
        slug = rec["slug"]
        fmt_ = "0.0%" if rec["additivity"] == "non_additive" else "$0,0"
        total = os.path.join(root, f"{slug}__total.csv")
        # one row per period: the metric already computed over all segments
        write_csv(total, ["period", "value"],
                  [[p, round(truth(rec, parts, [p], SEGMENTS), 4)] for p in PERIODS])
        split = os.path.join(root, f"{slug}__split.csv")
        write_csv(split, ["period", "segment", "value"], [[p, s, parts[(p, s)]["value"]] for p in PERIODS
                                                          for s in SEGMENTS])

        def per_period_wrong():
            return any(abs(sum(parts[(p, s)]["value"] for s in SEGMENTS) - truth(rec, parts, [p], SEGMENTS))
                       > TOL * max(1.0, abs(truth(rec, parts, [p], SEGMENTS))) for p in PERIODS)
        tile_shown = sum(parts[(p, s)]["value"] for p in PERIODS for s in SEGMENTS)
        tile_true = truth(rec, parts, PERIODS, SEGMENTS)
        shapes = [
            ("line", {"type": "line", "data": os.path.basename(total), "x": "period", "y": "value"}, [], False),
            ("split", {"type": "column", "data": os.path.basename(split), "x": "period", "y": "value"},
             [{"column": "segment"}], per_period_wrong()),
            ("tile", {"type": "counter", "data": os.path.basename(split), "value": "value"},
             [{"column": "period", "type": "date"}], abs(tile_shown - tile_true) > TOL * max(1.0, abs(tile_true))),
            # a stack's top reads as the total of its segments
            ("stacked", {"type": "stacked_column", "data": os.path.basename(split), "x": "period", "y": "value",
                         "series": "segment"}, [], per_period_wrong()),
        ]
        for shape, w, filters, wrong in shapes:
            w = dict(w, id="w-" + shape, title="A finding, 1", format=fmt_, metric=slug)
            cases.append({"id": f"{slug}/{shape}", "slug": slug, "additivity": rec["additivity"], "shape": shape,
                          "wrong": wrong,
                          "spec": {"title": "T", "as_of": "2026-07-01", "source": "simulated", "filters": filters,
                                   "widgets": [w]}})
    return cases


# ---------------------------------------------------------------- running a skills root

VALIDATE = r"""
import json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import build_dashboard as bd
cases = json.load(open(sys.argv[2]))
out = {}
for c in cases:
    try:
        errs = bd.validate_spec(c["spec"], sys.argv[3])
    except Exception as e:
        errs = ["crash: %s" % e]
    out[c["id"]] = errs
json.dump(out, open(sys.argv[4], "w"))
"""


def validate(skills_root, cases, data_dir, tmp, strip_metric):
    use = []
    for c in cases:
        spec = json.loads(json.dumps(c["spec"]))
        if strip_metric:
            for w in spec["widgets"]:
                w.pop("metric", None)
        use.append({"id": c["id"], "spec": spec})
    cpath, opath = os.path.join(tmp, "cases.json"), os.path.join(tmp, "verdicts.json")
    with open(cpath, "w", encoding="utf-8") as fh:
        json.dump(use, fh)
    script = os.path.join(tmp, "validate.py")
    with open(script, "w", encoding="utf-8") as fh:
        fh.write(VALIDATE)
    p = subprocess.run([sys.executable, script, os.path.join(skills_root, "skills", "revops-dashboards", "scripts"),
                        cpath, data_dir, opath], capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(p.stderr)
    with open(opath, encoding="utf-8") as fh:
        return json.load(fh)


def score(cases, accepted):
    """accepted: id -> bool. A verdict is right when it refuses exactly the specs that show a wrong number."""
    shown_wrong = [c for c in cases if c["wrong"] and accepted[c["id"]]]
    refused_right = [c for c in cases if not c["wrong"] and not accepted[c["id"]]]
    n_wrong = sum(1 for c in cases if c["wrong"])
    n_right = len(cases) - n_wrong
    return {"cases": len(cases), "wrong_number_specs": n_wrong, "correct_specs": n_right,
            "caught": n_wrong - len(shown_wrong), "wrong_numbers_shown": len(shown_wrong),
            "correct_refused": len(refused_right),
            "right_verdicts": len(cases) - len(shown_wrong) - len(refused_right),
            "examples_shown_wrong": [c["id"] for c in shown_wrong[:5]],
            "examples_refused_right": [c["id"] for c in refused_right[:5]]}


def with_stats(s, cases, accepted, cal):
    lo, hi = cal.wilson_interval(s["caught"], s["wrong_number_specs"])
    flo, fhi = cal.wilson_interval(s["correct_refused"], s["correct_specs"])
    truth_lab = [0 if c["wrong"] else 1 for c in cases]
    arm_lab = [1 if accepted[c["id"]] else 0 for c in cases]
    s.update({"catch_rate": round(s["caught"] / max(1, s["wrong_number_specs"]), 4),
              "catch_rate_95": [round(lo, 4), round(hi, 4)],
              "false_refusal_rate": round(s["correct_refused"] / max(1, s["correct_specs"]), 4),
              "false_refusal_95": [round(flo, 4), round(fhi, 4)],
              "kappa_vs_truth": round(cal.cohens_kappa(truth_lab, arm_lab), 4)})
    return s


# ---------------------------------------------------------------- no harm on existing dashboards

def build_examples(skills_root, repo, out):
    """Build every example dashboard with this root's code. Returns name -> (html, stdout json)."""
    build = os.path.join(skills_root, "skills", "revops-dashboards", "scripts", "build_dashboard.py")
    jobs = []
    ex = os.path.join(repo, "examples")
    for name in sorted(os.listdir(ex)):
        d = os.path.join(ex, name)
        if os.path.isdir(d) and name != "dashboards" and not name.startswith("."):
            jobs.append((name, ["--from-skill", d]
                         + (["--source-data", os.path.join(repo, "sample-data")] if name == "pipeline-forecast" else [])))
    tpl = os.path.join(repo, "skills", "revops-dashboards", "templates")
    for t in ("dashboard.json", "revenue_overview.json"):
        jobs.append(("template:" + t, ["--spec", os.path.join(tpl, t)]))
    res = {}
    for name, args in jobs:
        o = os.path.join(out, name.replace(":", "_"))
        p = subprocess.run([sys.executable, build, *args, "--out", o], capture_output=True, text=True)
        html = ""
        if p.returncode == 0 and os.path.exists(os.path.join(o, "dashboard.html")):
            with open(os.path.join(o, "dashboard.html"), encoding="utf-8") as fh:
                html = fh.read()
        try:
            info = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
        except ValueError:
            info = {"raw": p.stdout[-300:]}
        res[name] = {"code": p.returncode, "html": html, "info": info}
    return res


def strip_notes(html):
    """The page without its widget notes: the note paragraphs and the notes lists in the embedded data."""
    import re
    html = re.sub(r'<p class="note">.*?</p>', "", html, flags=re.S)
    return re.sub(r'"notes": ?\[(?:[^\[\]"]|"(?:[^"\\]|\\.)*")*\]', '"notes": []', html)


# ---------------------------------------------------------------- data audit

def plant_dates(src, dst, rng):
    with open(src, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    header = list(rows[0])
    cols = [c for c in ("close_date", "created_date", "last_activity_date") if c in header]
    planted = []
    for r in rows:
        if rng.random() < 0.10:
            col = rng.choice(cols)
            r[col] = rng.choice(["1900-01-01", "9999-12-31", "1970-01-01", "2099-12-31"])
            planted.append(r.get("opportunity_id") or r.get("id"))
    with open(dst, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerows(rows)
    return planted


def run_audit(skills_root, opps, out):
    script = os.path.join(skills_root, "skills", "revops-crm-data-audit", "scripts", "data_audit.py")
    p = subprocess.run([sys.executable, script, "--opportunities", opps, "--as-of", "2026-11-30", "--out", out],
                       capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(p.stdout + p.stderr)
    with open(os.path.join(out, "issues.csv"), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def audit_part(before, after, repo, tmp):
    rng = random.Random(SEED)
    src = os.path.join(repo, "sample-data", "crm_opportunities.csv")
    planted_csv = os.path.join(tmp, "planted_opps.csv")
    planted = set(plant_dates(src, planted_csv, rng))
    res = {"planted_deals": len(planted)}
    for arm, root in (("before", before), ("after", after)):
        clean = run_audit(root, src, os.path.join(tmp, f"audit_{arm}_clean"))
        dirty = run_audit(root, planted_csv, os.path.join(tmp, f"audit_{arm}_planted"))
        clean_ids = {(i["record_id"], i["check"]) for i in clean}
        # a planted deal is caught when some finding on it exists that the clean run doesn't have
        new = {i["record_id"] for i in dirty if (i["record_id"], i["check"]) not in clean_ids}
        res[arm] = {"clean_findings": len(clean), "clean_placeholder_findings":
                    sum(1 for i in clean if i["check"] == "placeholder_date"),
                    "planted_caught": len(planted & new), "planted_missed": len(planted - new),
                    "new_findings_on_unplanted_deals": len(new - planted)}
    return res


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--gradia", default=DEFAULT_GRADIA)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    before, after = os.path.abspath(a.before), os.path.abspath(a.after)
    if a.gradia not in sys.path:
        sys.path.insert(0, a.gradia)
    from gradia.judges import calibration as cal

    with open(os.path.join(after, "skills", "revops-dashboards", "references", "metric_specs.json"),
              encoding="utf-8") as fh:
        recs = json.load(fh)["metrics"]
    tmp = tempfile.mkdtemp(prefix="guard-ab-")
    try:
        data = os.path.join(tmp, "data")
        os.makedirs(data)
        cases = make_cases(recs, data)
        ok = lambda v: {k: not e for k, e in v.items()}  # noqa: E731
        arms = {
            "before (main, no metric key)": ok(validate(before, cases, data, tmp, strip_metric=True)),
            "after, metric named": ok(validate(after, cases, data, tmp, strip_metric=False)),
            "after, no metric key": ok(validate(after, cases, data, tmp, strip_metric=True)),
            "control: accept everything": {c["id"]: True for c in cases},
            "control: refuse everything": {c["id"]: False for c in cases},
            "control: oracle": {c["id"]: not c["wrong"] for c in cases},
        }
        part1 = {name: with_stats(score(cases, acc), cases, acc, cal) for name, acc in arms.items()}
        by_shape = {}
        for shape in ("line", "split", "tile", "stacked"):
            sub = [c for c in cases if c["shape"] == shape]
            by_shape[shape] = {name: score(sub, arms[name]) for name in
                               ("before (main, no metric key)", "after, metric named")}
        same = sum(1 for c in cases if arms["before (main, no metric key)"][c["id"]] ==
                   arms["after, no metric key"][c["id"]])

        eb = build_examples(before, after, os.path.join(tmp, "ex_before"))
        ea = build_examples(after, after, os.path.join(tmp, "ex_after"))
        examples = {}
        for name in eb:
            b, f = eb[name], ea.get(name, {})
            examples[name] = {"built_before": b["code"] == 0, "built_after": f.get("code") == 0,
                              "identical": b["html"] == f.get("html"),
                              "identical_apart_from_notes": strip_notes(b["html"]) == strip_notes(f.get("html", "")),
                              "notes_added": sorted({n for t, ns in (f.get("info", {}).get("notes") or {}).items()
                                                     for n in ns} - {n for t, ns in (b["info"].get("notes") or {})
                                                                     .items() for n in ns})}
        part3 = audit_part(before, after, after, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    aft, bef = part1["after, metric named"], part1["before (main, no metric key)"]
    gate = {
        "beats accept-everything": aft["right_verdicts"] > part1["control: accept everything"]["right_verdicts"],
        "beats refuse-everything": aft["right_verdicts"] > part1["control: refuse everything"]["right_verdicts"],
        "beats before": aft["right_verdicts"] > bef["right_verdicts"],
        "no correct spec refused": aft["correct_refused"] == 0,
        "no-metric specs decided as before": same == len(cases),
        "every example still builds": all(e["built_after"] for e in examples.values() if e["built_before"]),
        "examples unchanged apart from notes": all(e["identical_apart_from_notes"] for e in examples.values()),
        "audit: no new findings on unplanted deals": part3["after"]["new_findings_on_unplanted_deals"]
        <= part3["before"]["new_findings_on_unplanted_deals"],
        "audit: no placeholder findings on clean sample data": part3["after"]["clean_placeholder_findings"] == 0,
        "audit: catches more planted dates": part3["after"]["planted_caught"] > part3["before"]["planted_caught"],
    }
    report = {"seed": SEED, "metrics": len(recs), "cases": len(cases),
              "wiki_x_simulated": part1, "by_shape": by_shape,
              "no_metric_same_verdict": f"{same}/{len(cases)}", "examples": examples, "data_audit": part3,
              "gate": gate, "passed": all(gate.values())}
    text = json.dumps(report, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
