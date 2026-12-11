"""revops-quota-capacity cases (round 2), keyed to the RevOps wiki: ramped-rep attainment, quota-to-OTE by
segment (lens), credit table (automatic renewals; self-serve rule for product-led), clean control."""
import copy

from _lib import write_case

PREFIX = "QC"
SKILL = "revops-quota-capacity"
AS_OF = "2026-12-31"

RH = ["rep", "role", "segment", "start_date", "end_date", "leave_type", "quota", "prior_quota", "ote", "currency"]
BH = ["deal_id", "rep", "account", "close_date", "amount", "currency", "type", "prior_amount", "discount_pct",
      "seller_involved"]
CONFIG = {"plan_start": "2027-01-01", "currency": "USD", "quota_roles": ["AE", "AM"],
          "quota_types": ["new", "expansion"], "quota_quarter_split": [25, 25, 25, 25]}
PLAN = {"plan_name": "FY27 AE plan", "effective_date": "2027-01-01", "currency": "USD", "commission_budget": None,
        "double_credit_pct": None,
        "roles": {"AE": {"quota_measure": "new ARR", "base_rate_pct": 10, "pay_mix": [50, 50],
                         "credit": {"new": 1, "expansion": 1, "renewal": 0, "auto_renewal": 0, "step_up": 0,
                                    "self_serve": 0},
                         "renewal_basis": "increase", "self_serve_rule": "", "accelerators": [
                             {"above_pct": 100, "multiplier": 1.5}],
                         "single_deal_cap": None, "clawback_days": 90, "when_earned": "at signature",
                         "ramp_relief": "", "decelerators": "", "disputes": ""}},
        "spiffs": []}
MONTHS = ["2026-01-20", "2026-02-18", "2026-03-18", "2026-04-20", "2026-05-19", "2026-06-17",
          "2026-07-20", "2026-08-18", "2026-09-16", "2026-10-20", "2026-11-17", "2026-12-15"]


def rep(name, segment, start, quota, ote, role="AE"):
    return [name, role, segment, start, "", "", str(quota), str(quota), str(ote), "USD"]


def bookings(per_rep, kind="new", months=MONTHS, prefix="B"):
    """per_rep: {rep: total}; spread evenly over the given dates."""
    rows, k = [], 0
    for r, tot in per_rep.items():
        for d in months:
            k += 1
            rows.append([f"{prefix}{k:04d}", r, f"Acct {r}-{k}", d, str(round(tot / len(months))), "USD", kind, "",
                         "", "yes"])
    return rows


def cmd(plan=False):
    c = "{py} {skill}/scripts/quota_capacity.py --roster {input}/roster.csv --bookings {input}/bookings.csv"
    if plan:
        c += " --comp-plan {input}/comp_plan.json"
    return c + " --config {input}/config.json --as-of " + AS_OF + " --out {out}"


def line(*parts):
    return "(?m)^" + "".join(f"(?=[^\\n]*{p})" for p in parts) + "[^\\n]*$"


ATT = {"page": "metrics/quota-attainment.md", "sources": ["rre", "tunmed"]}
OTE = {"page": "metrics/quota-to-ote-ratio.md", "sources": ["lemkin", "bridgeae"]}
COMP = {"page": "failure-modes/comp-pays-wrong-behaviour.md", "sources": ["operator", "echai"]}
CAP = {"page": "metrics/capacity-coverage.md", "sources": ["rre", "tunmed"]}


