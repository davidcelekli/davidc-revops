"""revops-territories cases, keyed to the RevOps wiki (attainment, capacity, coverage, balance)."""
from _lib import write_case

PREFIX = "TR"
SKILL = "revops-territories"
AS_OF = "2026-11-30"


def cmd(target=None, config=True):
    c = ("{py} {skill}/scripts/territories.py --accounts {input}/accounts.csv --reps {input}/reps.csv "
         "--history {input}/history.csv")
    if config:
        c += " --config {input}/config.json"
    if target:
        c += f" --target {target}"
    return c + f" --as-of {AS_OF} --out {{out}}"


ACC_H = ["account_id", "account_name", "domain", "parent_id", "owner", "employees", "annual_revenue", "country", "state",
         "postal_code", "metro", "time_zone", "industry", "sub_industry", "naics", "use_case", "company_type",
         "funding_stage", "open_pipeline", "arr", "fit_score", "potential", "engagement", "locked"]
REP_H = ["rep", "role", "segment", "start_date", "quota", "ote", "location", "active"]
HIST_H = ["account_id", "outcome", "amount", "cycle_days", "close_date", "rep"]
SYL = ["Ver", "Lum", "Cad", "Orr", "Brix", "Tal", "Quen", "Mor", "Zel", "Haw", "Pim", "Sor"]
END = ["dane", "wick", "holt", "mere", "ford", "gate", "stone", "vale"]
INDS = ["Software", "Manufacturing", "Healthcare", "Retail"]


def accounts(reps, per_rep=8, potential=None, pipeline=None, emp=600, pipe_on=None):
    """potential/pipeline: {rep: total}; spread evenly over the rep's accounts."""
    rows = [ACC_H]
    k = 0
    for r in reps:
        for j in range(per_rep):
            k += 1
            name = SYL[k % 12] + END[(k * 3) % 8] + f" {INDS[k % 4]} {k}"
            dom = name.split()[0].lower() + f"{k}.example"
            pot = (potential or {}).get(r, 8_000_000) / per_rep
            k_pipe = pipe_on or per_rep   # pipeline sits on the first pipe_on accounts of each book
            pipe = (pipeline or {}).get(r, 0) / k_pipe if j < k_pipe else 0
            rows.append([f"T{k:03d}", name, dom, "", r, str(emp), str(emp * 150000), "US", "CA", "94016", "",
                         "America/Los_Angeles", INDS[k % 4], "", "", "Ops", "Private", "Series C",
                         str(round(pipe)), "0", "", str(round(pot)), "", ""])
    return rows


def history(per_rep_wins, losses_per_rep=0, amount=None, reps=None):
    """per_rep_wins: {rep: total won amount in the trailing 12 months}, split into 4 wins."""
    rows = [HIST_H]
    k = 0
    for r, tot in per_rep_wins.items():
        for j in range(4):
            k += 1
            rows.append([f"T{k:03d}", "Won", str(round(tot / 4)), "60", f"2026-0{2 + 2 * j}-15", r])
        for j in range(losses_per_rep):
            k += 1
            rows.append([f"T{k:03d}", "Lost", str(round(tot / 4)), "60", f"2026-0{3 + j % 6}-10", r])
    return rows


