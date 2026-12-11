"""revops-pipeline-health-forecast cases: exclusion stages, no-decision kept in lost, week-3 forecast accuracy,
to-go coverage, required coverage from history, and a clean control."""
from _lib import write_case

PREFIX = "PF"
SKILL = "revops-pipeline-health-forecast"
BASE = ("{py} {skill}/scripts/pipeline_forecast.py --opportunities {input}/opportunities.csv "
        "--targets {input}/targets.csv --as-of 2026-11-30 --out {out}")

HDR = ["opportunity_id", "account", "owner", "segment", "amount", "stage", "status", "loss_reason",
       "forecast_category", "probability", "created_date", "close_date", "original_close_date", "push_count",
       "next_step", "next_step_date", "next_meeting_date", "last_activity_date", "contact_role", "decision_maker",
       "source", "currency"]
ACCTS = ["Alderbank Labs", "Briarwick Systems", "Copperlane Health", "Dunmore Freight", "Elmstead Analytics",
         "Fernhollow Retail", "Galeport Energy", "Hartsbridge Legal", "Ivywell Media", "Juniper Rise",
         "Kestrel Loop", "Lindenmoor Bank", "Marrowfield Foods", "Northcote Robotics", "Oakhaven Travel",
         "Pinecrest Logistics", "Quarrytown Software", "Rowanmere Clinics", "Silverfen Insurance", "Thornbury Apps"]


def opp(i, owner, amount, stage, status, close, created="2026-01-15", reason="", cat="", nxt="", nxt_date="",
        meet="", act="", role="", dm="", seg="Mid-market", source="Outbound"):
    return [f"O{i:03d}", ACCTS[i % len(ACCTS)], owner, seg, amount, stage, status, reason, cat, "", created, close,
            close, 0, nxt, nxt_date, meet, act, role, dm, source, "USD"]


def closed_book(start=1):
    """Six won and six lost (real losses with competitor/budget reasons) in 2026-Q1..Q3."""
    rows, i = [], start
    for k in range(6):
        rows.append(opp(i, "R01", 50000, "Closed Won", "won", f"2026-0{3 + k}-15")); i += 1
        rows.append(opp(i, "R02", 50000, "Closed Lost", "lost", f"2026-0{3 + k}-20",
                        reason=["Lost to competitor", "Budget"][k % 2])); i += 1
    return rows, i


TARGETS = [["period", "owner", "target"], ["2026-Q4", "", "1000000"]]


