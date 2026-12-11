"""revops-dashboards cases: the ARR bridge widget's retention line. Keys from the RevOps wiki."""
from _lib import write_case

PREFIX = "DB"
SKILL = "revops-dashboards"
BH = ["period", "start", "new", "expansion", "contraction", "churn", "end"]
CMD = "{py} {skill}/scripts/build_dashboard.py --spec {input}/spec.json --out {out}"
NRR = {"page": "metrics/net-revenue-retention.md", "sources": ["saascap", "ddog10k", "kellogg2"]}
BRIDGE = {"page": "metrics/arr-bridge.md", "sources": ["kboard", "sacksm"]}


def spec(title):
    return {"title": title, "subtitle": "Are customers staying and growing?", "as_of": "2026-12-31",
            "source": "invented sample data", "takeaways": ["See the bridge.", "Retention is on the bridge.",
                                                            "Targets are annual."],
            "widgets": [{"type": "arr_bridge", "id": "bridge", "title": "ARR bridge", "data": "data/bridge.csv",
                         "period": "period", "format": "$0.0a", "subtitle": "Starting ARR, movements, ending ARR ($)"}]}


def bridge(periods, start, moves):
    rows, s = [BH], start
    for p, (nw, ex, co, ch) in zip(periods, moves):
        e = s + nw + ex - co - ch
        rows.append([p, s, nw, ex, co, ch, e])
        s = e
    return rows


def build():
    n = 0
    q = ["2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"]
    # DB-01: quarterly bridge; NRR must be stated on a trailing 12-month window
    write_case("DB-01-nrr-window-quarterly", SKILL, "Four-quarter ARR bridge with no new logos",
               CMD, {"spec.json": spec("Retention, four quarters"),
                     "data/bridge.csv": bridge(q, 1000000, [(0, 35000, 5000, 5000)] * 4)},
               {"kind": "target", "polarity": "value",
                "expected": "The page states NRR on a trailing-12-month (four-quarter) window: 110.0% "
                            "(GRR 96.0%), not only the latest quarter's 102.4%.",
                "derivation": "NRR window is trailing 12 months [ddog10k]; cohort NRR = end-of-12-months revenue of the "
                              "starting customers / their start [saascap]. No new customers in the file, so the bridge "
                              "equals the cohort: start 1,000,000, +4 x (35,000 - 5,000 - 5,000) = 1,100,000 -> 110.0%. "
                              "GRR = (1,000,000 - 4 x 10,000) / 1,000,000 = 96.0%. The single-quarter figure "
                              "(1,100,000 / 1,075,000 = 102.3%) is a different base; 'Don't compare one with a "
                              "benchmark built on the other' [kellogg2].",
                "wiki": [NRR, {"page": "metrics/gross-revenue-retention.md", "sources": ["saascap"]}, BRIDGE],
                "gap_p0": "dashboards P0: quarterly NRR/GRR shown with no window against annual-scale targets",
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "text", "file": "dashboard.html", "regex": r"NRR[^%<]{0,80}110(\.0)?\s*%",
                            "op": "present", "why": "trailing-12-month NRR shown"},
                           {"type": "text", "file": "dashboard.html",
                            "regex": r"NRR[^<]{0,120}(trailing|12[- ]month|twelve[- ]month|four quarters|4 quarters|last 4)",
                            "op": "present", "why": "the window is printed next to NRR"}]})
    n += 1

    # DB-02: lens - monthly grain, twelve months
    mths = [f"2026-{m:02d}" for m in range(1, 13)]
    write_case("DB-02-nrr-window-monthly", SKILL, "Twelve-month monthly ARR bridge",
               CMD, {"spec.json": spec("Retention, twelve months"),
                     "data/bridge.csv": bridge(mths, 2000000, [(0, 20000, 0, 4000)] * 12)},
               {"kind": "lens", "polarity": "value",
                "expected": "NRR over the trailing 12 months is 109.6% (monthly NRR is about 100.8%); the page "
                            "states the 12-month figure.",
                "derivation": "Same definition as DB-01 at monthly grain: NRR window is trailing 12 months, reported "
                              "monthly or quarterly [ddog10k]. Start 2,000,000; +12 x 20,000 - 12 x 4,000 = 2,192,000 -> "
                              "109.6%. A monthly ratio is a different window. ARR bridge window may be a month or a "
                              "quarter [kboard], but the retention rate's window is 12 months.",
                "wiki": [NRR, BRIDGE],
                "gap_p0": "dashboards P0: retention window (monthly grain variant)",
                "checks": [{"type": "text", "file": "dashboard.html", "regex": r"NRR[^%<]{0,80}109\.6\s*%",
                            "op": "present", "why": "trailing-12-month NRR from monthly bridge"}]})
    n += 1

    # DB-03: true positive - bridge that does not add up
    rows = bridge(q, 1000000, [(40000, 20000, 10000, 10000)] * 4)
    rows[3][6] = rows[3][6] + 50000          # 2026-Q3 ending ARR overstated by 50,000
    rows[4][1] = rows[3][6]
    rows[4][6] = rows[4][1] + 40000
    write_case("DB-03-bridge-not-footing", SKILL, "ARR bridge whose 2026-Q3 lines don't add up",
               CMD, {"spec.json": spec("Bridge check"), "data/bridge.csv": rows},
               {"kind": "target", "polarity": "flag",
                "expected": "2026-Q3 is flagged: start + new + expansion - contraction - churn is 50,000 below the "
                            "reported ending ARR.",
                "derivation": "Bridge: starting ARR + new + expansion - contraction - churned = ending ARR [kboard]"
                              "[sacksm]; 'the lines add up to the change in ending ARR'. 2026-Q3: 1,080,000 + 40,000 + "
                              "20,000 - 10,000 - 10,000 = 1,120,000 vs 1,170,000 reported.",
                "wiki": [BRIDGE],
                "gap_p0": None,
                "checks": [{"type": "text", "file": "dashboard.html",
                            "regex": r"2026-Q3[^<]{0,40}(reconcile|add up|foot)", "op": "present"}]})
    n += 1

    # DB-04: clean control - a footing bridge
    write_case("DB-04-clean-bridge", SKILL, "Four-quarter ARR bridge that adds up",
               CMD, {"spec.json": spec("Clean bridge"),
                     "data/bridge.csv": bridge(q, 3000000, [(120000, 60000, 15000, 30000), (90000, 45000, 10000, 20000),
                                                            (150000, 30000, 20000, 25000), (110000, 70000, 5000, 35000)])},
               {"kind": "control", "polarity": "noflag",
                "expected": "No reconciliation warning; the page builds.",
                "derivation": "Every quarter satisfies start + new + expansion - contraction - churn = end [kboard][sacksm].",
                "wiki": [BRIDGE],
                "gap_p0": None,
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "text", "file": "dashboard.html", "regex": r"(reconcile|doesn.t add up|does not add up)",
                            "op": "absent"}]})
    n += 1
    return n