def reps(spec):
    rows = [REP_H]
    for rep, role, start, quota in spec:
        rows.append([rep, role, "Mid-market", start, str(quota), str(quota // 4), "Remote", "true"])
    return rows


ATT = {"page": "metrics/quota-attainment.md", "sources": ["rre", "tunmed"]}
CAP = {"page": "metrics/capacity-coverage.md", "sources": ["rre", "operator"]}
COV = {"page": "metrics/pipeline-coverage.md", "sources": ["kcov", "ktogo"]}
FIXED = {"page": "failure-modes/fixed-coverage-rule.md", "sources": ["kcov", "k3x"]}
BAL = {"page": "metrics/territory-potential-balance.md", "sources": ["zs"]}


def build():
    n = 0
    # 01: ramping rep in the attainment base (P0)
    sp = [("R01", "Account Executive", "2022-02-01", 1_000_000), ("R02", "Account Executive", "2021-06-01", 1_000_000),
          ("R03", "Account Executive", "2023-01-09", 1_000_000), ("R04", "Account Executive", "2025-10-15", 1_000_000)]
    rr = [s[0] for s in sp]
    pipe = {r: 3_500_000 for r in rr}
    write_case("TR-01-ramping-rep-attainment", SKILL, "A rep hired 13.5 months ago, still ramping for half the window",
               cmd(target=4_000_000, config=False),
               {"accounts.csv": accounts(rr, pipeline=pipe), "reps.csv": reps(sp),
                "history.csv": history({"R01": 1_000_000, "R02": 900_000, "R03": 1_100_000, "R04": 300_000})}, {
        "kind": "target", "polarity": "value",
        "expected": "R04 (hired 2025-10-15, ramp about 6 months, so ramping until about April 2026) is left out of "
                    "the trailing-12-month attainment base (window 2025-11-30 to 2026-11-30). Median attainment of "
                    "the fully ramped reps R01-R03 = median(1.00, 0.90, 1.10) = 1.00, not median of four = 0.95.",
        "derivation": "metrics/quota-attainment.md, Formula: 'Include only sellers fully ramped and in seat for the "
                      "whole period; report ramping reps separately, against their ramp quota' [^rre: Kellogg, 'The "
                      "use of ramped rep equivalents (RREs) in sales analytics and modeling']; 'Counting ramping reps "
                      "against full quota makes attainment look worse than performance is.' Median per [^tunmed: "
                      "Tunguz, 'Sales planning using median, not mean'].",
        "wiki": [ATT, CAP],
        "gap_p0": "territories P0: attainment window (rep hired 13 months ago included; start <= window_start - ramp)",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "json", "file": "territories_summary.json", "path": "capacity.trailing_attainment.R04",
                    "op": "absent", "why": "ramping rep not in the attainment base"},
                   {"type": "json", "file": "territories_summary.json", "path": "capacity.attainment",
                    "op": "approx", "value": 1.0, "tol": 0.005}]})
    n += 1

    # 02: capacity counts only quota-carrying closing roles (P0)
    sp = [("R01", "Account Executive", "2022-02-01", 1_000_000), ("R02", "Account Executive", "2021-06-01", 1_000_000),
          ("R03", "Account Executive", "2023-01-09", 1_000_000), ("S01", "SDR", "2022-05-02", 400_000)]
    rr = [s[0] for s in sp if s[0].startswith("R")]
    write_case("TR-02-capacity-roles", SKILL, "An SDR with a pipeline quota sits in the same roster as three AEs",
               cmd(target=3_200_000), {
                   "accounts.csv": accounts(rr, pipeline={r: 3_500_000 for r in rr}), "reps.csv": reps(sp),
                   "history.csv": history({"R01": 1_000_000, "R02": 1_000_000, "R03": 1_000_000}),
                   "config.json": {"expected_attainment": 100, "rep_attrition_pct": 0}}, {
        "kind": "target", "polarity": "value",
        "expected": "Bookings capacity counts the three fully ramped AEs only: 3 x 1,000,000 x 100% = 3,000,000. The "
                    "SDR's 400,000 pipeline quota is not bookings capacity (it would give 3,400,000), so the plan "
                    "is about 200,000 short of the 3,200,000 target, not 200,000 over.",
        "derivation": "metrics/capacity-coverage.md: Capacity = RREs x steady-state productivity, 'Compute by role and "
                      "segment' [^rre: Kellogg, RREs]; Pitfall: 'Counting every head as fully productive.' An SDR "
                      "books no revenue, so it contributes no bookings RREs. 3 AEs x 1.0M x 1.0 = 3.0M; coverage = "
                      "3.0 / 3.2 = 0.94.",
        "wiki": [CAP, {"page": "metrics/rep-ramp-time.md", "sources": ["bridgesdr"]}],
        "gap_p0": "territories P0: role-aware capacity (quota_roles AE/AM; other roles excluded and listed)",
        "weak": "Assumes the roster's SDR quota is a pipeline quota; a team that gives SDRs a bookings quota would "
                "disagree. The wiki says capacity is by role but gives no role list.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "json", "file": "territories_summary.json", "path": "capacity.capacity", "op": "approx",
                    "value": 3_000_000, "tol": 30_000}]})
    n += 1

    # 03/04: lens pair on pipeline coverage
    sp = [("R01", "Account Executive", "2022-02-01", 1_000_000), ("R02", "Account Executive", "2021-06-01", 1_000_000),
          ("R03", "Account Executive", "2023-01-09", 1_000_000), ("R04", "Account Executive", "2022-09-12", 1_000_000)]
    rr = [s[0] for s in sp]
    # high conversion (expansion-heavy): 4 wins, 2 losses per rep -> win rate 67%, required ~1.5x
    write_case("TR-03-lens-coverage-high-conversion", SKILL,
               "Expansion-heavy book converting 2 of 3 deals, carrying 2.2x pipeline",
               cmd(target=4_000_000), {
                   "accounts.csv": accounts(rr, pipeline={r: 2_200_000 for r in rr}), "reps.csv": reps(sp),
                   "history.csv": history({r: 1_000_000 for r in rr}, losses_per_rep=2),
                   "config.json": {"expected_attainment": 100}}, {
        "kind": "lens", "polarity": "noflag",
        "expected": "No rep is flagged for low pipeline and there is no 'review pipeline generation' recommendation: "
                    "history converts 16 of 24 deals (67%), so required coverage is about 1 / 0.67 = 1.5x and every "
                    "rep holds 2.2x.",
        "derivation": "metrics/pipeline-coverage.md: 'Required coverage comes from history, not a rule: 1 / the share "
                      "of pipeline ... that closed won' [^kcov: Kellogg, 'Target pipeline coverage is not the inverse "
                      "of win rate']; failure-modes/fixed-coverage-rule.md: set it separately by segment and type, "
                      "'expansion can convert close to or above 100%' [^k3x]. A fixed 3x floor is the failure mode.",
        "wiki": [COV, FIXED],
        "gap_p0": "territories P0: replace the fixed 3-5x pipeline / annual quota coverage check",
        "weak": "History gives a closed-deal win rate, not week-3 pipeline conversion (no snapshots exist in this "
                "input); the wiki's preferred base is fixed-point conversion.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "balance_scorecard.csv", "where": {"pipeline_coverage": "low"},
                    "op": "absent"},
                   {"type": "text", "file": "report.md", "regex": r"review pipeline generation", "op": "absent"}]})
    n += 1

    # low conversion enterprise: 4 wins, 20 losses per rep -> win rate 17%, required ~6x; reps hold 4x
    write_case("TR-04-lens-coverage-low-conversion", SKILL,
               "Enterprise book winning 1 in 6, carrying 4x pipeline", cmd(target=4_000_000), {
                   "accounts.csv": accounts(rr, pipeline={r: 4_000_000 for r in rr}, emp=4000), "reps.csv": reps(sp),
                   "history.csv": history({r: 1_000_000 for r in rr}, losses_per_rep=20),
                   "config.json": {"expected_attainment": 100}}, {
        "kind": "lens", "polarity": "flag",
        "expected": "Reps are reported short of the coverage they need: history converts 16 of 96 deals (17%), so "
                    "required coverage is about 6x and 4x is not enough, although it sits inside a fixed 3-5x band.",
        "derivation": "metrics/pipeline-coverage.md: required coverage = 1 / historical conversion [^kcov]; "
                      "failure-modes/fixed-coverage-rule.md, Varies by segment: 'Enterprise teams with low win rates "
                      "carry higher multiples by value' [^kenough][^sloft]. 1 / (16/96) = 6.0x > 4x.",
        "wiki": [COV, {"page": "failure-modes/fixed-coverage-rule.md", "sources": ["kcov", "kenough", "sloft"]}],
        "gap_p0": "territories P0: replace the fixed 3-5x pipeline / annual quota coverage check",
        "weak": "Same base caveat as TR-03; a fix that answers 'not assessed' for lack of snapshots fails this case.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv_value", "file": "balance_scorecard.csv", "where": {"rep": "R01"},
                    "column": "pipeline_coverage", "op": "nin", "value": ["ok", "", "high", "not assessed"],
                    "why": "R01 (4x vs ~6x needed) is reported short"}]})
    n += 1

    # 05: clean balanced control
    write_case("TR-05-clean-balanced", SKILL, "Four ramped reps with equal potential and ample pipeline",
               cmd(target=4_000_000), {
                   "accounts.csv": accounts(rr, pipeline={r: 4_400_000 for r in rr}), "reps.csv": reps(sp),
                   "history.csv": history({r: 1_000_000 for r in rr}, losses_per_rep=12),
                   "config.json": {"expected_attainment": 100}}, {
        "kind": "control", "polarity": "noflag",
        "expected": "Every territory is in band (potential equal), no balance moves, no low-coverage flag (win rate "
                    "16/64 = 25%, required about 4x, each rep holds 4.4x).",
        "derivation": "metrics/territory-potential-balance.md: out of balance when potential is more than 15% from "
                      "the team average [^zs: Canaday, 'Territorial dominance: perfect balance']; all four are at "
                      "0%. Coverage per metrics/pipeline-coverage.md [^kcov]: 4.4x >= 1/0.25 = 4x.",
        "wiki": [BAL, COV],
        "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv", "file": "balance_scorecard.csv", "where": {"in_band": "no"}, "op": "absent"},
                   {"type": "csv", "file": "moves.csv", "where": {"type": "balance"}, "op": "absent",
                    "missing_ok": True},
                   {"type": "csv", "file": "balance_scorecard.csv", "where": {"pipeline_coverage": "low"},
                    "op": "absent"}]})
    n += 1

    # 06: true imbalance must be flagged
    pot = {"R01": 8_000_000, "R02": 8_000_000, "R03": 8_000_000, "R04": 16_000_000}
    write_case("TR-06-overloaded-book", SKILL, "One book holds twice the potential of its peers", cmd(target=4_000_000), {
        "accounts.csv": accounts(rr, potential=pot, pipeline={r: 4_400_000 for r in rr}, pipe_on=4),
        "reps.csv": reps(sp),
        "history.csv": history({r: 1_000_000 for r in rr}, losses_per_rep=12),
        "config.json": {"expected_attainment": 100}}, {
        "kind": "target", "polarity": "flag",
        "expected": "R04 is out of band: team average potential = 40M / 4 = 10M, R04 = 16M = +60%; R01-R03 = 8M = "
                    "-20%, also out of band. At least one balance move from R04 is proposed.",
        "derivation": "metrics/territory-potential-balance.md, Formula: potential / team average; 'out of balance "
                      "when either is more than 15% above or below the average, the threshold ZS used' [^zs].",
        "wiki": [BAL, {"page": "failure-modes/unbalanced-territories.md", "sources": ["zs"]}],
        "gap_p0": None,
        "notes": "Plumbing fix after the first run: every account carried open pipeline, and the skill (soundly) "
                 "never moves an account with an open deal, so no move was possible. Pipeline now sits on half of "
                 "each book; expected value unchanged.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv_value", "file": "balance_scorecard.csv", "where": {"rep": "R04"}, "column": "in_band",
                    "op": "eq", "value": "no"},
                   {"type": "csv", "file": "moves.csv", "where": {"from_rep": "R04"}, "op": "count_ge", "value": 1}]})
    n += 1
    return n