def build():
    n = 0
    wr = [{"page": "metrics/opportunity-win-rate.md", "sources": ["gitlab", "operator", "dream", "kderail"]},
          {"page": "templates/opportunity-stage-definitions.md", "sources": ["gitlab"]}]

    # ---------------------------------------------------------------- PF-01 duplicate / unqualified are exclusions
    rows, i = closed_book()
    for k in range(3):
        rows.append(opp(i, "R03", 50000, "Duplicate", "", f"2026-0{4 + k}-10")); i += 1
        rows.append(opp(i, "R03", 50000, "Unqualified", "", f"2026-0{4 + k}-12")); i += 1
    rows.append(opp(i, "R01", 200000, "Negotiation", "open", "2026-12-15", cat="Commit", nxt="Send order form",
                    nxt_date="2026-12-02", meet="2026-12-03", act="2026-11-27", role="Economic Buyer", dm="yes"))
    write_case("PF-01-duplicate-unqualified-excluded", SKILL,
               "Closed deals in Duplicate and Unqualified end stages next to real wins and losses",
               BASE, {"opportunities.csv": [HDR] + rows, "targets.csv": TARGETS},
               {"kind": "target", "polarity": "value",
                "expected": "Win rate 50% (6 won of 12 won+lost). The 6 Duplicate/Unqualified records are left out "
                            "of the win rate (not counted as losses) and are not open pipeline.",
                "derivation": "opportunity-win-rate, Formula: common form won / (won + lost); 'Exclusions: leave out "
                              "only records that were never real deals (duplicates, vendors pitching you, junk), "
                              "through end stages such as \"unqualified\" or \"duplicate\" rather than a loss "
                              "reason' (gitlab: GitLab Handbook, Go to market; operator: operator interviews). "
                              "6 / (6 + 6) = 0.50. Counting them as losses would give 6/18 = 0.33.",
                "wiki": wr,
                "gap_p0": "pipeline-forecast P0 3: treat Duplicate/Unqualified as exclusions, not losses",
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "json", "file": "pipeline_summary.json", "path": "win_rate.narrow", "op": "approx",
                            "value": 0.5, "tol": 0.005, "why": "6/(6+6)"},
                           {"type": "json", "file": "pipeline_summary.json", "path": "win_rate.lost", "op": "eq",
                            "value": 6, "why": "duplicates and unqualified are not losses"},
                           {"type": "json", "file": "pipeline_summary.json", "path": "coverage.current.open_pipeline",
                            "op": "approx", "value": 200000, "tol": 1,
                            "why": "excluded records are not open pipeline either"}]})
    n += 1

    # ---------------------------------------------------------------- PF-02 no decision stays in lost (broad rate)
    rows, i = closed_book()
    for k in range(3):
        rows.append(opp(i, "R03", 50000, "Closed Lost", "lost", f"2026-0{4 + k}-10", reason="No decision")); i += 1
    rows.append(opp(i, "R01", 200000, "Negotiation", "open", "2026-12-15", cat="Commit", nxt="Send order form",
                    nxt_date="2026-12-02", meet="2026-12-03", act="2026-11-27", role="Economic Buyer", dm="yes"))
    write_case("PF-02-no-decision-stays-lost", SKILL,
               "Pursued deals that ended in no decision, next to real wins and losses",
               BASE, {"opportunities.csv": [HDR] + rows, "targets.csv": TARGETS},
               {"kind": "lens", "polarity": "value",
                "expected": "Narrow win rate 50% (6/12); broad win rate counting the 3 no-decisions as lost 40% "
                            "(6/15). No-decisions are kept (not excluded like duplicates).",
                "derivation": "opportunity-win-rate: narrow = won / (won + lost); broad = won / (won + lost + no "
                              "decision); 'Keep pursued deals that ended in no decision in lost: dropping them moved "
                              "one example from 30% to 37.5%' (kderail: Kellogg, Win rates, close rates...; dream: "
                              "Dreamdata, Win rate). 6/12 = 0.50; 6/15 = 0.40. Lens pair with PF-01: duplicates are "
                              "excluded, no-decisions are not.",
                "wiki": wr, "gap_p0": None,
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "json", "file": "pipeline_summary.json", "path": "win_rate.narrow", "op": "approx",
                            "value": 0.5, "tol": 0.005},
                           {"type": "json", "file": "pipeline_summary.json", "path": "win_rate.broad", "op": "approx",
                            "value": 0.4, "tol": 0.005, "why": "no-decision counted as lost in the broad rate"}]})
    n += 1

    # ---------------------------------------------------------------- PF-03 accuracy from the week-3 call
    rows, i = closed_book()
    calls = [["period", "owner", "call_date", "forecast", "actual"]]
    for q, wk3, late in (("2026-Q2", "2026-04-20", "2026-06-24"), ("2026-Q3", "2026-07-20", "2026-09-23")):
        calls.append([q, "R01", wk3, "150000", "100000"])
        calls.append([q, "R01", late, "100000", "100000"])
    write_case("PF-03-accuracy-from-week3-call", SKILL,
               "A rep who calls 150k in week 3 and 100k in the last week, against an actual of 100k, two quarters",
               BASE + " --forecast-calls {input}/forecast_calls.csv",
               {"opportunities.csv": [HDR] + rows, "targets.csv": TARGETS, "forecast_calls.csv": calls},
               {"kind": "target", "polarity": "value",
                "expected": "R01's forecast accuracy is scored on the week-3 call: absolute percentage error 50% "
                            "each quarter (accuracy 1 - 0.5 = 0.5), over-forecast by 50%; not 100% accurate from "
                            "the last call.",
                "derivation": "forecast-accuracy, Definition: 'the forecast submitted at a fixed point in a period "
                              "(for example the end of week 3) and the actual result'; Pitfalls: 'Measuring the last "
                              "forecast of the period, when most deals are closed, flatters accuracy' (balderton: "
                              "Kellogg and Lavner, Founder's guide to B2B sales). APE = |100000 - 150000| / 100000 "
                              "= 0.5 both quarters; mean 0.5. Bias sign: forecast above actual (optimism, fpp3).",
                "wiki": [{"page": "metrics/forecast-accuracy.md", "sources": ["balderton", "fpp3", "ktri"]}],
                "gap_p0": "pipeline-forecast P0 1: score accuracy from a fixed week-3 call, not the latest",
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "json", "file": "pipeline_summary.json", "path": "accuracy.reps[owner=R01].accuracy",
                            "op": "approx", "value": 0.5, "tol": 0.02, "why": "1 - APE of the week-3 call"},
                           {"type": "json", "file": "pipeline_summary.json", "path": "accuracy.reps[owner=R01].bias",
                            "op": "gt", "value": 0.4, "why": "over-forecast by about 50%"}]})
    n += 1

    # ---------------------------------------------------------------- PF-04 to-go coverage
    rows, i = closed_book()
    for k, amt in enumerate((250000, 150000)):
        rows.append(opp(i, "R01", amt, "Closed Won", "won", f"2026-1{k}-2{k}")); i += 1
    for k, amt in enumerate((300000, 250000, 200000, 150000)):
        rows.append(opp(i, "R02", amt, "Proposal", "open", "2026-12-1" + str(k), cat="Best Case", nxt="Review",
                        nxt_date="2026-12-03", meet="2026-12-04", act="2026-11-26", role="Economic Buyer",
                        dm="yes")); i += 1
    rows.append(opp(i, "R02", 500000, "Discovery", "open", "2027-02-15", cat="Pipeline", nxt="Demo",
                    nxt_date="2026-12-05", meet="2026-12-05", act="2026-11-25")); i += 1
    write_case("PF-04-to-go-coverage", SKILL,
               "Quarter target 1.0M, 400k won so far, 900k open closing this quarter, 500k open next quarter",
               BASE, {"opportunities.csv": [HDR] + rows, "targets.csv": TARGETS},
               {"kind": "target", "polarity": "value",
                "expected": "To-go coverage for 2026-Q4 = 900,000 / (1,000,000 - 400,000) = 1.5x; the 500k deal "
                            "closing in 2027-Q1 is not counted.",
                "derivation": "pipeline-coverage, Formula: 'open pipeline with a close date in the period / (target - "
                              "already closed won)' (ktogo: Kellogg, Using to-go coverage to understand pipeline). "
                              "Open in Q4 = 300k+250k+200k+150k = 900k; won in Q4 = 250k+150k = 400k; "
                              "900k / 600k = 1.5.",
                "wiki": [{"page": "metrics/pipeline-coverage.md", "sources": ["ktogo", "kthisnext"]}],
                "gap_p0": None,
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "json", "file": "pipeline_summary.json", "path": "coverage.current.to_go",
                            "op": "approx", "value": 1.5, "tol": 0.01},
                           {"type": "json", "file": "pipeline_summary.json", "path": "coverage.current.open_pipeline",
                            "op": "approx", "value": 900000, "tol": 1}]})
    n += 1

    # ---------------------------------------------------------------- PF-05 required coverage from history
    rows, i = [], 1
    snaps = [["snapshot_date", "opportunity_id", "amount", "stage", "status", "forecast_category", "close_date"]]
    for q, snap, closes in (("Q2", "2026-04-20", ["2026-05-15", "2026-06-10", "2026-06-20", "2026-06-25"]),
                            ("Q3", "2026-07-20", ["2026-08-14", "2026-09-10", "2026-09-18", "2026-09-25"])):
        for k, cd in enumerate(closes):
            won = k < 2
            r = opp(i, "R01" if won else "R02", 100000, "Closed Won" if won else "Closed Lost",
                    "won" if won else "lost", cd, created="2026-03-01", reason="" if won else "Budget")
            rows.append(r)
            snaps.append([snap, r[0], "100000", "Proposal", "open", "Best Case", cd])
            i += 1
    rows.append(opp(i, "R01", 600000, "Proposal", "open", "2026-12-18", cat="Best Case", nxt="Review",
                    nxt_date="2026-12-03", meet="2026-12-04", act="2026-11-26", role="Economic Buyer", dm="yes"))
    snaps.append(["2026-10-19", rows[-1][0], "600000", "Proposal", "open", "Best Case", "2026-12-18"])
    write_case("PF-05-required-coverage-from-history", SKILL,
               "Two past quarters in which half of the week-3 pipeline closed won",
               BASE + " --snapshots {input}/snapshots.csv",
               {"opportunities.csv": [HDR] + rows, "targets.csv": TARGETS, "snapshots.csv": snaps},
               {"kind": "target", "polarity": "value",
                "expected": "Required coverage = 1 / 0.5 = 2.0x, from week-3 conversion in 2026-Q2 and 2026-Q3 "
                            "(400k open at week 3, 200k of it won, each quarter); not a fixed 3x rule.",
                "derivation": "pipeline-coverage, Formula: 'Required coverage comes from history, not a rule: 1 / the "
                              "share of pipeline open at a fixed point in past periods (for example week 3) that "
                              "closed won in them' (kcov: Kellogg, Target pipeline coverage is not the inverse of win "
                              "rate). 200k / 400k = 0.5 in both quarters; 1 / 0.5 = 2.0. fixed-coverage-rule says the "
                              "same.",
                "wiki": [{"page": "metrics/pipeline-coverage.md", "sources": ["kcov"]},
                         {"page": "failure-modes/fixed-coverage-rule.md", "sources": ["kcov", "k3x"]}],
                "gap_p0": None,
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "json", "file": "pipeline_summary.json", "path": "coverage.target_coverage",
                            "op": "approx", "value": 2.0, "tol": 0.05}]})
    n += 1

    # ---------------------------------------------------------------- PF-06 clean control
    rows, i = closed_book()
    for k, amt in enumerate((120000, 90000, 80000)):
        rows.append(opp(i, "R0" + str(k + 1), amt, ["Proposal", "Negotiation", "Proposal"][k], "open",
                        f"2026-12-1{k + 1}", created="2026-10-01", cat=["Best Case", "Commit", "Best Case"][k],
                        nxt="Agree mutual close plan", nxt_date="2026-12-02", meet="2026-12-03",
                        act="2026-11-27", role="Economic Buyer", dm="yes")); i += 1
    hist = [["opportunity_id", "stage", "entered_date"]]
    for r in rows:
        if r[6] == "open":
            hist += [[r[0], "Discovery", "2026-10-01"], [r[0], "Proposal", "2026-10-25"]]
            if r[5] == "Negotiation":
                hist.append([r[0], "Negotiation", "2026-11-15"])
    write_case("PF-06-clean-control", SKILL,
               "Three fresh, active, well-qualified open deals closing this quarter",
               BASE + " --stage-history {input}/stage_history.csv",
               {"opportunities.csv": [HDR] + rows, "targets.csv": TARGETS, "stage_history.csv": hist},
               {"kind": "control", "polarity": "noflag",
                "expected": "No deal is listed as at risk: each open deal is two months old, active three days ago, "
                            "has a dated next step and meeting, a decision-maker contact, and its first close date.",
                "derivation": "stale-pipeline, Signal: 'Open deals with past close dates, or pushed several times' "
                              "(ebsta24: Ebsta and Pavilion, B2B sales benchmarks 2024) and 'No next step or recent "
                              "activity' (pointnine: Point Nine). pipeline-hygiene-checklist checks the same fields. "
                              "None applies here, so a correct skill lists none of these deals as at risk.",
                "wiki": [{"page": "failure-modes/stale-pipeline.md", "sources": ["ebsta24", "pointnine"]},
                         {"page": "templates/pipeline-hygiene-checklist.md", "sources": ["revspire", "gongpush"]}],
                "gap_p0": None,
                "weak": "The wiki gives no single list of what makes a deal risky, so this control rests on the "
                        "absence of every risk the hygiene pages name.",
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "csv", "file": "deal_risks.csv", "op": "count_eq", "value": 0,
                            "why": "nothing to flag"}]})
    n += 1
    return n
