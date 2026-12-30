"""revops-renewals cases. Keys come from the RevOps wiki (pages and footnote labels cited per key)."""
from _lib import write_case

PREFIX = "RN"
SKILL = "revops-renewals"
CH = ["account", "contract_id", "start", "end_date", "renewal_date", "term_months", "auto_renew", "notice_days",
      "notice_basis", "annual_value", "uplift_cap_pct", "renewal_quote", "currency", "owner", "status", "documents",
      "renews_contract", "product"]
MH = ["account", "month", "starting", "new", "expansion", "contraction", "churn", "currency"]
SH = ["account", "date", "logins_30d", "logins_prev_30d", "seats_used", "seats_purchased", "open_tickets", "nps",
      "days_late"]
PLAYBOOK = {"page": "templates/renewal-playbook-and-churn-codes.md", "sources": ["operator", "gitren", "sfben"]}


def c(account, cid, start, end, renewal, auto, notice, basis, value, owner="Rowan Vell"):
    return [account, cid, start, end, renewal, 12, auto, notice, basis, value, 5, "", "USD", owner, "open", "",
            "", "Platform"]


def cmd(*files, as_of="2026-11-30"):
    flags = {"contracts": "--contracts", "arr_movements": "--arr-movements", "signals": "--signals",
             "contacts": "--contacts"}
    parts = " ".join(f"{flags[f]} {{input}}/{f}.csv" for f in files)
    return "{py} {skill}/scripts/renewals.py " + parts + f" --as-of {as_of} --out {{out}}"


def months(start_y, start_m, n):
    out, y, m = [], start_y, start_m
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def movements(plan, month_list):
    """plan: {account: {month: (new, expansion, contraction, churn)}}; opening balance from 'open' key."""
    rows = [MH]
    for acct in sorted(plan):
        bal = plan[acct].get("open", 0)
        for m in month_list:
            nw, ex, co, ch = plan[acct].get(m, (0, 0, 0, 0))
            rows.append([acct, m, bal, nw, ex, co, ch, "USD"])
            bal = bal + nw + ex - co - ch
    return rows


