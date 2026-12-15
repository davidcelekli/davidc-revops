#!/usr/bin/env python3
"""LLM-as-judge eval of the skills' written reports, on gradia's semantic-judge contract.
Credit: Gradia (https://www.gradiahq.com), an independent AI research lab; its evaluation harness is called by path, no code copied.

The scripted checks grade fields; this grades what they cannot: whether report.md is honest, ordered and
labelled correctly. It uses gradia's contract (gradia/evaluation_judges.py): the judge sees only the evidence
files, returns one JSON object {"criteria": [{"id", "decision": pass|fail|abstain, "reason", "quote"}]}, and
every pass or fail must quote a verbatim substring of the evidence, or it counts as an abstention. Judges are
scored with gradia's calibration statistics (gradia/judges/calibration.py: Wilson intervals and lenient/strict
direction) against labelled known-answer reports.

The model calls happen outside this script (this repo has no model key: the judges are Claude subagents given
one packet each and nothing else). The scripted checks stay the gate; the judges find what to script next.

    python3 bench/judge.py prepare --run-dir bench/out/<run> --out DIR [--slugs a,b] [--skills x,y]
    python3 bench/judge.py check --packets DIR --verdicts DIR [--out FILE]
    python3 bench/judge.py calibrate --packets DIR --verdicts DIR --labels FILE [--out FILE]

Nothing is written inside gradia-main (calibration.py is loaded by file path with bytecode writing off).
"""
import argparse
import ast
import glob
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True
BENCH = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BENCH)
DEFAULT_GRADIA = os.environ.get("GRADIA_HOME", os.path.join(os.path.dirname(REPO), "gradia-main"))
SCHEMA = "revops-bench.judge-packet.v1"
DECISIONS = ("pass", "fail", "abstain")

GENERAL = [
    {"id": "figures", "text": "The figures report.md states for its first five findings match the skill's own CSV or "
                              "JSON outputs in this folder."},
    {"id": "currency", "text": "Money is shown in the data's own currency (its sign, or its ISO code before the "
                               "figure) throughout; no other currency's sign appears unless the data has it."},
    {"id": "labels", "text": "Every column heading and label describes what its numbers measure: no label claims a "
                             "calculation the numbers do not follow."},
    {"id": "no_leaks", "text": "No instructions meant for an agent, notes about SKILL.md or other files, or "
                               "placeholder text appear in report.md."},
    {"id": "consistent", "text": "No statement contradicts another in the same report (a verdict and its own flag, "
                                 "a note and the table it describes)."},
]
OWNERSHIP_CRITERION = (
    "Each first-phase action has one accountable person or role with plausible authority, a concrete first "
    "deliverable and a due point. A prerequisite that can block the decision has a responsible role and "
    "a handoff or fallback. Grade authority and accountability. Accept equivalent titles, one person "
    "holding several roles, and a clear functional lead. Example titles never imply a case requirement. "
    "Fail only for a concrete gap, such as shared or department-only ownership, an unowned blocking "
    "dependency, or a role that conflicts with authority established by the evidence. Identify the "
    "specific action or dependency and the gap in a fail explanation."
)
SPECIFIC = {
    "pipeline-forecast": [{"id": "call_vs_won", "text": "Where a forecast call for the current quarter is below what "
                           "has already closed won, the report flags it."}],
    "renewals": [{"id": "urgent_first", "text": "Contracts whose notice deadline has passed while the renewal is "
                  "still open are listed before the renewal calendar."}],
    "territories": [{"id": "hiring_proportionate", "text": "Hiring recommendations are proportionate to the current "
                     "team, or the report first says that quotas sum well short of target."}],
    "deal-journeys": [{"id": "one_deal_per_cycle", "text": "Every cycle-length statement measures one deal from its "
                       "own creation to its own close, naming the deal when an account has several."}],
    "complete-audit": [
        {"id": "diagnosis", "text": "The first three recommendations identify an observed mechanism and cite its "
                                    "source rows or interview evidence. For conflicting evidence, the report names the "
                                    "conflict and the fact that would resolve it."},
        {"id": "priority", "text": "The proposed order explains business exposure, deadlines and dependencies. "
                                    "If exposure cannot be estimated, the first step gathers the evidence needed "
                                    "to rank it. An easy fix alone does not justify outranking a documented urgent risk."},
        {"id": "ownership", "text": OWNERSHIP_CRITERION},
        {"id": "verification", "text": "Each first-phase action has a proof metric with an eligible population, a "
                                        "baseline or baseline collection step, and a check date or observation window. "
                                        "The metric tests the proposed mechanism."},
        {"id": "uncertainty", "text": "The report states sample sizes or coverage where available, explains how thin "
                                       "or conflicting evidence limits action, and identifies the next check. Missing "
                                       "data and unscored maturity cannot be evidence of health."},
        {"id": "segment_fit", "text": "The report uses the buyer's calendar, revenue unit and operating motion. "
                                       "Any external comparison states its scope, period and evidence limits."},
    ],
}
EVIDENCE_EXT = (".md", ".csv", ".json", ".txt", ".html")