def build():
    n = 0
    # QC-01: rep hired 13 months before the plan is ramping in the window
    roster = [RH] + [rep(f"R0{i}", "Mid-market", s, 1_000_000, 220_000) for i, s in
                     enumerate(["2022-03-01", "2021-09-13", "2023-02-06", "2022-10-03"], 1)] + [
        rep("R05", "Mid-market", "2025-12-01", 1_000_000, 220_000)]
    bk = bookings({"R01": 1_000_000, "R02": 900_000, "R03": 1_100_000, "R04": 1_500_000})
    bk += bookings({"R05": 300_000}, months=MONTHS[6:], prefix="C")
    write_case("QC-01-ramping-rep-out-of-attainment", SKILL,
               "A rep hired 2025-12-01 is still ramping for half of the 2026 window", cmd(),
               {"roster.csv": roster, "bookings.csv": [BH] + bk, "config.json": CONFIG}, {
        "kind": "target", "polarity": "value",
        "expected": "R05 (start 2025-12-01, about 6 months to ramp, so ramping until about June 2026) is left out of "
                    "the 2026 attainment base. Ramped reps R01-R04 attain 100%, 90%, 110%, 150%: median 105%, 3 of 4 "
                    "(75%) at quota. Counting R05 (30%) would give a median of 100% and 60% at quota.",
        "derivation": "metrics/quota-attainment.md, Formula: 'Include only sellers fully ramped and in seat for the "
                      "whole period; report ramping reps separately' [^rre: Kellogg, RREs]; report 'the share at or "
                      "above 100%, the median and the spread, because a mean hides a weak middle' [^tunmed]. "
                      "median(0.9, 1.0, 1.1, 1.5) = 1.05.",
        "wiki": [ATT], "gap_p0": None,
        "weak": "The ramp length (about 6 months) is not in the wiki; any ramp over 1 month puts R05 out of the base.",
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "csv_value", "file": "attainment.csv", "where": {"rep": "R05"}, "column": "included",
                    "op": "in", "value": ["no", "false", "0", "excluded"], "why": "ramping rep out of the base"},
                   {"type": "text", "file": "report.md", "regex": r"\b105(\.0)?\s?%", "op": "present",
                    "why": "median attainment of ramped reps 105%"}]})
    n += 1

    # QC-02 (lens: segment): same 3x ratio is fine for SMB, low for enterprise
    roster = [RH, rep("S01", "SMB", "2022-03-01", 450_000, 150_000), rep("S02", "SMB", "2022-06-06", 450_000, 150_000),
              rep("E01", "Enterprise", "2021-09-13", 600_000, 200_000),
              rep("E02", "Enterprise", "2022-01-10", 600_000, 200_000),
              rep("M01", "Mid-market", "2022-04-04", 900_000, 200_000)]
    bk = bookings({"S01": 450_000, "S02": 430_000, "E01": 600_000, "E02": 580_000, "M01": 900_000})
    write_case("QC-02-lens-quota-to-ote-by-segment", SKILL,
               "SMB and enterprise AEs both at 3x quota-to-OTE", cmd(),
               {"roster.csv": roster, "bookings.csv": [BH] + bk, "config.json": CONFIG}, {
        "kind": "lens", "polarity": "flag",
        "expected": "E01 and E02 (enterprise, 600,000 / 200,000 = 3.0x) are flagged below the 4-5x enterprise band; "
                    "S01 and S02 (SMB, 3.0x) are inside the about-3x SMB band and are not flagged; M01 (4.5x) is fine.",
        "derivation": "metrics/quota-to-ote-ratio.md, What good looks like: 'The ratio rises with deal size: about "
                      "3x for SMB and 4-5x for mid-market and enterprise in one practitioner's rule' [^lemkin: "
                      "Lemkin, '8 top tips to building your very first sales comp plan']; survey median 4.6 "
                      "[^bridgeae].",
        "wiki": [OTE], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "json", "file": "quota_capacity_summary.json", "path": "findings", "op": "contains",
                    "value": "E01", "why": "enterprise rep at 3x flagged"},
                   {"type": "json", "file": "quota_capacity_summary.json", "path": "findings",
                    "op": "not_contains", "value": "S01", "why": "SMB rep at 3x not flagged"}]})
    n += 1

    # QC-03: comp plan pays full rate on automatic renewals
    roster = [RH] + [rep(f"R0{i}", "Mid-market", "2022-03-01", 1_000_000, 220_000) for i in range(1, 6)]
    bk = bookings({f"R0{i}": v for i, v in zip(range(1, 6), [850_000, 950_000, 1_000_000, 1_050_000, 1_150_000])})
    bk += [[f"AR{i:03d}", f"R0{i % 5 + 1}", f"Renewing Co {i}", MONTHS[i % 12], "60000", "USD", "auto-renewal",
            "60000", "", "no"] for i in range(1, 9)]
    plan = copy.deepcopy(PLAN)
    plan["roles"]["AE"]["credit"]["auto_renewal"] = 1
    write_case("QC-03-comp-pays-automatic-renewals", SKILL,
               "The AE credit table pays full rate on automatic renewals", cmd(plan=True),
               {"roster.csv": roster, "bookings.csv": [BH] + bk, "comp_plan.json": plan, "config.json": CONFIG}, {
        "kind": "target", "polarity": "flag",
        "expected": "The credit table's automatic-renewal rate (1.0) is flagged: last year 8 automatic renewals "
                    "worth 480,000 would have paid commission with no seller involvement.",
        "derivation": "failure-modes/comp-pays-wrong-behaviour.md, What good looks like: 'A written table lists each "
                      "revenue type ... who is credited and at what rate. Automatic renewals and contracted step-ups "
                      "pay nothing' [^operator]; Signal: 'Commission is paid on renewals that renew automatically' "
                      "[^operator][^echai].",
        "wiki": [COMP], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "comp_audit.csv", "regex": line("auto", "flag"), "op": "present"}]})
    n += 1

    # QC-04 (lens: product-led): self-serve bookings credited with no self-serve rule
    bk2 = bookings({f"R0{i}": v for i, v in zip(range(1, 6), [850_000, 950_000, 1_000_000, 1_050_000, 1_150_000])})
    bk2 += [[f"SS{i:03d}", f"R0{i % 5 + 1}", f"Signup Co {i}", MONTHS[i % 12], "12000", "USD", "self-serve", "",
             "", "no"] for i in range(1, 13)]
    plan = copy.deepcopy(PLAN)
    plan["roles"]["AE"]["credit"]["self_serve"] = 1
    write_case("QC-04-lens-plg-self-serve-rule-missing", SKILL,
               "Product-led: self-serve revenue is credited to AEs and the plan has no self-serve rule",
               cmd(plan=True),
               {"roster.csv": roster, "bookings.csv": [BH] + bk2, "comp_plan.json": plan, "config.json": CONFIG}, {
        "kind": "lens", "polarity": "flag",
        "expected": "Self-serve bookings exist (12 sign-ups, no seller involved) and the AE plan credits self-serve at "
                    "1.0 with an empty self-serve rule: flagged or sent to review. A sales-led book (QC-05) has no "
                    "self-serve bookings and needs no rule.",
        "derivation": "failure-modes/comp-pays-wrong-behaviour.md: 'Self-serve revenue is credited only where a seller "
                      "played a part, within a stated window, and a sample is audited' [^echai]; By company type: "
                      "'Product-led and hybrid companies need a clear self-serve credit rule' [^echai]. Signal: "
                      "commission 'on self-serve revenue with no seller involvement' [^operator][^echai].",
        "wiki": [COMP, {"page": "segments/plg.md", "sources": ["echai"]}], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "text", "file": "comp_audit.csv", "regex": line("self", "(flag|review)"),
                    "op": "present"}]})
    n += 1

    # QC-05: clean control
    write_case("QC-05-clean-control", SKILL,
               "Five ramped mid-market AEs at 4.5x, even bookings, a credit table that pays only new and expansion",
               cmd(plan=True),
               {"roster.csv": roster, "bookings.csv": [BH] + bookings(
                   {f"R0{i}": v for i, v in zip(range(1, 6), [850_000, 950_000, 1_000_000, 1_050_000, 1_150_000])}),
                "comp_plan.json": PLAN, "config.json": CONFIG}, {
        "kind": "control", "polarity": "noflag",
        "expected": "No high or medium finding: every rep is ramped and in seat; attainment 85-115% (median 100%, "
                    "3 of 5 at quota); quota-to-OTE 4.5x inside the 4-5x mid-market band; credit table pays new and "
                    "expansion only, renewals on the increase, nothing on automatic renewals or step-ups, 90-day "
                    "clawback; bookings spread evenly by month.",
        "derivation": "metrics/quota-to-ote-ratio.md: 4-5x mid-market [^lemkin]; failure-modes/comp-pays-wrong-"
                      "behaviour.md: automatic renewals and step-ups pay nothing [^operator], clawback in a stated "
                      "window [^captivate], no end-of-quarter spike [^larkin]; metrics/quota-attainment.md: median "
                      "and spread [^tunmed].",
        "wiki": [OTE, {"page": "failure-modes/comp-pays-wrong-behaviour.md",
                       "sources": ["operator", "captivate", "larkin"]}, ATT], "gap_p0": None,
        "checks": [{"type": "exit", "op": "eq", "value": 0},
                   {"type": "json", "file": "quota_capacity_summary.json", "path": "findings",
                    "op": "not_contains", "value": '"severity": "high"'},
                   {"type": "json", "file": "quota_capacity_summary.json", "path": "findings",
                    "op": "not_contains", "value": '"severity": "medium"'}]})
    n += 1
    return n