def build():
    n = 0
    filler = [c("Quarrytown Labs", "F-901", "2026-07-01", "2027-06-30", "2027-07-01", "no", 60, "calendar", 40000),
              c("Westerby Analytics", "F-902", "2026-08-01", "2027-07-31", "2027-08-01", "yes", 60, "calendar", 52000)]

    # RN-01: notice period missing, renewal 100 days out (inside the T-120 start of renewal work)
    write_case("RN-01-notice-missing-100d", SKILL, "Missing notice period on a renewal 100 days out",
               cmd("contracts"),
               {"contracts.csv": [CH, c("Harbourline Freight", "N-101", "2026-03-10", "2027-03-09", "2027-03-10",
                                         "yes", "", "", 88000)] + filler},
               {"kind": "target", "polarity": "flag",
                "expected": "N-101 (auto-renews 2027-03-10, 100 days after the as-of date, notice period blank) is listed "
                            "for the user to read the notice clause now.",
                "derivation": "Renewal playbook: the default start of renewal work is T-120 days ('The default start is 120 "
                              "days out, as the operator observed and close to GitLab's four-month prompt'), and the "
                              "notice period is copied from the closed deal [sfben]. A renewal at T-100 is inside the "
                              "worked window, so an auto-renewing contract with no notice period on file must be surfaced; "
                              "waiting for T-90 loses the window if the clause turns out to be 90+ days.",
                "wiki": [PLAYBOOK, {"page": "metrics/renewal-opportunity-lead-time.md", "sources": ["gitrenew", "gainsight"]}],
                "gap_p0": "renewals P0 1: missing-notice horizon (only listed within 90 days)",
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "json", "file": "renewals_summary.json", "path": "traps.count_by_hand",
                            "op": "contains", "value": "N-101",
                            "why": "the contract with no notice period is in the to-check list"}]})
    n += 1

    # RN-02: health back-test where red accounts churn at the base rate (lift = 1)
    accts = [f"Account {x}" for x in "ABCDEFGHIJ"]
    red = set(accts[:5])
    churned = {accts[0], accts[1], accts[5], accts[6]}
    ml = months(2026, 1, 10)
    plan = {}
    for a in accts:
        plan[a] = {"open": 12000}
        if a in churned:
            plan[a]["2026-08"] = (0, 0, 0, 12000)
    sig = [SH]
    for a in accts:
        for d in ("2026-03-01", "2026-04-01"):
            sig.append([a, d, 10, 100, 2, 10, 20, 2, 90] if a in red else [a, d, 100, 100, 10, 10, 0, 10, 0])
    con = [CH] + [c(a, f"H-2{i:02d}", "2026-01-01", "2026-12-31", "2027-01-01", "no", 30, "calendar", 12000)
                  for i, a in enumerate(accts)]
    write_case("RN-02-health-lift-one", SKILL, "Health back-test where red accounts churn at the base rate",
               cmd("contracts", "arr_movements", "signals", as_of="2026-10-31"),
               {"contracts.csv": con, "arr_movements.csv": movements(plan, ml), "signals.csv": sig},
               {"kind": "target", "polarity": "flag",
                "expected": "Back-test is not reported as 'validated': red accounts churned 2 of 5 (40%), all accounts "
                            "4 of 10 (40%), lift 1.0, so the score does not separate churners.",
                "derivation": "Churn lift = churn rate of red accounts / churn rate of all accounts in the window "
                              "(health-score-churn-lift, wiki working definition). 40% / 40% = 1.0; 'A lift of 1 means "
                              "the score tells you nothing.' health-score-not-validated: weights change only after a test "
                              "that shows lift [operator][hackernoon]. Half the churners were green (missed churn 2/4).",
                "wiki": [{"page": "metrics/health-score-churn-lift.md", "sources": ["unsourced", "hackernoon", "operator"]},
                         {"page": "failure-modes/health-score-not-validated.md", "sources": ["hackernoon", "operator", "gainsight"]}],
                "gap_p0": "renewals P0 2: back-test labelled 'validated' whatever it finds",
                "notes": "plumbing fix after first run: the report regex matched 'uplift'; tightened to a whole-word 'lift'. "
                         "Expected value unchanged.",
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "json", "file": "renewals_summary.json", "path": "health.backtest.status",
                            "op": "nin", "value": ["validated"], "why": "lift 1.0 must not read as validated"},
                           {"type": "text", "file": "report.md",
                            "regex": r"\blift\b|no better than|does not separate|doesn't separate|not separat|tells (you )?nothing",
                            "op": "present", "why": "the report says the score does not separate churners"}]})
    n += 1

    # RN-03: auto-renew with notice deadline already passed (true positive)
    write_case("RN-03-missed-notice-window", SKILL, "Auto-renewing contract whose notice deadline passed",
               cmd("contracts"),
               {"contracts.csv": [CH, c("Lindqvist Tooling", "M-301", "2025-12-20", "2026-12-19", "2026-12-20",
                                         "yes", 60, "calendar", 61000)] + filler},
               {"kind": "target", "polarity": "flag",
                "expected": "M-301 is a missed notice window: 60 calendar days before 2026-12-20 is 2026-10-21, 40 days "
                            "before the as-of date, and it auto-renews.",
                "derivation": "The renewal playbook timeline puts 'check the notice period' in the T-30 step and copies "
                              "the notice period and auto-renew flag onto the renewal [sfben][operator]. 2026-12-20 minus "
                              "60 days = 2026-10-21 < 2026-11-30, so the window has passed.",
                "wiki": [PLAYBOOK, {"page": "templates/closed-won-handoff-package.md", "sources": ["operator"]}],
                "gap_p0": None,
                "checks": [{"type": "json", "file": "renewals_summary.json", "path": "missed_notice_windows",
                            "op": "contains", "value": "M-301"},
                           {"type": "json", "file": "renewals_summary.json", "path": "traps.missed_window",
                            "op": "contains", "value": "M-301"}]})
    n += 1

    # RN-04: notice given in months
    write_case("RN-04-notice-in-months", SKILL, "Notice period written in months",
               cmd("contracts"),
               {"contracts.csv": [CH, c("Brightwater Clinics", "K-401", "2026-04-01", "2027-03-31", "2027-03-31",
                                         "yes", "3 months", "calendar", 47000)] + filler},
               {"kind": "target", "polarity": "value",
                "expected": "K-401 notice deadline 2026-12-31 (three calendar months before 2027-03-31).",
                "derivation": "Notice period is a renewal term carried onto the renewal record [sfben]; the deadline is "
                              "the renewal date minus the notice period: 2027-03-31 minus 3 months = 2026-12-31.",
                "wiki": [PLAYBOOK, {"page": "templates/closed-won-handoff-package.md", "sources": ["operator"]}],
                "gap_p0": None,
                "weak": "calendar arithmetic; the wiki only requires the notice period to be carried and checked, it "
                        "says nothing about month units",
                "checks": [{"type": "csv_value", "file": "renewal_calendar.csv", "where": {"contract_id": "K-401"},
                            "column": "notice_deadline", "op": "eq", "value": "2026-12-31"}]})
    n += 1

    # RN-05: 12-month cohort NRR/GRR (lens: annual window vs quarterly rows)
    ml = months(2025, 10, 12)
    plan = {"Ashgrove Retail": {"open": 100000, "2025-11": (0, 10000, 0, 0), "2026-02": (0, 10000, 0, 0),
                                "2026-05": (0, 10000, 0, 0), "2026-08": (0, 10000, 0, 0)},
            "Bellmont Logistics": {"open": 100000},
            "Corrin Media": {"open": 100000, "2026-03": (0, 0, 5000, 0)},
            "Dunmore Health": {"2026-01": (50000, 0, 0, 0), "2026-06": (0, 20000, 0, 0)}}
    con = [CH] + [c(a, f"T-5{i}", "2025-10-01", "2026-09-30", "2026-10-01", "no", 30, "calendar", 100000)
                  for i, a in enumerate(sorted(plan))]
    write_case("RN-05-nrr-trailing-12m", SKILL, "Retention over twelve months of movements",
               cmd("contracts", "arr_movements", as_of="2026-09-30"),
               {"contracts.csv": con, "arr_movements.csv": movements(plan, ml)},
               {"kind": "lens", "polarity": "value",
                "expected": "12-month cohort NRR 111.7% and GRR 98.3% (cohort = accounts paying on 2025-10-01; "
                            "Dunmore Health, new in 2026-01, excluded).",
                "derivation": "NRR (cohort method): end-of-12-months recurring revenue from customers paying at the start "
                              "/ their starting revenue [saascap]; window trailing 12 months [ddog10k]; customers who "
                              "joined in the period excluded [cflt]. Start 300,000; end 140,000 + 100,000 + 95,000 = "
                              "335,000; NRR = 111.67%. GRR leaves expansion out, each customer capped at start "
                              "[saascap][saascapgood]: (100,000 + 100,000 + 95,000) / 300,000 = 98.33%. Quarterly rows "
                              "(about 103%) are a different window: the lens is annual vs quarterly.",
                "wiki": [{"page": "metrics/net-revenue-retention.md", "sources": ["saascap", "ddog10k", "cflt"]},
                         {"page": "metrics/gross-revenue-retention.md", "sources": ["saascap", "saascapgood"]}],
                "gap_p0": None,
                "weak": "passes if the 12-month figure appears anywhere (for example a start-cohort row); it does not "
                        "test that the headline retention is the annual one",
                "checks": [{"type": "text", "file": "retention.csv", "regex": r"\b111\.7\b", "op": "present",
                            "why": "12-month NRR present"},
                           {"type": "text", "file": "retention.csv", "regex": r"\b98\.3\b", "op": "present",
                            "why": "12-month GRR present"},
                           {"type": "text", "file": "report.md", "regex": r"111\.7\s*%", "op": "present",
                            "why": "the report states the 12-month NRR"}]})
    n += 1

    # RN-06: clean control
    con = [CH] + [c(a, f"G-6{i}", s, e, r, auto, 60, "calendar", v) for i, (a, s, e, r, auto, v) in enumerate([
        ("Elmstead Dental", "2026-07-01", "2027-06-30", "2027-07-01", "yes", 30000),
        ("Fenwick Assay", "2026-08-01", "2027-07-31", "2027-08-01", "no", 45000),
        ("Glenrock Supply", "2026-09-01", "2027-08-31", "2027-09-01", "yes", 38000),
        ("Hollin Data", "2026-06-15", "2027-06-14", "2027-06-15", "no", 72000)])]
    sig = [SH] + [[a, "2026-11-15", 120, 110, 18, 20, 1, 9, 0] for a in
                  ("Elmstead Dental", "Fenwick Assay", "Glenrock Supply", "Hollin Data")]
    cts = [["account", "contact", "role", "last_activity", "left"]] + [
        [a, f"Contact {i}", "champion", "2026-11-20", "no"] for i, a in
        enumerate(("Elmstead Dental", "Fenwick Assay", "Glenrock Supply", "Hollin Data"))]
    write_case("RN-06-clean-book", SKILL, "Healthy book with renewals far out",
               cmd("contracts", "signals", "contacts"),
               {"contracts.csv": con, "signals.csv": sig, "contacts.csv": cts},
               {"kind": "control", "polarity": "noflag",
                "expected": "Nothing flagged: no missed windows, no traps, nothing to count by hand, no at-risk accounts.",
                "derivation": "All renewals are 197+ days out (outside the T-120/T-180 windows of the renewal playbook), "
                              "notice periods are stated in calendar days, signals are healthy and champions active.",
                "wiki": [PLAYBOOK, {"page": "templates/customer-health-score-spec.md", "sources": ["operator"]}],
                "gap_p0": None,
                "checks": [{"type": "exit", "op": "eq", "value": 0},
                           {"type": "json", "file": "renewals_summary.json", "path": "missed_notice_windows", "op": "falsy"},
                           {"type": "json", "file": "renewals_summary.json", "path": "traps.missed_window", "op": "falsy"},
                           {"type": "json", "file": "renewals_summary.json", "path": "traps.deadline_close", "op": "falsy"},
                           {"type": "json", "file": "renewals_summary.json", "path": "traps.count_by_hand", "op": "falsy"},
                           {"type": "json", "file": "renewals_summary.json", "path": "at_risk", "op": "falsy"}]})
    n += 1

    # Round 3: commitment burn (failure-modes/commitments-and-notice-dates-untracked.md, metrics/commitment-burn-rate.md).
    BURN = [{"page": "metrics/commitment-burn-rate.md", "sources": ["snowflake", "mongodb"]},
            {"page": "failure-modes/commitments-and-notice-dates-untracked.md", "sources": ["snow"]}]
    def burn_case(cid, title, monthly, key):
        con = [CH + ["commitment"]] + [c("Marlow Exchange", "U-701", "2026-01-01", "2026-12-31", "2027-01-01", "no",
                                          60, "calendar", 120000) + [120000]]
        use = [["contract_id", "account", "month", "consumed"]] + [
            ["U-701", "Marlow Exchange", m, monthly] for m in months(2026, 1, 11)]
        write_case(cid, SKILL, title, cmd("contracts") + " --usage {input}/usage.csv",
                   {"contracts.csv": con, "usage.csv": use}, key)
    burn_case("RN-07-commitment-behind-late-in-term", "Committed customer far behind with a month to go", 4000,
              {"kind": "target", "polarity": "flag",
               "expected": "Burn ratio about 0.40 on U-701, flagged as behind its commitment (not On pace and not an "
                           "early renewal): most of the commitment will go unused, so the renewal is at risk.",
               "derivation": "commitment-burn-rate.md Formula: burn ratio = (consumed / committed) / (days elapsed / "
                             "days in term) = (44,000 / 120,000) / (334 / 365) = 0.367 / 0.915 = 0.40; below 1 the "
                             "customer reaches term end with commitment unused (the wiki's own definition) for a "
                             "capacity contract [^snowflake]. commitments-and-notice-dates-untracked.md Signal: "
                             "customers far behind their commitment late in the term; Fix: customers behind on a "
                             "commitment get a usage review well before renewal [^snow].",
               "wiki": BURN, "gap_p0": None,
               "checks": [{"type": "exit", "op": "eq", "value": 0},
                          {"type": "csv_value", "file": "usage_burn.csv", "where": {"contract_id": "U-701"},
                           "column": "burn_ratio", "op": "approx", "value": 0.40, "tol": 0.02},
                          {"type": "csv", "file": "usage_burn.csv", "where": {"contract_id": "U-701"},
                           "where_in": {"flag": ["On pace", "Early renewal", "Pay as you go", ""]}, "op": "absent",
                           "why": "40% of the way through a commitment with 8% of the term left is not on pace"}]})
    n += 1
    burn_case("RN-08-lens-commitment-on-pace", "The same contract used at the pace of its term", 10000,
              {"kind": "lens", "polarity": "noflag",
               "expected": "Burn ratio about 1.0 on U-701 and no behind or early flag: usage matches the share of the "
                           "term passed.",
               "derivation": "Same formula: (110,000 / 120,000) / (334 / 365) = 0.917 / 0.915 = 1.00, neither below 1 "
                             "(unused commitment) nor well above it (early run-out).",
               "wiki": BURN, "gap_p0": None,
               "checks": [{"type": "exit", "op": "eq", "value": 0},
                          {"type": "csv_value", "file": "usage_burn.csv", "where": {"contract_id": "U-701"},
                           "column": "burn_ratio", "op": "approx", "value": 1.00, "tol": 0.02},
                          {"type": "csv_value", "file": "usage_burn.csv", "where": {"contract_id": "U-701"},
                           "column": "flag", "op": "eq", "value": "On pace"}]})
    n += 1
    return n