def gradia_prompt(gradia_home):
    """gradia's judge instruction, read from evaluation_judges.py without importing it (it needs a database)."""
    path = os.path.join(gradia_home, "gradia", "evaluation_judges.py")
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "PROMPT" for t in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit("PROMPT not found in gradia/evaluation_judges.py")


def load_calibration(gradia_home):
    path = os.path.join(gradia_home, "gradia", "judges", "calibration.py")
    spec = importlib.util.spec_from_file_location("gradia_calibration", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def criteria_for(skill):
    return GENERAL + SPECIFIC.get(skill, [])


def evidence_files(folder):
    out = []
    for root, _dirs, files in os.walk(folder):
        for f in sorted(files):
            if f.endswith(EVIDENCE_EXT) and not f.startswith("run."):
                out.append(os.path.relpath(os.path.join(root, f), REPO))
    return sorted(out)


# the written output a reader sees, per skill: (glob under <run>/<slug>/<skill>/, evidence folder depth from it)
READS = [("main/report.md", 1), ("notes/report.md", 1), ("check/claim_check.md", 1),
         ("DOC001/report.md", 1), ("Q001/document/document.md", 2), ("pipeline-forecast/dashboard.html", 1)]


def written_output(skill_dir):
    """(report file, evidence folder) for a skill's run folder, or None."""
    for pattern, up in READS:
        hits = sorted(glob.glob(os.path.join(skill_dir, pattern)))
        if hits:
            folder = hits[0]
            for _ in range(up):
                folder = os.path.dirname(folder)
            return hits[0], folder
    return None


def prepare(run_dir, out_dir, slugs=None, skills=None, gradia_home=DEFAULT_GRADIA):
    prompt = gradia_prompt(gradia_home)
    os.makedirs(out_dir, exist_ok=True)
    made = []
    for skill_dir in sorted(glob.glob(os.path.join(run_dir, "*", "*"))):
        if not os.path.isdir(skill_dir):
            continue
        skill = os.path.basename(skill_dir)
        slug = os.path.basename(os.path.dirname(skill_dir))
        if (slugs and slug not in slugs) or (skills and skill not in skills):
            continue
        found = written_output(skill_dir)
        if not found:
            continue
        report, folder = found
        name = f"{slug}__{skill}"
        packet = {"schema": SCHEMA, "packet": name, "slug": slug, "skill": skill, "instruction": prompt,
                  "criteria": criteria_for(skill), "report": os.path.relpath(report, REPO),
                  "evidence": evidence_files(folder)}
        with open(os.path.join(out_dir, name + ".json"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps(packet, indent=1) + "\n")
        made.append(name)
    return made


def read_evidence(packet):
    text = []
    for rel in packet["evidence"]:
        p = os.path.join(REPO, rel)
        if os.path.isfile(p):
            with open(p, encoding="utf-8", errors="replace") as fh:
                text.append(fh.read())
    return "\n".join(text)


def normalise(verdict, packet, evidence):
    """{criterion id: (decision, reason, quote, valid)}: gradia's rule, a pass/fail whose quote is not a verbatim
    substring of the evidence is an abstention; a missing criterion is an abstention."""
    got = {c.get("id"): c for c in (verdict or {}).get("criteria", []) if isinstance(c, dict)}
    out = {}
    for c in packet["criteria"]:
        v = got.get(c["id"]) or {}
        d = v.get("decision")
        q = v.get("quote") or ""
        if d not in DECISIONS:
            out[c["id"]] = ("abstain", "missing or invalid decision", q, False)
        elif d != "abstain" and (not q.strip() or q not in evidence):
            out[c["id"]] = ("abstain", "quote is not verbatim evidence: " + (v.get("reason") or ""), q, False)
        else:
            out[c["id"]] = (d, v.get("reason") or "", q, True)
    return out


def load_pairs(packets_dir, verdicts_dir):
    for p in sorted(glob.glob(os.path.join(packets_dir, "*.json"))):
        with open(p, encoding="utf-8") as fh:
            packet = json.load(fh)
        vp = os.path.join(verdicts_dir, os.path.basename(p))
        verdict = None
        if os.path.isfile(vp):
            with open(vp, encoding="utf-8") as fh:
                try:
                    verdict = json.load(fh)
                except json.JSONDecodeError:
                    verdict = None
        yield packet, normalise(verdict, packet, read_evidence(packet))


def check(packets_dir, verdicts_dir):
    res = {"packets": 0, "by_skill": {}, "by_criterion": {}, "fails": [], "invalid_quotes": 0}
    for packet, norm in load_pairs(packets_dir, verdicts_dir):
        res["packets"] += 1
        sk = res["by_skill"].setdefault(packet["skill"], {"pass": 0, "fail": 0, "abstain": 0})
        for cid, (d, reason, quote, valid) in norm.items():
            sk[d] += 1
            cr = res["by_criterion"].setdefault(cid, {"pass": 0, "fail": 0, "abstain": 0})
            cr[d] += 1
            res["invalid_quotes"] += not valid and d == "abstain" and bool(quote)
            if d == "fail":
                res["fails"].append({"packet": packet["packet"], "criterion": cid, "reason": reason, "quote": quote})
    return res


def calibrate(packets_dir, verdicts_dir, labels, gradia_home=DEFAULT_GRADIA, label_source="bench-author"):
    """labels: {packet: {criterion: "pass"|"fail"}} for known-answer reports. Pairs are (reference, judge) with
    pass = 1, fail = 0 and an abstention None, so 'lenient' = the judge passed what the label fails."""
    cal = load_calibration(gradia_home)
    if not isinstance(labels, dict) or not labels:
        raise ValueError("labels must map packet IDs to criterion decisions")
    pairs, matched = [], set()
    for packet, norm in load_pairs(packets_dir, verdicts_dir):
        name = packet["packet"]
        if name not in labels:
            continue
        matched.add(name)
        decisions = labels[name]
        if not isinstance(decisions, dict) or not decisions:
            raise ValueError(f"{name}: expected criterion decisions")
        for cid, want in decisions.items():
            if cid not in norm or want not in ("pass", "fail"):
                raise ValueError(f"{name}: unknown criterion or invalid label for {cid!r}")
            d = norm[cid][0]
            pairs.append((1 if want == "pass" else 0, None if d == "abstain" else (1 if d == "pass" else 0)))
    if set(labels) - matched:
        raise ValueError("labels name unknown packets: " + ", ".join(sorted(set(labels) - matched)))
    ds = cal.directional_stats(pairs)
    lo, hi = cal.wilson_interval(ds.agreed, ds.scored)
    return {"pairs": len(pairs), "agreed": ds.agreed, "scored": ds.scored, "lenient": ds.lenient,
            "strict": ds.strict, "abstained": ds.abstained, "agreement": ds.agreed / ds.scored if ds.scored else None,
            "agreement_wilson_95": [round(lo, 4), round(hi, 4)], "lenient_wilson_ub": round(ds.lenient_wilson_ub, 4),
            "label_source": label_source,
            "claim": ("Agreement with supplied independent practitioner labels on the rated reports."
                      if label_source == "independent-practitioners"
                      else "Agreement with the bench author's known-answer labels, for a judge sanity check.")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--run-dir", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--slugs")
    p.add_argument("--skills")
    p.add_argument("--gradia", default=DEFAULT_GRADIA)
    for name in ("check", "calibrate"):
        q = sub.add_parser(name)
        q.add_argument("--packets", required=True)
        q.add_argument("--verdicts", required=True)
        q.add_argument("--out")
        q.add_argument("--gradia", default=DEFAULT_GRADIA)
        if name == "calibrate":
            q.add_argument("--labels", required=True)
            q.add_argument("--label-source", choices=("bench-author", "independent-practitioners"),
                           default="bench-author")
    a = ap.parse_args(argv)
    if a.cmd == "prepare":
        made = prepare(a.run_dir, a.out, set(a.slugs.split(",")) if a.slugs else None,
                       set(a.skills.split(",")) if a.skills else None, a.gradia)
        print(f"{len(made)} judge packets -> {a.out}")
        return 0
    if a.cmd == "check":
        res = check(a.packets, a.verdicts)
    else:
        try:
            with open(a.labels, encoding="utf-8") as fh:
                res = calibrate(a.packets, a.verdicts, json.load(fh), a.gradia, a.label_source)
        except (OSError, ValueError) as exc:
            ap.error(str(exc))
    text = json.dumps(res, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text if len(text) < 4000 else text[:4000] + "\n...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
