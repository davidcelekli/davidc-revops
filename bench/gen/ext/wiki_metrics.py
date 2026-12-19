"""Cohort 3: metrics and failure modes the wiki defines, a skill documents an output for, and no other check grades.

Every dataset is a small, dated ledger in the company's own people, accounts, stages, currency and fiscal year. Each is
built so that the wiki's definition and its nearest look-alike (the last call instead of the week-3 call, calendar hours
instead of business hours, a customer who joined in the period, open pipeline over the whole target) give different
numbers. Expected values are computed here from the rows written, by the formula on the wiki page named in the note;
no skill is imported or run. Where a skill documents another definition, the wiki's is keyed and the finding type ends
in one of GAPS, so the pass rate can be read with and without them.

One finding type per wiki page (WIKI): the type counts for that page and no other.
"""
import csv
import datetime as dt
import json
import re
import statistics
from collections import defaultdict
from pathlib import Path

import common as cm

SUB = "x-wm"
TOL = 0.005
SCRIPTS = {"pipeline-forecast": "revops-pipeline-health-forecast/scripts/pipeline_forecast.py",
           "renewals": "revops-renewals/scripts/renewals.py", "deal-desk": "revops-deal-desk/scripts/deal_check.py",
           "data-audit": "revops-crm-data-audit/scripts/data_audit.py",
           "deal-journeys": "revops-stage-conversion/scripts/deal_journeys.py",
           "territories": "revops-territories/scripts/territories.py",
           "dashboards": "revops-dashboards/scripts/build_dashboard.py",
           "claim-check": "revops-board-deck-check/scripts/check_claims.py",
           "onboarding-support": "revops-onboarding-support/scripts/onboarding_support.py"}

WIKI = {  # finding type -> the wiki page whose definition the expected value follows
    "wm_pipeline_coverage": "metrics/pipeline-coverage.md", "wm_required_coverage": "metrics/pipeline-coverage.md",
    "wm_fixed_coverage_rule": "failure-modes/fixed-coverage-rule.md",
    "wm_forecast_accuracy": "metrics/forecast-accuracy.md", "wm_forecast_bias": "failure-modes/forecast-bias.md",
    "wm_commit_slip": "metrics/commit-slip-rate.md",
    "wm_category_conversion": "metrics/forecast-category-conversion.md",
    "wm_close_date_push": "metrics/close-date-push-rate.md", "wm_sales_cycle": "metrics/sales-cycle-length.md",
    "wm_sales_cycle_from_acceptance": "metrics/sales-cycle-length.md", "wm_sales_velocity": "metrics/sales-velocity.md",
    "wm_stage_conversion": "metrics/opportunity-stage-conversion.md",
    "wm_nrr": "metrics/net-revenue-retention.md", "wm_grr": "metrics/gross-revenue-retention.md",
    "wm_logo_churn": "metrics/logo-churn-rate.md", "wm_health_lift": "metrics/health-score-churn-lift.md",
    "wm_health_not_validated": "failure-modes/health-score-not-validated.md",
    "wm_renewal_lead_time": "metrics/renewal-opportunity-lead-time.md",
    "wm_renewal_worked_late": "failure-modes/renewals-worked-late.md",
    "wm_renewal_not_at_close": "failure-modes/renewal-not-created-at-close.md",
    "wm_expansion_owner": "failure-modes/unclear-expansion-ownership.md",
    "wm_net_new_arr": "metrics/net-new-arr.md", "wm_arr_bridge": "metrics/arr-bridge.md",
    "wm_quick_ratio": "metrics/saas-quick-ratio.md", "wm_magic_number": "metrics/magic-number.md",
    "wm_burn_multiple": "metrics/burn-multiple.md", "wm_rule_of_40": "metrics/rule-of-40.md",
    "wm_runway": "metrics/runway.md", "wm_arr_per_employee": "metrics/arr-per-employee.md",
    "wm_ltv_to_cac": "metrics/ltv-to-cac-ratio.md",
    "wm_discount_by_band": "metrics/average-discount-by-band.md",
    "wm_desk_turnaround": "metrics/deal-desk-turnaround-time.md", "wm_contract_cycle": "metrics/contract-cycle-time.md",
    "wm_security_cycle": "metrics/security-review-cycle-time.md",
    "wm_security_late": "failure-modes/security-review-found-late.md",
    "wm_redlines": "failure-modes/redlines-on-every-deal.md", "wm_early_discount": "failure-modes/early-discounting.md",
    "wm_quote_outside_crm": "failure-modes/quotes-outside-the-crm.md",
    "wm_quote_integrity": "metrics/quote-data-integrity.md",
    "wm_nonstandard_count": "metrics/non-standard-deal-share.md",
    "wm_duplicate_rate": "metrics/duplicate-record-rate.md",
    "wm_stage_completeness": "metrics/stage-field-completeness.md",
    "wm_hierarchy_missing": "failure-modes/account-hierarchy-missing.md",
    "wm_automation_failure": "metrics/automation-failure-rate.md",
    "wm_automation_untested": "failure-modes/untested-automation-changes.md",
    "wm_undocumented_field": "failure-modes/undocumented-crm-fields.md",
    "wm_unenforced_stage": "failure-modes/unenforced-stage-requirements.md",
    "wm_activity_stage": "failure-modes/seller-activity-stages.md",
    "wm_status_stage": "failure-modes/stage-and-status-mixed.md",
    "wm_stakeholders": "metrics/stakeholders-per-opportunity.md",
    "wm_early_decision_maker": "metrics/stakeholders-per-opportunity.md",
    "wm_single_threaded": "failure-modes/single-threaded-deals.md",
    "wm_single_threaded_outbound": "failure-modes/single-threaded-deals.md",
    "wm_territory_balance": "metrics/territory-potential-balance.md",
    "wm_unbalanced": "failure-modes/unbalanced-territories.md",
    "wm_idle_rate": "metrics/idle-owned-account-rate.md", "wm_idle_accounts": "failure-modes/idle-owned-accounts.md",
    "wm_segments_predict": "failure-modes/segments-dont-predict-deals.md",
    "wm_deal_profile": "metrics/deal-profile-by-segment.md",
    "wm_usage_as_bookings": "failure-modes/usage-forecast-as-bookings.md",
    "wm_definition_coverage": "metrics/metric-definition-coverage.md",
    "wm_csat": "metrics/customer-satisfaction-score.md",
}
GAPS = {  # finding types where the skill documents a definition other than the wiki's
    "wm_required_coverage": "skill: all bookings of the quarter / week-3 pipeline; wiki: only what that pipeline won",
    "wm_sales_cycle_from_acceptance": "skill: created to close; wiki: acceptance to close",
    "wm_single_threaded_outbound": "skill: any logged activity engages a contact; wiki: attended or replied",
}


def _covered():
    out = defaultdict(list)
    for kind, page in WIKI.items():
        out[page].append(kind)
    return {p: sorted(k) for p, k in sorted(out.items())}


WIKI_COVERED = _covered()


# ------------------------------------------------------------------ oracle: the wiki's formulas, nothing else

def median(xs):
    return statistics.median(xs) if xs else None


def rank_pct(xs, p):
    """The p-th percentile where every common method agrees: callers pass n with (n - 1) * p whole."""
    xs, i = sorted(xs), (len(xs) - 1) * p / 100
    if abs(i - round(i)) > 1e-9:
        raise ValueError("percentile would depend on the method; choose another n")
    return xs[int(round(i))]


def to_go(open_in_period, target, won):
    """metrics/pipeline-coverage.md: open in the period / (target - won); undefined once the target is met."""
    left = target - won
    return open_in_period / left if left > 0 else None


def retention(rows, months):
    """Cohort NRR, GRR and logo churn over `months` (metrics/net- and gross-revenue-retention.md, logo-churn-rate.md).

    rows: (account, month, starting, new, expansion, contraction, churn). Only accounts paying at the start count; a
    customer's loss can't pass its starting revenue. None for every rate when nobody was paying at the start."""
    first, flows = {}, defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for a, m, start, new, exp, con, churn in rows:
        if m == months[0]:
            first[a] = start
        if m in months:
            for i, v in enumerate((new, exp, con, churn)):
                flows[a][i] += v
    base = {a: s for a, s in first.items() if s > 0}
    total = sum(base.values())
    if not total:
        return {"nrr": None, "grr": None, "logo_churn": None, "logos_start": 0, "logos_churned": 0, "start": 0.0}
    end = lost = gone = 0.0
    for a, s in base.items():
        new, exp, con, churn = flows[a]
        left = s + new + exp - con - churn
        end += left
        lost += min(s, con + churn)
        gone += left < 0.005
    return {"nrr": end / total, "grr": (total - lost) / total, "logo_churn": gone / len(base), "start": total,
            "logos_start": len(base), "logos_churned": int(gone)}


def business_hours(a, b, opens=9, closes=17):
    """Hours between two stamps counted Monday to Friday, opens to closes (metrics/deal-desk-turnaround-time.md)."""
    total, day = 0.0, a.date()
    while day <= b.date():
        if day.weekday() < 5:
            lo = max(a, dt.datetime.combine(day, dt.time(opens)))
            hi = min(b, dt.datetime.combine(day, dt.time(closes)))
            total += max(0.0, (hi - lo).total_seconds() / 3600)
        day += dt.timedelta(days=1)
    return total


def lift_table(outcomes):
    """metrics/health-score-churn-lift.md from (band, churned) pairs: lift per band, missed churn, false alarms, AUC."""
    n, churned = len(outcomes), sum(c for _, c in outcomes)
    base = churned / n if n else None
    out = {"base": base, "lift": {}, "missed": sum(1 for b, c in outcomes if c and b == "Green"),
           "false_alarms": sum(1 for b, c in outcomes if not c and b == "Red")}
    for band in ("Green", "Yellow", "Red"):
        mine = [c for b, c in outcomes if b == band]
        if mine and base:
            out["lift"][band] = sum(mine) / len(mine) / base
    order = {"Red": 0, "Yellow": 1, "Green": 2}
    pairs = [(order[b], order[s]) for b, c in outcomes if c for s, d in outcomes if not d]
    out["auc"] = sum(1.0 if a < b else 0.5 if a == b else 0.0 for a, b in pairs) / len(pairs) if pairs else None
    return out


def board(bridge, finance, months=3):
    """The board ratios for the last period of `bridge` (dicts: start, new, expansion, contraction, churn, end)."""
    b, f, prior = bridge[-1], finance[-1], finance[-2]
    net = b["new"] + b["expansion"] - b["contraction"] - b["churn"]
    lost = b["contraction"] + b["churn"]
    year, fin = bridge[-4:], finance[-4:]
    growth = year[-1]["end"] / year[0]["start"] - 1
    margin = sum(x["free_cash_flow"] for x in fin) / sum(x["revenue"] for x in fin)
    return {"net_new": net, "quick": (b["new"] + b["expansion"]) / lost if lost else None,
            "magic": net / prior["sm_expense"], "burn": f["net_burn"] / net if net > 0 else None,
            "rule40": 100 * (growth + margin), "runway": f["cash"] / (f["net_burn"] / months) if f["net_burn"] > 0 else None,
            "per_head": b["end"] / f["headcount"], "logo": 100 * f["customers_churned"] / f["customers_start"],
            "ltv_cac": f["ltv"] / f["cac"]}


def weighted_discount(lines):
    """metrics/average-discount-by-band.md: sum(list x discount) / sum(list), from (list, net) pairs."""
    listed = sum(a for a, _ in lines)
    return 1 - sum(b for _, b in lines) / listed if listed else None


# ------------------------------------------------------------------ writing

class Lane:
    def __init__(self, world, data_dir):
        self.w, self.c = world, world["company"]
        self.slug, self.dir = self.c["slug"], Path(data_dir)
        self.cur, self.fy, self.asof = self.c["home_currency"], self.c["fy_start_month"], cm.day(self.c["as_of"])
        self.jobs, self.checks = [], []
        won = [o["amount"] for o in world["opportunities"] if o["status"] == "won" and o["currency"] == self.cur and o["amount"]]
        self.unit = max(1000.0, float(round(median(won) or 10000.0, -2)))
        self.accounts = [a for a in world["accounts"] if not a.get("duplicate_of")]
        names = {}
        for a in self.accounts:
            names.setdefault(a["name"], a)
        self.names = list(names)
        sellers = [e["name"] for e in world["employees"] if e.get("quota_annual") and not e.get("departure_date")]
        self.people = list(dict.fromkeys(sellers + [e["name"] for e in world["employees"]]))
        # a three-person company still needs four names in the deal desk's rep column
        self.people += [n for n in ("Wrenna Ostqual", "Tavi Brelloux", "Jorrit Nyvane", "Sela Quorrin") if n not in self.people][:max(0, 4 - len(self.people))]
        self.odd = int(cm.sha(self.slug + "/score")[:8], 16) % 2 == 1  # half the companies get the look-alike instead of the plant

    def rng(self, what):
        return cm.stream(self.c["seed"], f"{self.slug}/wiki_metrics/{what}")

    def write(self, skill, run, name, rows, cols=None):
        path = self.dir / skill / SUB / run / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            if name.endswith(".json"):
                fh.write(json.dumps(rows, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
            else:
                cols = cols or list(rows[0])
                out = csv.DictWriter(fh, cols, lineterminator="\n", extrasaction="raise")
                out.writeheader()
                out.writerows(rows)
        return f"{{data}}/{skill}/{SUB}/{run}/{name}"

    def job(self, skill, run, args):
        argv = ["python3", "{skills}/" + SCRIPTS[skill]]
        for k, v in args.items():
            argv += [f"--{k}", str(v)]
        if skill not in ("dashboards", "claim-check"):
            argv += ["--as-of", "{as_of}"]
        self.jobs.append({"skill": skill, "run": f"x-wm-{run}", "phase": 4,
                          "steps": [{"name": "run", "argv": argv + ["--out", "{run}"]}]})

    def add(self, cls, kind, tag, skill, run, file, loc, expect, note, requires=None, hard=False):
        c = {"id": f"{kind[3:].replace('_', '-')}-{run}-{tag}", "skill": skill, "run": f"x-wm-{run}", "class": cls, "finding_type": kind,
             "output_file": file, "locate": loc, "expect": expect, "note": f"{note}; wiki={WIKI[kind]}"
             + (f"; differs from the skill's own rule: {GAPS[kind]}" if kind in GAPS else "")}
        if requires:
            c["requires"] = requires
        if hard:
            c["hard"] = True
        self.checks.append(c)

    def num(self, kind, tag, skill, run, file, loc, value, note, **kw):
        self.add("numeric", kind, tag, skill, run, file, loc, {"value": round(float(value), 6), "rel_tol": TOL}, note, **kw)

    def yes(self, kind, tag, skill, run, file, loc, note, **kw):
        self.add("recall", kind, tag, skill, run, file, loc, {"hit": True}, note, **kw)

    def no(self, kind, tag, skill, run, file, loc, note, requires, **kw):
        self.add("decoy", kind, tag, skill, run, file, loc, {"hit": False}, note, requires=requires, **kw)

    def quarters(self, n):
        """Bounds of the current fiscal quarter and the n before it, newest first: [(label, start, end)]."""
        out, d = [], self.asof
        for _ in range(n + 1):
            q = cm.fiscal_quarter(d, self.fy)
            s, e = cm.fiscal_quarter_bounds(q, self.fy)
            out.append((q, s, e))
            d = s - 1
        return out


def ptr(p, **kw):
    return {"kind": "json_value", "pointer": p, **kw}


def row(field=None, **match):
    out = {"kind": "csv_row", "match": match}
    return {**out, "field": field} if field else out


def find(p, match, field=None):
    out = {"kind": "json_find", "pointer": p, "match": match}
    return {**out, "field": field} if field else out


# ------------------------------------------------------------------ pipeline-forecast: one ledger, five quarters

def forecast(o):
    r, pf = o.rng("forecast"), "pipeline-forecast"
    stages = [s["name"] for s in sorted(o.w["stages"], key=lambda s: s["order"]) if not s["is_closed"] and not s.get("valid_to")][:5]
    segs = sorted({x["segment"] for x in o.w["opportunities"] if x.get("segment")})[:2] or ["Mid-market"]
    reps, qs = o.people[:3], o.quarters(4)
    cur, past = qs[0], qs[:0:-1]  # past: oldest first
    nxt = (cm.fiscal_quarter(cur[2] + 1, o.fy),) + cm.fiscal_quarter_bounds(cm.fiscal_quarter(cur[2] + 1, o.fy), o.fy)
    deals, k = [], 0

    def deal(amount, cat, created, closed, outcome, dates, at_w3=None):
        """dates: [(changed on, close date)], the first one set at creation."""
        nonlocal k
        k += 1
        d = {"id": f"WF{k:03d}", "amount": round(amount, 2), "cat": cat, "created": created, "closed": closed, "outcome": outcome,
             "dates": dates, "owner": reps[k % 3], "segment": segs[k % len(segs)], "account": o.names[k % len(o.names)]}
        until = closed or o.asof
        n = len(stages) if outcome == "won" else r.randint(1, len(stages)) if outcome == "lost" else r.randint(1, len(stages) - 1)
        d["path"] = [(stages[i], created + (until - created) * i // (n + (outcome == "open"))) for i in range(n)]
        deals.append(d)
        return d

    for i, (_, s, e) in enumerate(past):
        nq = qs[len(past) - 1 - i]  # the quarter after this one
        for cat, won, pushed in (("Commit", r.randint(3, 4), 1), ("Best Case", r.randint(1, 3), r.randint(1, 2)), ("Pipeline", r.randint(0, 1), 2)):
            fates = ["won"] * won + ["pushed"] * pushed + ["lost"] * (6 - won - pushed)
            for j, fate in enumerate(fates):
                created, due = s + 15 - r.randint(30, 140), r.randint(s + 22, e - 4)
                amount = o.unit * r.uniform(0.5, 2.2)
                if fate != "pushed":
                    deal(amount, cat, created, due, fate, [(created, due)])
                    continue
                moved, later = due - r.randint(1, 5), r.randint(nq[1] + 22, nq[2] - 4)
                live = nq[0] == cur[0]
                if live:
                    later = max(o.asof, min(later + 20, nq[2]))
                deal(amount, cat, created, None if live else later, "open" if live else ("won" if j == won else "lost"),
                     [(created, due), (moved, later)])
        created = s + 18 + r.randint(1, 6)  # not in the week-3 snapshot, yet won in the quarter
        deal(o.unit * 0.6, "Commit", created, e - 3, "won", [(created, e - 3)])
    _, s, e = cur
    for _ in range(3):
        day = r.randint(s + 1, o.asof - 1)
        created = day - r.randint(40, 120)
        deal(o.unit * r.uniform(0.6, 1.6), "Commit", created, day, "won", [(created, day)])
    for i in range(4):  # due this quarter; the first moved a few days inside its month, the second came forward
        created, due = o.asof - r.randint(40, 90), max(o.asof, e - i)
        first = due + 40 if i == 1 else due
        dates = [(created, first)]
        if i == 0 and cm.ymd(due - 4)[1] == cm.ymd(due)[1]:
            dates = [(created, due - 4), (o.asof - 20, due)]
        if i == 1:
            dates.append((o.asof - 15, due))
        deal(o.unit * r.uniform(0.5, 1.8), ["Commit", "Best Case", "Pipeline", "Pipeline"][i], created, None, "open", dates)
    for i in range(4):  # due next quarter; the last was moved three times
        created, due = o.asof - r.randint(40, 90), nxt[1] + 10 + 15 * i
        dates = [(created, due)]
        if i == 3:
            created = o.asof - 200
            a, b = o.asof - 120, o.asof - 60
            dates = [(created, a), (a - 5, b), (b - 5, o.asof - 10), (o.asof - 12, due)]
        deal(o.unit * r.uniform(0.5, 1.8), "Pipeline", created, None, "open", dates)
    for i in range(2):  # past its date and still open
        created, due = s - 80 - i, s - 6 - 5 * i
        deal(o.unit * 0.7, "Pipeline", created, None, "open", [(created, due)])

    quiet = past[1]  # one rep has a quarter with nothing won: an actual of zero has no percentage error
    for d in deals:
        if d["outcome"] == "won" and quiet[1] <= d["closed"] <= quiet[2] and d["owner"] == reps[2]:
            d["owner"] = reps[0]

    def due_on(d, day):
        return [c for at, c in d["dates"] if at <= day][-1]

    def live(d, day):
        return d["created"] <= day and (d["closed"] is None or d["closed"] > day)

    def category(d, day, start):
        if day == start + 2:
            return "Best Case" if d["cat"] == "Commit" else "Pipeline"
        if day == start + 44:
            return "Commit" if d["outcome"] == "won" and d["cat"] != "Pipeline" else "Pipeline"
        return d["cat"]

    snaps = [{"snapshot_date": cm.iso(day), "opportunity_id": d["id"], "amount": f"{d['amount']:.2f}",
              "stage": [n for n, at in d["path"] if at <= day][-1], "status": "open", "forecast_category": category(d, day, q[1]),
              "close_date": cm.iso(due_on(d, day))}
             for q in past + [cur] for day in (q[1] + 2, q[1] + 15, q[1] + 44) if day < o.asof for d in deals if live(d, day)]
    opps = [{"opportunity_id": d["id"], "account": d["account"], "owner": d["owner"], "segment": d["segment"], "amount": f"{d['amount']:.2f}",
             "stage": {"won": "Closed Won", "lost": "Closed Lost"}.get(d["outcome"], d["path"][-1][0]), "status": d["outcome"],
             "loss_reason": "Price" if d["outcome"] == "lost" else "", "forecast_category": d["cat"], "created_date": cm.iso(d["created"]),
             "close_date": cm.iso(d["closed"] or d["dates"][-1][1]), "original_close_date": cm.iso(d["dates"][0][1]),
             "next_step": "" if d["closed"] else "Pricing call", "last_activity_date": cm.iso(d["closed"] or o.asof - 3), "currency": o.cur}
            for d in deals]
    history = [{"opportunity_id": d["id"], "changed_at": cm.iso(at), "close_date": cm.iso(c)} for d in deals for at, c in d["dates"]]
    path = [{"opportunity_id": d["id"], "stage": n, "entered_date": cm.iso(at)} for d in deals for n, at in d["path"]]

    def won_in(q, who=None):
        return sum(d["amount"] for d in deals if d["outcome"] == "won" and q[1] <= d["closed"] <= q[2] and who in (None, d["owner"]))

    calls, score = [], defaultdict(list)
    for i, q in enumerate(past):
        for j, rep in enumerate(reps):
            actual = round(won_in(q, rep), 2)
            miss = [r.uniform(0.18, 0.38), 0.03 * (-1) ** i, r.uniform(-0.15, 0.15)][j]
            week3 = round(actual * (1 + miss), 2) if actual else round(o.unit * 0.8, 2)
            for at, f in ((q[1] + 19, week3), (q[1] + 58, round((week3 + actual) / 2, 2)), (q[1] + 84, round(actual * 1.01, 2))):
                calls.append({"period": q[0], "owner": rep, "call_date": cm.iso(at), "forecast": f"{f:.2f}", "actual": f"{actual:.2f}"})
            if actual:
                score[rep].append((week3, actual))

    opened = [d for d in deals if d["outcome"] == "open"]
    now = sum(d["amount"] for d in opened if cur[1] <= d["dates"][-1][1] <= cur[2])
    later = sum(d["amount"] for d in opened if nxt[1] <= d["dates"][-1][1] <= nxt[2])
    won = won_in(cur)
    target = round(won + now / r.uniform(1.3, 2.6))
    target_next = round(later / r.uniform(1.4, 3.2))
    required, rates = [], {}
    for cat in ("Commit", "Best Case"):
        rates[cat] = []
    for q in past:
        day = q[1] + 15
        cohort = [d for d in deals if live(d, day) and q[1] <= due_on(d, day) <= q[2]]
        hit = [d for d in cohort if d["outcome"] == "won" and d["closed"] <= q[2]]
        required.append(sum(d["amount"] for d in hit) / sum(d["amount"] for d in cohort))
        for cat in rates:
            mine = [d for d in cohort if d["cat"] == cat]
            rates[cat].append((q, mine, [d for d in mine if d in hit], [d for d in mine if d["outcome"] == "lost" and d["closed"] <= q[2]]))
    own = statistics.mean(required)
    stated = round((1 / own) * (1.0 if o.odd else r.choice((1.8, 2.2))), 1)

    files = {"opportunities": o.write(pf, "ledger", "opportunities.csv", opps), "snapshots": o.write(pf, "ledger", "snapshots.csv", snaps),
             "close-date-history": o.write(pf, "ledger", "close_date_history.csv", history),
             "stage-history": o.write(pf, "ledger", "stage_history.csv", path), "forecast-calls": o.write(pf, "ledger", "forecast_calls.csv", calls)}
    targets = o.write(pf, "ledger", "targets.csv", [{"period": cur[0], "owner": "", "target": target}, {"period": nxt[0], "owner": "", "target": target_next}])
    met = o.write(pf, "ledger", "targets_met.csv", [{"period": cur[0], "owner": "", "target": round(won * 0.8)}, {"period": nxt[0], "owner": "", "target": target_next}])
    base = {"stage_order": stages, "forecast_discipline": True}
    config = o.write(pf, "ledger", "config.json", base)
    accepted = o.write(pf, "ledger", "config_acceptance.json", {**base, "acceptance_stage": stages[1]})
    o.job(pf, "ledger", {**files, "targets": targets, "fiscal-year-start": o.fy, "config": config, "coverage-target": stated})
    o.job(pf, "target-met", {**files, "targets": met, "fiscal-year-start": o.fy, "config": config})
    o.job(pf, "acceptance", {**files, "targets": targets, "fiscal-year-start": o.fy, "config": accepted})
    S = "pipeline_summary.json"

    def n(kind, tag, loc, value, note, run="ledger", file=S, **kw):
        o.num(kind, tag, pf, run, file, loc, value, note, **kw)

    P = "wm_pipeline_coverage"
    n(P, "to-go", ptr("/coverage/current/to_go"), to_go(now, target, won), f"{now:.2f} open in {cur[0]} / ({target} - {won:.2f} won)")
    n(P, "open-in-quarter", ptr("/coverage/current/open_pipeline"), now, "overdue open deals and next quarter's are not due in the quarter")
    n(P, "next", ptr("/coverage/next/to_go"), to_go(later, target_next, 0), f"{later:.2f} open in {nxt[0]} / {target_next}, nothing won yet")
    o.yes(P, "met", pf, "target-met", S, ptr("/coverage/current/target_met", equals=True), "won is past the target, so nothing is left to cover")
    o.yes(P, "met-no-ratio", pf, "target-met", S, ptr("/coverage/current/to_go", equals=None), "zero or less left to sell: no to-go ratio", hard=True)
    n("wm_required_coverage", "required", ptr("/coverage/target_coverage"), 1 / own,
      f"1 / mean share of week-3 pipeline that closed won in its quarter ({', '.join(f'{x:.3f}' for x in required)})")
    F = "wm_fixed_coverage_rule"
    loc = find("/coverage_rule/differs", {"scope": "all"})
    n(F, "stated", ptr("/coverage_rule/rows/0/stated"), stated, "the company's one multiple")
    if o.odd:
        o.no(F, "in-line", pf, "ledger", S, loc, f"rule {stated}x, own history needs {1 / own:.2f}x", ptr("/coverage_rule"))
    else:
        o.yes(F, "padded", pf, "ledger", S, loc, f"rule {stated}x, own history needs {1 / own:.2f}x")

    for j, rep in enumerate(reps):
        pairs = score[rep]
        ape = statistics.mean(abs(a - f) / a for f, a in pairs)
        bias = statistics.mean((f - a) / a for f, a in pairs)
        n("wm_forecast_accuracy", f"accuracy-{j}", find("/accuracy/reps", {"owner": rep}, "/accuracy"), 1 - ape,
          f"week-3 calls against {len(pairs)} results, MAPE {ape:.4f}; the last calls were within 1%")
        n("wm_forecast_accuracy", f"periods-{j}", find("/accuracy/reps", {"owner": rep}, "/periods"), len(pairs), "a quarter with a zero result has no percentage error",
          hard=len(pairs) < 4)
        if j == 0:
            n("wm_forecast_bias", "size", find("/accuracy/reps", {"owner": rep}, "/bias"), bias, "mean (call - actual) / actual at week 3")
            o.yes("wm_forecast_bias", "over", pf, "ledger", S, find("/accuracy/reps", {"owner": rep, "over_optimistic": True}), "over by 18% or more in all four quarters")
        if j == 1:
            o.no("wm_forecast_bias", "even", pf, "ledger", S, find("/accuracy/reps", {"owner": rep, "over_optimistic": True}), "3% over, 3% under, in turn",
                 find("/accuracy/reps", {"owner": rep}))

    C = "wm_commit_slip"
    cohort, hit, lost = ([d for x in rates["Commit"] for d in x[i]] for i in (1, 2, 3))
    note = f"{len(cohort)} deals in commit at week 3, {len(hit)} won in the quarter, {len(lost)} lost, the rest pushed"
    n(C, "deals", ptr("/commit_quality/n"), len(cohort), note)
    n(C, "kept", ptr("/commit_quality/rate"), len(hit) / len(cohort), f"{note}; the slip rate is the complement, {1 - len(hit) / len(cohort):.4f}")
    n(C, "kept-value", ptr("/commit_quality/value_rate"), sum(d["amount"] for d in hit) / sum(d["amount"] for d in cohort), f"{note}; by value")
    n(C, "pushed", ptr("/commit_quality/pushed"), len(cohort) - len(hit) - len(lost), "slipped deals split into pushed and lost")
    n(C, "lost", ptr("/commit_quality/lost"), len(lost), "slipped deals split into pushed and lost")
    for q, mine, hits, _ in rates["Best Case"] + rates["Commit"]:
        cat = mine[0]["cat"]
        tag = f"{cat[:4].strip().lower()}-{q[0].lower()}"
        loc = {"kind": "csv_row", "match": {"quarter": q[0]}, "match_ci": {"category": cat}, "field": "value_rate"}
        n("wm_category_conversion", f"value-{tag}", loc, sum(d["amount"] for d in hits) / sum(d["amount"] for d in mine),
          f"{len(hits)} of {len(mine)} {cat} deals at week 3 of {q[0]} closed won by its end, by value; categories differ on days 3 and 45",
          file="category_conversion.csv")

    def later_period(d):
        a, b = d["dates"][0][1], d["dates"][-1][1]
        return cm.month_key(b) > cm.month_key(a)

    pushed = [d for d in opened if later_period(d)]
    n("wm_close_date_push", "pushed", ptr("/slippage/flagged"), len(pushed), f"{len(pushed)} of {len(opened)} open deals now close in a later month than first set; "
      "one moved a few days, one came forward")
    n("wm_close_date_push", "past-due", ptr("/hygiene/open_past_close"), sum(d["dates"][-1][1] < o.asof for d in opened), "open with a close date before today")
    n("wm_close_date_push", "three-times", ptr("/slippage/repeated"), sum(len(d["dates"]) > 3 for d in opened), "pushes per deal: one deal moved three times")

    window = [d for d in deals if d["closed"] and past[0][1] <= d["closed"] <= past[-1][2]]
    wins = [d for d in window if d["outcome"] == "won"]
    # the wiki counts qualified open deals only: the one stage named "qualified" and every stage after it in the stage order
    named = [s for s in stages if re.search(r"(?<![a-z])qualif", s.lower()) and not re.search(r"(un|dis|pre)\s*qualif", s.lower())]
    cut = stages.index(named[0]) if len(named) == 1 else 0
    qualified = [d for d in opened if d["path"][-1][0] not in stages or stages.index(d["path"][-1][0]) >= cut]
    for tag, seg in [("all", None)] + [(f"seg{i}", x) for i, x in enumerate(segs)]:
        mine, live_now = ([d for d in xs if seg in (None, d["segment"])] for xs in (window, qualified))
        w = [d for d in mine if d["outcome"] == "won"]
        if len(mine) < 10 or not w:
            continue
        cycle, avg = median([d["closed"] - d["created"] for d in w]), statistics.mean(d["amount"] for d in w)
        at = {"segment": seg or "all"}
        n("wm_sales_velocity", tag, find("/velocity", at, "/velocity_per_day"), len(live_now) * len(w) / len(mine) * avg / cycle,
          f"{len(live_now)} qualified open x {len(w)}/{len(mine)} won x {avg:.2f} / {cycle} days; deals closed in the last four full quarters")
        n("wm_sales_cycle", tag, find("/velocity", at, "/cycle_days"), cycle, "median days for won deals; no acceptance stage is named, so the created date starts the clock")
    n("wm_sales_cycle_from_acceptance", "accepted", ptr("/median_won_cycle_days"), median([d["closed"] - d["path"][1][1] for d in wins]),
      f"won deals, from entering {stages[1]}, the acceptance stage named in the config, to close", run="acceptance")

    reached = [sum(len(d["path"]) > i for d in window) for i in range(len(stages))]
    for i, name in enumerate(stages):
        if i + 1 < len(stages):
            n("wm_stage_conversion", f"next-{i}", row("conversion_to_next", stage=name), reached[i + 1] / reached[i],
              f"{reached[i + 1]} of the {reached[i]} closed deals that entered {name} entered {stages[i + 1]}", file="stage_conversion.csv")
        n("wm_stage_conversion", f"won-{i}", row("win_probability", stage=name), len(wins) / reached[i],
          f"{len(wins)} won of the {reached[i]} that entered {name}", file="stage_conversion.csv")


# ------------------------------------------------------------------ renewals: retention, the score test, renewal deals

def clean_movements(o, months):
    """The world's own movements in the home currency, for accounts whose year reads one way: expansion and a later
    partial contraction, or a return from zero, leave the cohort formula open and are left out."""
    by = defaultdict(dict)
    name = {a["id"]: a["name"] for a in o.accounts}
    for m in o.w["arr_movements"]:
        if m["currency"] == o.cur and m["month"] in months and m["account_id"] in name:
            by[m["account_id"]][m["month"]] = m
    rows, kept = [], 0
    for a in sorted(by):
        ms = by[a]
        if sorted(ms) != months or kept >= 70:
            continue
        bal, ok, zero, grown = ms[months[0]]["starting"], True, False, False
        for m in months:
            x = ms[m]
            ok &= abs(x["starting"] - bal) < 0.02 and not (zero and x["new"] + x["expansion"] > 0)
            bal = bal + x["new"] + x["expansion"] - x["contraction"] - x["churn"]
            grown |= x["expansion"] > 0
            ok &= not (grown and x["contraction"] > 0)
            if x["churn"] > 0:
                ok &= abs(bal) < 0.02
                zero = True
        if ok and ms[months[0]]["starting"] > 0:
            kept += 1
            rows += [(name[a], m) + tuple(round(ms[m][k], 2) for k in ("starting", "new", "expansion", "contraction", "churn")) for m in months]
    return rows


def move_rows(rows, currency):
    return [dict(zip(("account", "month", "starting", "new", "expansion", "contraction", "churn"), x), currency=currency, churn_reason="") for x in rows]


def contract(account, cid, start, end, value, currency, **kw):
    return {"account": account, "contract_id": cid, "start": cm.iso(start), "end_date": cm.iso(end), "renewal_date": cm.iso(end), "annual_value": round(value, 2),
            "auto_renew": "no", "notice_days": 30, "currency": currency, "status": "active", "pricing_model": "subscription", **kw}


def retained(o):
    r, sk = o.rng("retention"), "renewals"
    # the skill reads calendar quarters whatever the fiscal year (findings-wiki.md), so the year ends with the last full one
    done = [(f"{y}-Q{n}",) for y, n in ((2025, 4), (2026, 1), (2026, 2), (2026, 3))]
    months = [cm.month_key(cm.add_months(cm.day("2025-10-01"), i)) for i in range(12)]
    rows = clean_movements(o, months)
    u = o.unit
    if len({x[0] for x in rows}) < 12:  # a young or multi-currency book: fill with accounts of our own
        for i in range(14):
            start, act = round(u * r.uniform(0.5, 2), 2), r.choice(["flat", "flat", "grow", "shrink", "churn"])
            at, bal = r.randint(2, 10), start
            for j, m in enumerate(months):
                move = {"new": 0.0, "exp": 0.0, "con": 0.0, "churn": 0.0}
                if j == at and act != "flat":
                    move[{"grow": "exp", "shrink": "con", "churn": "churn"}[act]] = start if act == "churn" else round(start * 0.25, 2)
                rows.append((f"{o.names[-i - 1]} Filler", m, bal, 0.0, move["exp"], move["con"], move["churn"]))
                bal = round(bal + move["exp"] - move["con"] - move["churn"], 2)
    joiner, capped = "Harbour Finch Trading", "Copperline Dairy"
    for name, flows in ((joiner, {3: ("new", 9 * u), 8: ("churn", 9 * u)}), (capped, {1: ("exp", 6 * u), 9: ("churn", 8 * u)})):
        bal = 0.0 if name == joiner else 2 * u
        for j, m in enumerate(months):
            kind, v = flows.get(j, ("", 0.0))
            rows.append((name, m, round(bal, 2)) + tuple(round(v, 2) if kind == x else 0.0 for x in ("new", "exp", "con", "churn")))
            bal += v if kind in ("new", "exp") else -v
    year, last = retention(rows, months), retention(rows, months[9:])
    moves = o.write(sk, "retention", "arr_movements.csv", move_rows(rows, o.cur))
    book = [contract(a, f"WK{i:03d}", o.asof - 300, o.asof + 65 + i, u, o.cur) for i, a in enumerate(sorted({x[0] for x in rows}))]
    con = o.write(sk, "retention", "contracts.csv", book)
    o.job(sk, "retention", {"contracts": con, "arr-movements": moves})
    F = "retention.csv"
    cohort = {"kind": "csv_row", "match": {"grain": "cohort", "period": done[-1][0]}, "regex": {"cohort": f"^before {months[0]}"}}
    quarter = row(grain="quarter", period=done[-1][0])
    why = f"{year['logos_start']} customers paying at the start of {months[0]}, followed 12 months; {joiner} joined and left inside the year"
    for kind, tag, key, col in (("wm_nrr", "nrr", "nrr", "nrr_pct"), ("wm_grr", "grr", "grr", "grr_pct"), ("wm_logo_churn", "logos", "logo_churn", "logo_churn_pct")):
        extra = f"; {capped} grew, then left: its loss is capped at what it paid at the start" if key == "grr" else ""
        if year[key]:
            o.num(kind, f"{tag}-year", sk, "retention", F, {**cohort, "field": col}, round(100 * year[key], 1), why + extra, hard=key == "grr")
        if last[key]:
            o.num(kind, f"{tag}-quarter", sk, "retention", F, {**quarter, "field": col}, round(100 * last[key], 1),
                  f"{last['logos_start']} customers paying at the start of {done[-1][0]}, {last['logos_churned']} gone by its end{extra}")
    # nobody was paying at the start, and a book in two currencies
    newco = [(f"{o.names[i]} Prelaunch", m, 0.0 if j < 2 else u * (i + 1), u * (i + 1) if j == 1 else 0.0, 0.0, 0.0, 0.0) for i in range(3) for j, m in enumerate(months[:3])]
    files = {"contracts": con, "arr-movements": o.write(sk, "first-quarter", "arr_movements.csv", move_rows(newco, o.cur))}
    o.job(sk, "first-quarter", files)
    at = {"grain": "quarter", "period": done[0][0]}
    for kind, col in (("wm_nrr", "nrr_pct"), ("wm_grr", "grr_pct"), ("wm_logo_churn", "logo_churn_pct")):
        o.no(kind, f"zero-start-{col[:3]}", sk, "first-quarter", F, {"kind": "csv_row", "match": at, "regex": {col: r"\d"}},
             "nobody was paying at the start, so there is no rate", row(**at), hard=True)
    other = next((c for c in o.c["currencies"] if c != o.cur), "CHF" if o.cur != "CHF" else "EUR")
    two = move_rows(rows, o.cur)
    for x in two:
        if x["account"] == capped:
            x["currency"] = other
    o.job(sk, "two-currencies", {"contracts": con, "arr-movements": o.write(sk, "two-currencies", "arr_movements.csv", two)})
    for kind, col in (("wm_nrr", "nrr_pct"), ("wm_grr", "grr_pct")):
        o.no(kind, f"mixed-{col[:3]}", sk, "two-currencies", "renewals_summary.json", ptr(f"/retention/latest_quarter/{col[:3]}", regex_value=r"\d"),
             f"{o.cur} and {other} in one file and no rate given: no total can be formed", ptr("/retention"))


def scored(o):
    """Does the health score separate? Monthly movements, and snapshots at a fixed lead and just before the outcome."""
    r, sk, u = o.rng("health"), "renewals", o.unit
    months = [cm.month_key(cm.add_months(cm.day("2025-06-01"), i)) for i in range(18)]
    bad = {"logins_30d": 8, "logins_prev_30d": 100, "seats_used": 10, "seats_purchased": 100, "open_tickets": 6, "nps": 2, "days_late": 50}
    good = {"logins_30d": 104, "logins_prev_30d": 100, "seats_used": 96, "seats_purchased": 100, "open_tickets": 0, "nps": 9, "days_late": 0}
    works = not o.odd
    n_churn, n_stay = r.randint(13, 16), r.randint(30, 36)
    red_churn = n_churn - r.randint(2, 4) if works else round(n_churn * 0.3)
    red_stay = r.randint(2, 4) if works else round(n_stay * 0.3) + 1
    moves, signals, outcomes, book = [], [], [], []
    plan = [("churn", i < red_churn, "") for i in range(n_churn)] + [("stay", i < red_stay, "") for i in range(n_stay)]
    plan += [("churn", False, "Acquired by a larger group")] * 2 + [("young", False, "")]
    for i, (fate, red, reason) in enumerate(plan):
        name, value = o.names[(3 * i + 1) % len(o.names)] + f" {i + 1}", round(u * r.uniform(0.5, 2), 2)
        gone = r.randint(11, 17) if fate == "churn" else 12 if fate == "young" else None
        joined = 7 if fate == "young" else 0
        for j, m in enumerate(months[joined:], joined):
            open_at = value if (gone is None or j <= gone) and not (fate == "young" and j == joined) else 0.0
            x = move_rows([(name, m, open_at, value if fate == "young" and j == joined else 0.0, 0.0, 0.0, value if j == gone else 0.0)], o.cur)[0]
            x["churn_reason"] = reason if j == gone else ""
            moves.append(x)
        outcome = cm.day(months[gone] + "-01") if gone else o.asof
        for lead, sick in ((150, red), (25, not red if fate == "stay" else True)):  # a late look would flatter or hide the score
            signals.append({"account": name, "date": cm.iso(outcome - lead), **(bad if sick else good)})
        if fate != "young" and not reason:
            outcomes.append(("Red" if red else "Green", fate == "churn"))
        book.append(contract(name, f"WH{i:03d}", o.asof - 300, o.asof + 60 + i, value, o.cur, **({"status": "churned"} if gone else {})))
    t = lift_table(outcomes)
    o.job(sk, "health", {"contracts": o.write(sk, "health", "contracts.csv", book), "arr-movements": o.write(sk, "health", "arr_movements.csv", moves),
                         "signals": o.write(sk, "health", "health_signals.csv", signals)})
    S, B, K = "renewals_summary.json", "/health/backtest", "wm_health_lift"
    why = f"{n_churn} churned and {n_stay} stayed, bands held 150 days before; left out: 2 acquired, 1 under four months' tenure; later scores say otherwise"
    for band in ("Red", "Green"):
        o.num(K, f"lift-{band.lower()}", sk, "health", S, ptr(f"{B}/lift/{band}/lift"), round(t["lift"][band], 2), why)
    o.num(K, "missed", sk, "health", S, ptr(f"{B}/missed_churn"), t["missed"], "churned accounts that were green at the snapshot")
    o.num(K, "false-alarms", sk, "health", S, ptr(f"{B}/false_alarms"), t["false_alarms"], "red accounts that stayed")
    o.num(K, "auc", sk, "health", S, ptr(f"{B}/auc"), round(t["auc"], 2), "chance that a churned account scored below one that stayed, ties half")
    V, no_split = "wm_health_not_validated", ptr(f"{B}/status", regex_value="does not separate")
    if works:
        o.no(V, "separates", sk, "health", S, no_split, f"red lift {t['lift']['Red']:.2f}, AUC {t['auc']:.2f}", ptr(f"{B}/status"))
    else:
        o.yes(V, "no-better-than-chance", sk, "health", S, no_split, f"red lift {t['lift']['Red']:.2f}, AUC {t['auc']:.2f}")


def renewal_deals(o):
    r, sk, u = o.rng("renewals"), "renewals", o.unit
    csm, ae = "CSM", "AE"
    book, opps, wants = [], [], []
    seg = "Mid-market"

    def opp(oid, acct, kind, created, close, cid="", role=csm, stage="Open", owner=None):
        opps.append({"opportunity_id": oid, "account": acct, "type": kind, "stage": stage, "created_date": cm.iso(created), "close_date": cm.iso(close),
                     "owner": o.people[0] if owner is None else owner, "owner_role": role, "segment": seg, "contract_id": cid})

    due_soon = [("ok", 121), ("ok", r.randint(125, 145)), ("ok", r.randint(146, 190)), ("late", 119), ("late", r.randint(70, 112)), ("late", r.randint(36, 69)),
                ("self-serve", None), ("far", None)] + [("none", None)] * r.randint(1, 4)
    r.shuffle(due_soon)
    for i, (tag, lead) in enumerate(due_soon):
        acct, cid = f"{o.names[i]} {tag.title()} {i}", f"WR{i:02d}"
        due = o.asof + (240 if tag == "far" else r.randint(20, 35) if tag in ("late",) else r.randint(45, 110))
        extra = {"pricing_model": "self-serve"} if tag == "self-serve" else {}
        book.append(contract(acct, cid, due - 365, due, u, o.cur, **extra))
        if lead:
            opp(f"WRO{i:02d}", acct, "Renewal", due - lead, due + 12, cid)  # the close date is not the due date
        wants.append((tag, acct, lead, due))
    just_won = [("at-close", 0), ("next-day", 1), ("weeks-later", r.randint(15, 50)), ("never", None), ("never", None)]
    r.shuffle(just_won)
    for i, (tag, gap) in enumerate(just_won):
        acct, cid, close = f"{o.names[20 + i]} New {i}", f"WN{i:02d}", o.asof - 60 - 40 * i
        book.append(contract(acct, cid, close, close + 730, u, o.cur))
        opp(f"WNB{i:02d}", acct, "New business", close - 50, close, cid, ae, "Closed Won")
        if gap is not None:
            opp(f"WNR{i:02d}", acct, "Renewal", close + gap, close + 730, cid)
        wants.append((tag, acct, f"WNB{i:02d}", close))
    lanes = [csm, csm, csm, ae, ""]
    r.shuffle(lanes)
    for i, role in enumerate(lanes):
        opp(f"WX{i:02d}", f"{o.names[30 + i]} Growth {i}", "Expansion", o.asof - 30 - i, o.asof + 40, "", role, "Open", o.people[i % 3])
    o.job(sk, "renewal-deals", {"contracts": o.write(sk, "renewal-deals", "contracts.csv", book, list({k: 1 for b in book for k in b})),
                                "opportunities": o.write(sk, "renewal-deals", "opportunities.csv", opps)})
    F = "renewal_opportunities.csv"
    for tag, acct, x, due in wants:
        at, t = {"account": acct}, acct.split()[-1]
        late = {"kind": "csv_row", "match": at, "regex": {"flag": "(?i)late"}}
        none = {"kind": "csv_row", "match": at, "regex": {"flag": "(?i)no renewal opp"}}
        any_row = {"kind": "text", "regex": "account"}
        if tag in ("ok", "late"):
            o.num("wm_renewal_lead_time", f"{tag}-{t}", sk, "renewal-deals", F, row("lead_days", **at), x, "term end less the day the renewal deal was created; the close date is 12 days later")
        if tag == "late":
            o.yes("wm_renewal_worked_late", f"late-{t}", sk, "renewal-deals", F, late, f"created {x} days before the term ends; documented: under 120 is late", hard=x == 119)
        if tag == "ok":
            o.no("wm_renewal_worked_late", f"ok-{t}", sk, "renewal-deals", F, {"kind": "any_of", "of": [late, none]}, f"created {x} days ahead", any_row, hard=x == 121)
        if tag == "none":
            o.yes("wm_renewal_worked_late", f"none-{t}", sk, "renewal-deals", F, none, "term ends within six months and nobody opened a renewal")
        if tag in ("self-serve", "far"):
            o.no("wm_renewal_worked_late", f"{tag}-{t}", sk, "renewal-deals", F, {"kind": "any_of", "of": [late, none]}, {"self-serve": "renews in billing", "far": "due in eight months"}[tag], any_row)
        if tag in ("weeks-later", "never", "at-close", "next-day"):
            p = "/opportunities/not_created_at_close"
            loc = {"kind": "json_contains", "pointer": p, "value": x}
            why = f"won {cm.iso(due)}; renewal deal opened {tag.replace('-', ' ')}"
            if tag in ("weeks-later", "never"):
                o.yes("wm_renewal_not_at_close", f"{tag}-{t}", sk, "renewal-deals", "renewals_summary.json", loc, why)
            else:
                o.no("wm_renewal_not_at_close", f"{tag}-{t}", sk, "renewal-deals", "renewals_summary.json", loc, why, ptr(p), hard=tag == "next-day")
    E = "expansion_ownership.csv"
    any_row = {"kind": "text", "regex": "opportunity_id"}
    o.yes("wm_expansion_owner", "no-role", sk, "renewal-deals", E, row(opportunity_id=f"WX{lanes.index(''):02d}"), "an open expansion deal nobody's role owns")
    o.yes("wm_expansion_owner", "minority", sk, "renewal-deals", E, row(opportunity_id=f"WX{lanes.index(ae):02d}"), "three CSM-owned and one AE-owned in one segment: no one lane")
    o.no("wm_expansion_owner", "majority", sk, "renewal-deals", E, row(opportunity_id=f"WX{lanes.index(csm):02d}"), "owned as most are in the segment", any_row)


# ------------------------------------------------------------------ dashboards: the board ratios

def shown(x, places):
    """A regex for x as printed; both neighbours when x sits on a rounding edge."""
    q, scale = [], 10 ** places
    for v in {round(x * scale - 1e-6), round(x * scale + 1e-6)}:
        whole, _, part = f"{abs(v) / scale:,.{places}f}".partition(".")
        zeros = len(part) - len(part.rstrip("0"))  # 4.20 may be printed 4.2
        part = part[:len(part) - zeros] + ("0?" * zeros)
        q.append(whole.replace(",", ",?") + (rf"\.?{part}" if part.strip("0?") == "" and part else rf"\.{part}" if part else ""))
    return ("[-−]" if x < 0 else "") + "(?:" + "|".join(sorted(q)) + ")"


def boards(o):
    r, sk = o.rng("board"), "dashboards"
    labels = [q[0] for q in o.quarters(9) if q[2] <= o.asof][:8][::-1]
    cases = {"growing": (0.06, 0.02, 1), "shrinking": (0.012, 0.05, 1), "cash-positive": (0.05, 0.015, -1)}
    for case, (gain, loss, sign) in cases.items():
        arr, heads, logos = round(max(1e6, (o.c["arr"] or 300 * o.unit) * 0.6)), max(12, o.c["staff"]), r.randint(90, 400)
        bridge, finance = [], []
        cash = round(arr * r.uniform(0.7, 1.4))
        for i, q in enumerate(labels):
            b = {"period": q, "start": arr, "new": round(arr * gain * r.uniform(0.6, 1.1)), "expansion": round(arr * gain * r.uniform(0.3, 0.6)),
                 "contraction": round(arr * loss * r.uniform(0.2, 0.5)), "churn": round(arr * loss * r.uniform(0.6, 1.1))}
            arr = b["end"] = arr + b["new"] + b["expansion"] - b["contraction"] - b["churn"]
            burn = sign * round(arr * r.uniform(0.01, 0.05))
            cash -= burn
            gone = r.randint(1, max(2, logos // 25))
            finance.append({"period": q, "sm_expense": round(arr * r.uniform(0.03, 0.09)), "net_burn": burn, "gross_margin_pct": r.randint(62, 81),
                            "revenue": round(arr / 4 * r.uniform(0.96, 1.02)), "free_cash_flow": -burn - round(arr * 0.002), "cash": cash, "headcount": heads + 2 * i,
                            "customers_start": logos, "customers_churned": gone, "ltv": round(o.unit * r.uniform(3, 9)), "cac": round(o.unit * r.uniform(0.8, 2.2)),
                            "churn_basis": "" if case == "cash-positive" else "annual customer churn, trailing 12 months"})
            logos += r.randint(2, 9) - gone
            bridge.append(b)
        t = board(bridge, finance)
        broken = [dict(b) for b in bridge]
        if case == "growing":
            broken[-1]["end"] += round(broken[-1]["start"] * 0.07)
        for name, x in (("bridge.csv", bridge), ("finance.csv", finance), ("bridge_drawn.csv", broken)):
            o.write(sk, f"board-{case}", name, x)
        rel = ["bridge.csv", "finance.csv", "bridge_drawn.csv"]  # a spec names its data beside itself
        spec = {"title": f"{o.c['name']}: board numbers", "as_of": o.c["as_of"], "fiscal_year_start_month": o.fy, "source": "finance export", "widgets": [
            {"type": "board_metrics", "id": "ratios", "title": "Efficiency", "data": rel[0], "finance": rel[1], "format": "0,0"},
            {"type": "arr_bridge", "id": "bridge", "title": "ARR bridge", "data": rel[2], "format": "0,0"}]}
        o.job(sk, f"board-{case}", {"spec": o.write(sk, f"board-{case}", "spec.json", spec)})
        F = "dashboard.html"

        def cell(label, value):
            return {"kind": "text", "regex": rf'<th scope="row">{label}[^<]*</th><td>{value}</td>'}

        def says(kind, tag, label, value, note, **kw):
            o.yes(kind, tag, sk, f"board-{case}", F, cell(label, value), note, **kw)

        b, f = bridge[-1], finance[-1]
        says("wm_net_new_arr", "net-new", "Net new ARR", shown(t["net_new"], 0), f"{b['new']} + {b['expansion']} - {b['contraction']} - {b['churn']}")
        says("wm_quick_ratio", "quick", "SaaS quick ratio", shown(t["quick"], 2) + "x?", f"({b['new']} + {b['expansion']}) / ({b['contraction']} + {b['churn']})")
        says("wm_magic_number", "magic", "Magic number", shown(t["magic"], 2) + "x?", f"net new ARR {t['net_new']} / last quarter's S&M {finance[-2]['sm_expense']}, not this quarter's {f['sm_expense']}")
        if t["burn"] is None:
            says("wm_burn_multiple", "undefined", "Burn multiple", "[^<]*[Nn]ot defined[^<]*", f"net new ARR is {t['net_new']}: not defined at zero or below", hard=True)
        elif f["net_burn"] > 0:
            says("wm_burn_multiple", "burn", "Burn multiple", shown(t["burn"], 2) + "x?", f"net burn {f['net_burn']} / net new ARR {t['net_new']}")
        says("wm_rule_of_40", "rule", "Rule of 40", shown(t["rule40"], 1) + "%", "ARR growth over four quarters + free cash flow margin over the same four")
        if t["runway"] is not None:
            says("wm_runway", "runway", "Runway", shown(t["runway"], 1) + " months", f"cash {f['cash']} / ({f['net_burn']} / 3 months)")
        else:
            o.no("wm_runway", "no-burn", sk, f"board-{case}", F, cell("Runway", r"[-−]?\d[^<]*months"), "cash went up, so there is no burn to divide by", cell("Net new ARR", "[^<]+"), hard=True)
        says("wm_arr_per_employee", "per-head", "ARR per employee", shown(t["per_head"], 0), f"{b['end']} / {f['headcount']} at the quarter's end")
        ratio = f"(?:{shown(t['ltv_cac'], 1)}|{shown(t['ltv_cac'], 2)})"
        if f["churn_basis"]:
            says("wm_ltv_to_cac", "ltv-cac", "LTV:CAC", ratio + "x?", f"{f['ltv']} / {f['cac']}")
        else:
            o.no("wm_ltv_to_cac", "no-basis", sk, f"board-{case}", F, cell("LTV:CAC", r"\d[^<]*"), "the lifetime value names no churn it rests on, so the ratio is not given", cell("LTV:CAC", "[^<]+"))
        says("wm_logo_churn", "board-logos", "Logo churn rate", shown(t["logo"], 1) + "%", f"{f['customers_churned']} of {f['customers_start']} customers at the start")
        warn = {"kind": "text", "regex": r"[Dd]oes(?:n't|n&#x27;t|n’t| not) reconcile by"}
        if case == "growing":
            o.yes("wm_arr_bridge", "gap", sk, "board-growing", F, warn, f"start plus movements misses the stated end by {broken[-1]['end'] - bridge[-1]['end']}")
        else:
            o.no("wm_arr_bridge", "foots", sk, f"board-{case}", F, warn, "start plus movements equals the end in every quarter", {"kind": "text", "regex": "ARR bridge"})


# ------------------------------------------------------------------ deal desk: discount bands, clocks, quotes

def desk(o):
    r, sk = o.rng("desk"), "deal-desk"
    q = next(x for x in o.quarters(3) if x[2] < o.asof)
    edges = [round(o.unit, -2), round(4 * o.unit, -2)]
    segs = ["Mid-market", "Enterprise"]
    terms = dict(zip(r.sample(range(30), r.randint(3, 8)), ["opt_out", "mfn", "free_months:2", "roadmap", "mfn;opt_out", "opt_out", "mfn", "roadmap"]))
    deals = []
    for i in range(33):
        band = i % 3
        listed = round(o.unit * [r.uniform(0.2, 0.9), r.uniform(1.2, 3.6), r.uniform(4.5, 12)][band], 0)
        pct = [r.randint(0, 8), r.randint(5, 18), r.randint(15, 32)][band]
        status = "lost" if i in (30, 31) else "won"
        if i == 32:
            pct, listed = 100, 3 * o.unit  # a trial credit: reported apart
        if status == "lost":
            pct = 45
        deals.append({"id": f"WD{i:02d}", "seg": segs[i // 3 % 2], "list": listed, "net": round(listed * (1 - pct / 100), 2), "pct": pct, "status": status, "band": band,
                      "close": r.randint(q[1] + 3, q[2] - 1), "terms": terms.get(i, "")})
    rows = [{"deal_id": d["id"], "account": o.names[i % len(o.names)], "rep": o.people[i % 4], "segment": d["seg"], "status": d["status"], "close_date": cm.iso(d["close"]),
             "product": "Platform", "quantity": 1, "list_price": d["list"], "net_price": d["net"], "discount_pct": d["pct"], "term_months": 12, "payment_terms": "Net 30",
             "nonstandard_terms": d["terms"], "approver_role": "CFO", "discount_reason": "volume", "requested_at": cm.iso(d["close"] - 9), "approved_at": cm.iso(d["close"] - 8),
             "currency": o.cur} for i, d in enumerate(deals)]
    won = [d for d in deals if d["status"] == "won" and d["pct"] < 100]
    ids = [d["id"] for d in won]
    r.shuffle(ids)  # which deals carry the plants differs per company
    events, close = [], {d["id"]: d["close"] for d in deals}

    def event(d, name, at, stage):
        events.append({"deal_id": d, "event": name, "date": cm.iso(at), "stage": stage, "segment": ""})

    cycle = r.sample(range(6, 60), 11)
    for d, n in zip(ids[:11], cycle):  # two sends: the first starts the clock
        event(d, "Contract sent", close[d] - n, "Contract")
        if n > 12:
            event(d, "Contract sent", close[d] - 4, "Contract")
        event(d, "Signed", close[d], "Closed Won")
    event(ids[11], "Signed", close[ids[11]] - 5, "Contract")  # signed before anything was sent: no cycle
    event(ids[11], "Contract sent", close[ids[11]] - 2, "Contract")
    rounds = {ids[i]: r.randint(1, 4) for i in r.sample(range(11), r.randint(2, 6))}
    for d, n in rounds.items():
        for k in range(n):
            event(d, "Redline round", close[d] - 1 - k, "Contract")
    security, late, asked_late = r.sample(range(8, 50), 11), set(), r.sample(range(11), r.randint(2, 5))
    for i, (d, n) in enumerate(zip(ids[12:23], security)):
        is_late = i in asked_late
        asked = close[d] - (12 if is_late else 60 + i)
        event(d, "Security review requested", asked, "Contract" if is_late else "Discovery")
        event(d, "Security review completed", asked + n, "Contract" if is_late else "Evaluation")
        if is_late:
            late.add(d)
    quotes, orphan = [], r.randint(1, 4)
    no_quote = [ids[i] for i in sorted(r.sample([5, 16, 25, 26, 27, 28], r.randint(2, 5)))]
    early = [ids[i] for i in sorted(r.sample([1, 9, 14, 20, 21, 22, 23], r.randint(2, 5)))]
    for i, d in enumerate(ids + ["WD32"]):
        if d in no_quote:
            continue
        x = next(y for y in deals if y["id"] == d)
        trail = [("Discovery", 0 if d not in early else max(3, x["pct"] - 2)), ("Negotiation", x["pct"])]
        for j, (stage, pct) in enumerate(trail):
            quotes.append({"quote_id": f"WQ{i:02d}{j}", "deal_id": d, "stage": stage, "created": cm.iso(close[d] - 40 + 25 * j), "discount_pct": pct,
                           "quote_total": x["net"], "currency": o.cur, "primary": "yes" if j else ""})
    for j in range(orphan):
        quotes.append({"quote_id": f"WQX{j}", "deal_id": "", "stage": "Negotiation", "created": cm.iso(q[1] + 9 + j), "discount_pct": 5, "quote_total": round(o.unit), "currency": o.cur, "primary": ""})
    orders, off = [], {ids[2], ids[10]}
    for d in [ids[2], ids[3], ids[10], ids[11], ids[18]]:
        net = next(y for y in deals if y["id"] == d)["net"]
        orders.append({"deal_id": d, "order_total": round(net * (1.04 if d in off else 1.002), 2), "currency": o.cur, "page": 1, "source_field": "tcv", "confidence": "high", "flags": "", "document": f"{d}.pdf"})
    asks, hours, calendar = [], [], []
    monday = q[1] + 14 + (-(q[1] + 14) + 4) % 7  # day 4 of the epoch was a Monday
    for i in range(11):
        a = dt.datetime.combine(cm.D0 + dt.timedelta(days=monday + 7 * (i // 3) + [0, 3, 4][i % 3]), dt.time([10, 15, 16][i % 3], [0, 30, 15][i % 3]))
        b = a + dt.timedelta(hours=r.randint(*[(1, 14), (17, 44), (60, 90)][i % 3]), minutes=7 * i)
        hours.append(business_hours(a, b))
        calendar.append((b - a).total_seconds() / 3600)
        asks.append({"request_id": f"WA{i:02d}", "deal_id": ids[i], "level": "Manager", "requested_at": a.isoformat(sep=" ", timespec="minutes"),
                     "decided_at": b.isoformat(sep=" ", timespec="minutes"), "decision": "approved", "request_type": "discount"})
    policy = {"tiers": [{"max_discount": 20, "approver": "Manager"}, {"max_discount": 100, "approver": "CFO"}], "fiscal_year_start_month": o.fy, "size_bands": edges}
    W = lambda n, x: o.write(sk, "desk", n, x)  # noqa: E731
    book = [{"product": "Platform", "list_price": "", "currency": o.cur}]
    o.job(sk, "desk", {"deals": W("deals.csv", rows), "price-book": W("price_book.csv", book), "deal-events": W("deal_events.csv", events), "quotes": W("quotes.csv", quotes), "orders": W("signed_orders.csv", orders),
                       "approval-requests": W("approval_requests.csv", asks), "discount-bands": None, "policy": W("policy.json", policy)})
    o.jobs[-1]["steps"][0]["argv"].remove("None")
    S = "deal_desk_summary.json"

    def n(kind, tag, file, loc, value, note, **kw):
        o.num(kind, tag, sk, "desk", file, loc, value, note, **kw)

    bands = [("size", b, [d for d in won if d["band"] == b], {"dimension": "deal_size"}, [r"^under ", r"^[\d.]+\D?-", r"\+$"][b]) for b in range(3)]
    bands += [("segment", j, [d for d in won if d["seg"] == g], {"dimension": "segment"}, f"^{g}$") for j, g in enumerate(segs)]
    for cut, j, mine, at, pattern in bands:
        loc = {"kind": "csv_row", "match": at, "regex": {"band": pattern}}
        why = f"{len(mine)} won deals; simple mean {statistics.mean(d['pct'] for d in mine):.2f}%; two lost deals at 45% and a 100% trial credit left out"
        n("wm_discount_by_band", f"{cut}-{j}", "discount_by_band.csv", {**loc, "field": "weighted_discount"}, round(100 * weighted_discount([(d["list"], d["net"]) for d in mine]), 1), f"value-weighted: {why}")
        n("wm_discount_by_band", f"{cut}-{j}-median", "discount_by_band.csv", {**loc, "field": "median_discount"}, round(median([d["pct"] for d in mine]), 1), f"median: {why}")
    T = "/approval_turnaround/by_level/Manager"
    note = f"business hours, 9 to 17 on weekdays; calendar median {median(calendar):.1f}"
    n("wm_desk_turnaround", "median", S, ptr(f"{T}/median"), round(median(hours), 1), note)
    n("wm_desk_turnaround", "p90", S, ptr(f"{T}/p90"), round(rank_pct(hours, 90), 1), note)
    n("wm_contract_cycle", "median", S, ptr("/procurement/contract/cycle_days/all/median"), median(cycle), "11 contracts, first send to signature; a resend does not restart the clock")
    n("wm_contract_cycle", "p80", S, ptr("/procurement/contract/cycle_days/all/p80"), rank_pct(cycle, 80), "11 contracts; one signed before it was sent has no cycle")
    n("wm_security_cycle", "median", S, ptr("/procurement/security_review/cycle_days/all/median"), median(security), "11 reviews, request to completion")
    n("wm_security_cycle", "p80", S, ptr("/procurement/security_review/cycle_days/all/p80"), rank_pct(security, 80), "11 reviews, request to completion")
    n("wm_security_late", "finds", S, ptr("/procurement/security_review/late_rate/k"), len(late), f"{len(late)} of 11 reviews were first asked for at the contract stage")
    for i, d in enumerate(ids[12:23]):
        loc = {"kind": "csv_row", "match": {"deal_id": d}, "regex": {"security_review_late": "(?i)^(yes|true)$"}}
        if d in late:
            o.yes("wm_security_late", f"late-{d}", sk, "desk", "procurement_deals.csv", loc, "asked for at the contract stage, 12 days before close")
        elif sum(x not in late for x in ids[12:12 + i]) < max(2, len(late)):
            o.no("wm_security_late", f"early-{d}", sk, "desk", "procurement_deals.csv", loc, "asked for at discovery, two months before close", row(deal_id=d))
    n("wm_redlines", "deals", S, ptr("/procurement/contract/share_with_redlines/k"), len(rounds), f"{len(rounds)} of the 12 contracts sent had a redline round")
    n("wm_redlines", "of", S, ptr("/procurement/contract/share_with_redlines/n"), 12, "the base is the contracts sent, not all won deals")
    for d in [*sorted(rounds)[:2], next(x for x in ids[:11] if x not in rounds)]:
        n("wm_redlines", f"rounds-{d}", "procurement_deals.csv", row("redline_rounds", deal_id=d), rounds.get(d, 0), "redline rounds on one contract")
    E = "early_discounts.csv"
    for d in early:
        o.yes("wm_early_discount", f"early-{d}", sk, "desk", E, {"kind": "csv_row", "match": {"deal_id": d}, "regex": {"early": "(?i)^(yes|true)$"}}, "first discounted quote at discovery")
    for d in [ids[4], ids[13], *[x for x in ids[20:24] if x not in early]]:
        o.no("wm_early_discount", f"later-{d}", sk, "desk", E, {"kind": "csv_row", "match": {"deal_id": d}, "regex": {"early": "(?i)^(yes|true)$"}},
             "quoted at list at discovery, discounted at negotiation", {"kind": "text", "regex": "deal_id"})
    Q, qrow = "quote_checks.csv", {"kind": "text", "regex": "deal_id"}
    n("wm_quote_outside_crm", "won-without", S, ptr("/quote_integrity/won_without_quote_rate/k"), len(no_quote), f"won deals with no quote in the CRM: {', '.join(no_quote)}")
    for d in no_quote:
        o.yes("wm_quote_outside_crm", f"none-{d}", sk, "desk", Q, {"kind": "csv_row", "match": {"deal_id": d}, "regex": {"check": "no CRM quote"}}, "won with no quote in the CRM")
    for i in (6, 7, 8):
        o.no("wm_quote_outside_crm", f"has-{i}", sk, "desk", Q, {"kind": "csv_row", "match": {"deal_id": ids[i]}, "regex": {"check": "no CRM quote"}}, "two quotes are on this deal", qrow)
    for j in range(orphan):
        o.yes("wm_quote_integrity", f"orphan-{j}", sk, "desk", Q, {"kind": "csv_row", "match": {"quote_id": f"WQX{j}"}, "regex": {"check": "no opportunity"}}, "a quote linked to no opportunity")
    for d in [x["deal_id"] for x in orders]:
        loc, ratio = {"kind": "csv_row", "match": {"deal_id": d}, "regex": {"check": "(?i)mismatch"}}, "4%" if d in off else "0.2%"
        if d in off:
            o.yes("wm_quote_integrity", f"order-{d}", sk, "desk", Q, loc, f"the signed order is {ratio} over the primary quote")
        else:
            o.no("wm_quote_integrity", f"order-{d}", sk, "desk", Q, loc, f"the signed order is {ratio} off: rounding", qrow)
    n("wm_nonstandard_count", "count", S, ptr("/rule_counts/non_standard_terms"), len([d for d in won if d["terms"]]),
      "won deals with a custom term: one of the three grounds on the page, as a count, not the share")


# ------------------------------------------------------------------ CRM set-up and records

def crm(o):
    r, sk = o.rng("crm"), "data-audit"
    asof, base = o.asof, [a for a in o.accounts if a.get("domain")][:40]
    old = cm.iso(asof - 400)
    accounts = [{"account_id": f"WC{i:02d}", "account_name": a["name"], "website": a["domain"], "parent_id": "", "owner": o.people[i % 3], "country": a.get("country") or "US",
                 "created_date": old} for i, a in enumerate(base)]
    seen = {}
    for a in accounts:  # one account per domain to start with
        seen.setdefault(a["website"], a)
    accounts = list(seen.values())
    n0 = len(accounts)

    def copy(i, aid, **kw):
        accounts.append({**accounts[i], "account_id": aid, **kw})

    copy(0, "WC90", account_name=accounts[0]["account_name"] + " Ltd")
    copy(1, "WC91", account_name=accounts[1]["account_name"].upper())
    copy(1, "WC92", created_date=cm.iso(asof - 9))  # a group of three is two surplus copies
    copy(2, "WC93", parent_id=accounts[2]["account_id"], country="SG", account_name=accounts[2]["account_name"] + " Singapore")  # a linked child is no duplicate
    copy(3, "WC94", country="BR", account_name=accounts[3]["account_name"] + " Brasil")  # same domain, another country, no parent
    surplus = 3 + r.randint(0, 5)
    for j in range(surplus - 3):
        copy(5 + j, f"WC8{j}", account_name=accounts[5 + j]["account_name"] + " Inc")
    contacts = [{"contact_id": f"WP{i:02d}", "first_name": f, "last_name": last, "email": f"{f}.{last}{i}@{accounts[i % n0]['website']}".lower(),
                 "account_id": accounts[i % n0]["account_id"], "owner": o.people[i % 3], "last_activity_date": cm.iso(asof - 20), "created_date": old}
                for i, (f, last) in enumerate((cm.FIRST[j % len(cm.FIRST)], f"Wren{cm.FIRST[(j * 7) % len(cm.FIRST)].lower()}") for j in range(50))]
    twins = [4, 9, 9, 15] + r.sample(range(20, 45), r.randint(0, 5))
    for j, i in enumerate(twins):
        contacts.append({**contacts[i], "contact_id": f"WP9{j}", "created_date": cm.iso(asof - 8) if j == 3 else old})
    fresh = r.randint(0, 3)
    for c in contacts[46:46 + fresh]:
        c["created_date"] = cm.iso(asof - 12)
    stages = [("Discovery", 10, "close_date"), ("Demo Scheduled", 25, "close_date;competitor"), ("On Hold", 30, ""), ("Evaluation", 55, "close_date;competitor"), ("Contract", 80, "close_date;competitor")]
    st = [{"stage": s, "order": i + 1, "probability": p, "is_closed": "false", "is_won": "false", "required_fields": f} for i, (s, p, f) in enumerate(stages)]
    st += [{"stage": s, "order": 6 + i, "probability": 100 * (1 - i), "is_closed": "true", "is_won": str(i == 0).lower(), "required_fields": ""} for i, s in enumerate(("Closed Won", "Closed Lost"))]
    shown_only, blocked = ("Contract", "Demo Scheduled") if o.odd else ("Demo Scheduled", "Contract")
    a7, a11, a9 = r.randrange(7), r.randrange(11), r.choice([0, 1, 3, 4, 5, 6, 7, 8])
    reqs = [{"stage": s, "required_fields": f, "exit_criteria": "" if s == "On Hold" else "Buyer confirmed in writing",
             "control": {shown_only: "guidance", "On Hold": ""}.get(s, "hard block")} for s, _, f in stages]
    opps, roles, full, thin = [], [], defaultdict(lambda: [0, 0]), []
    for i in range(50):
        s = stages[[0, 1, 3, 4, 1][i % 5]]
        d = {"opportunity_id": f"WO{i:02d}", "opportunity_name": f"{accounts[i % n0]['account_name']} {i}", "account_id": accounts[i % n0]["account_id"], "owner": o.people[i % 3], "stage": s[0],
             "amount": round(o.unit * r.uniform(0.5, 2), 2), "close_date": cm.iso(asof + 20 + i), "created_date": cm.iso(asof - 50), "last_activity_date": cm.iso(asof - 4), "last_modified_date": cm.iso(asof - 4),
             "stage_entered_date": cm.iso(asof - 10), "next_step": "Security call booked", "next_step_date": cm.iso(asof + 5), "is_closed": "false", "is_won": "false", "probability": s[1], "push_count": 0,
             "loss_reason": "", "competitor": r.choice(["Norvane", "Tessaly", "None found yet"]) if "competitor" in s[2] else ""}
        if "competitor" in s[2] and i % 7 == a7:
            d["competitor"] = r.choice(["TBD", "n/a", "-"])
        elif i % 11 == a11:
            d["close_date"] = ""
        bad = d["close_date"] == "" or d["competitor"] in ("TBD", "n/a", "-")
        full[s[0]][0] += 1
        full[s[0]][1] += not bad
        opps.append(d)
        n = 1 if i % 9 == a9 else 2 + i % 2
        for j in range(n):
            roles.append({"opportunity_id": d["opportunity_id"], "contact_id": contacts[(i + j * 13) % 50]["contact_id"], "role": ["Champion", "Economic Buyer", "User"][j]})
    users = [{"user_id": f"WU{i}", "name": p, "active": "true", "role": "AE"} for i, p in enumerate(o.people[:3])]
    k = r.randrange(4)  # which automation was changed carelessly
    names = ["Route inbound leads", "Stamp close month", "Sync invoices", "Nightly owner check"]
    names = names[k:] + names[:k]
    flows = [(names[0], r.randint(25, 60), r.randint(3, 12), 3, "yes", "CHG-118"), (names[1], r.randint(60, 95), 0, 0, "yes", "CHG-121"),
             (names[2], r.randint(15, 40), r.randint(2, 9), 0, "no", ""), (names[3], r.randint(10, 20), 0, 6, "", "TBD")]
    autos, runs = [], []
    for i, (name, ok, bad, stopped, tested, record) in enumerate(flows):
        autos.append({"name": name, "object": "opportunity", "type": "flow", "active": "true", "last_modified": cm.iso(asof - 20 - i), "modified_by": o.people[0], "owner": o.people[0], "tested": tested, "change_record": record})
        for k, status in enumerate(["Success"] * ok + ["Failed"] * bad + ["Skipped"] * stopped):
            runs.append({"automation": name, "run_at": cm.iso(asof - (k * 5) % 100 - 10), "status": status})
    fields = [{"object": "opportunity", "field": f, "label": lab, "type": "text", "required": "false", "created_date": old, "fill_rate": 0.9, "owner": "RevOps", "source_system": "CRM", "definition": d}
              for f, lab, d in (("amount", "Amount", "First-year value before tax, in the deal's currency."), ("competitor", "Competitor", ""), ("legacy_score", "Fit score", "TBD"),
                                ("partner_tier", "Partner tier", "The partner's level in the programme on the day the deal was made."))]
    W = lambda n, x: o.write(sk, "crm", n, x)  # noqa: E731
    o.job(sk, "crm", {"opportunities": W("opportunities.csv", opps), "accounts": W("accounts.csv", accounts), "contacts": W("contacts.csv", contacts), "stages": W("stages.csv", st),
                      "stage-requirements": W("stage_requirements.csv", reqs), "contact-roles": W("contact_roles.csv", roles), "users": W("users.csv", users), "automations": W("automations.csv", autos),
                      "automation-runs": W("automation_runs.csv", runs), "fields": W("fields.csv", fields)})
    S, I, D = "audit_summary.json", "issues.csv", "wm_duplicate_rate"
    n = lambda kind, tag, loc, v, note, **kw: o.num(kind, tag, sk, "crm", S, loc, v, note, **kw)  # noqa: E731
    n(D, "accounts", ptr("/duplicate_rates/account/rate"), surplus / len(accounts), f"{surplus} surplus copies in {len(accounts)} accounts; a linked child on the same domain is no duplicate")
    n(D, "account-surplus", ptr("/duplicate_rates/account/surplus"), surplus, "a pair and a group of three, less one survivor each")
    n(D, "contacts", ptr("/duplicate_rates/contact/rate"), len(twins) / len(contacts), f"{len(twins)} surplus copies in {len(contacts)} contacts, matched on email")
    n(D, "new-contacts", ptr("/duplicate_rates/contact/new_rate"), 1 / (1 + fresh), f"1 of the {1 + fresh} contacts created in the last month is a copy", hard=True)
    for s, (deals, whole) in sorted(full.items()):
        n("wm_stage_completeness", s.split()[0].lower(), find("/stage_completeness", {"stage": s}, "/share"), whole / deals, f"{whole} of {deals} open deals have every required field; TBD, n/a and - count as blank")

    def issue(check, rec, kind, tag, hit, note, detail=None, **kw):
        loc = {"kind": "csv_row", "match": {"check": check, "record_id": rec}, **({"regex": {"detail": detail}} if detail else {})}
        if hit:
            o.yes(kind, tag, sk, "crm", I, loc, note, **kw)
        else:
            o.no(kind, tag, sk, "crm", I, loc, note, {"kind": "text", "regex": "record_id"}, **kw)

    issue("account_hierarchy", "WC94", "wm_hierarchy_missing", "unlinked", True, "same domain, another country, no parent")
    issue("account_hierarchy", "WC93", "wm_hierarchy_missing", "linked", False, "its parent is filled in")
    for d in opps:
        late, few = d["stage"] in ("Evaluation", "Contract"), sum(x["opportunity_id"] == d["opportunity_id"] for x in roles) < 2
        if few:
            issue("single_threaded", d["opportunity_id"], "wm_single_threaded", d["opportunity_id"].lower(), late, "one contact on a late-stage deal" if late else "one contact, but an early stage")
    issue("single_threaded", "WO02", "wm_single_threaded", "wo02", False, "a late-stage deal with two contacts")
    A = "/automation_health"
    for i, (name, ok, bad, _, _, _) in enumerate(flows):
        n("wm_automation_failure", f"flow-{i}", find(f"{A}/automations", {"automation": name}, "/failure_rate"), round(bad / (ok + bad), 4), f"{bad} errors in {ok + bad} runs; runs skipped by a condition are left out")
    total = [sum(f[1] for f in flows), sum(f[2] for f in flows)]
    n("wm_automation_failure", "overall", ptr(f"{A}/failure_rate"), round(total[1] / sum(total), 4), f"{total[1]} errors in {sum(total)} runs")
    for name, hit, note in ((names[2], True, "changed 22 days ago, marked untested, no change record"), (names[3], True, "changed 23 days ago; the change record says TBD"),
                            (names[0], False, "tested, with a change record")):
        issue("untested_automation_change", name, "wm_automation_untested", name.split()[0].lower(), hit, note)
    issue("untested_automation_change", names[1], "wm_automation_untested", "never-failed", False, "tested, with a change record")
    for f, hit, note in (("amount", False, "defined"), ("competitor", True, "no written meaning"), ("legacy_score", True, "the definition says TBD"), ("partner_tier", False, "defined")):
        issue("undocumented_field", f"opportunity.{f}", "wm_undocumented_field", f, hit, note)
    R, G = "stage_requirements", "stage_design"
    issue(R, shown_only, "wm_unenforced_stage", "guidance", True, "required on paper, only shown as guidance", "(?i)not enforced")
    issue(R, "On Hold", "wm_unenforced_stage", "none", True, "no required fields and no exit criteria", "(?i)no required fields or exit criteria")
    issue(R, blocked, "wm_unenforced_stage", "blocked", False, "the CRM blocks the move until they are filled")
    issue(G, "Demo Scheduled", "wm_activity_stage", "demo", True, "named for what the seller did", "(?i)activity")
    issue(G, "Evaluation", "wm_activity_stage", "evaluation", False, "named for where the buyer is", "(?i)activity")
    issue(R, "On Hold", "wm_status_stage", "hold", True, "a status, not a step", "(?i)named as a status")
    issue(R, "Evaluation", "wm_status_stage", "evaluation", False, "a step", "(?i)named as a status")


# ------------------------------------------------------------------ who is engaged on each deal

def threads(o):
    r, sk = o.rng("threads"), "deal-journeys"
    stages = ["Discovery", "Evaluation", "Proposal", "Contract"]
    opps, path, roles, acts, want = [], [], [], [], []
    # (people who replied or met, decision-maker among them, from which stage, stages reached, outbound-only extra)
    plans = [(1, False, 0, 4, 0), (1, False, 0, 3, 0), (3, True, 0, 4, 0), (3, False, 0, 4, 0), (4, True, 2, 4, 0), (2, True, 0, 3, 0), (1, False, 0, 2, 0), (1, True, 0, 1, 0),
             (1, True, 0, 4, 2), (2, True, 1, 3, 0), (3, True, 2, 3, 0), (2, True, 0, 4, 1)]
    plans = [(r.randint(3, 6) if n >= 3 else n, *rest) for n, *rest in plans]
    r.shuffle(plans)
    for i, (n, dm, frm, reach, cold) in enumerate(plans):
        oid, acct, start = f"WT{i:02d}", o.accounts[i]["id"], o.asof - 100 - i
        enter = [start + 22 * j for j in range(reach)]
        opps.append({"opportunity_id": oid, "account_id": acct, "type": "New business", "segment": "Mid-market", "owner": o.people[i % 3], "amount": round(o.unit, 2), "created_date": cm.iso(start),
                     "close_date": cm.iso(o.asof + 25), "stage": stages[reach - 1], "status": "open"})
        path += [{"opportunity_id": oid, "stage": s, "entered_date": cm.iso(d)} for s, d in zip(stages, enter)]
        for j in range(n + cold):
            cid, role = f"{oid}-{j}", "Economic Buyer" if dm and j == 0 else ["Champion", "Technical Evaluator", "User", "Procurement"][j % 4]
            roles.append({"opportunity_id": oid, "contact_id": cid, "role": role})
            first = enter[frm] + 2 if dm and j == 0 else start + 3 + j
            if j < n:
                for d, kind, way in ((first, "email", "inbound"), (first + 5, "meeting", "inbound")):
                    acts.append({"opportunity_id": oid, "account_id": acct, "date": cm.iso(d), "type": kind, "direction": way, "contact_id": cid})
            else:
                acts.append({"opportunity_id": oid, "account_id": acct, "date": cm.iso(first), "type": "email", "direction": "outbound", "contact_id": cid})
        roles.append({"opportunity_id": oid, "contact_id": f"{oid}-silent", "role": "User"})  # listed, never engaged
        want.append((oid, n, dm, frm, reach, cold))
    W = lambda n, x: o.write(sk, "threads", n, x)  # noqa: E731
    o.job(sk, "threads", {"opportunities": W("opportunities.csv", opps), "stage-history": W("stage_history.csv", path), "activities": W("activities.csv", acts), "contact-roles": W("contact_roles.csv", roles),
                          "config": W("config.json", {"stage_order": stages})})
    F = "deal_engagement.csv"
    for oid, n, dm, frm, reach, cold in want:
        t, at = oid.lower(), {"opportunity_id": oid}
        if not cold:
            o.num("wm_stakeholders", t, sk, "threads", F, row("contacts_engaged", **at), n, f"{n} people met or replied; one more is only listed on the deal")
        else:
            o.num("wm_single_threaded_outbound", f"{t}-count", sk, "threads", F, row("contacts_engaged", **at), n, f"{n} people met or replied; {cold} were only emailed and never answered")
        if reach >= 2 and not cold and not dm:
            o.no("wm_early_decision_maker", t, sk, "threads", F, {"kind": "csv_row", "match": at, "regex": {"dm_engaged_by_stage2": "(?i)^(true|yes|1)$"}}, "no decision-maker on the deal at all", row(**at))
        if reach >= 2 and not cold and dm:
            good = frm < 2
            loc = {"kind": "csv_row", "match": at, "regex": {"dm_engaged_by_stage2": "(?i)^(true|yes|1)$"}}
            if good:
                o.yes("wm_early_decision_maker", t, sk, "threads", F, loc, f"the economic buyer met us in {stages[frm]}")
            else:
                o.no("wm_early_decision_maker", t, sk, "threads", F, loc, f"the economic buyer first met us in {stages[frm]}", row(**at))
        if reach >= 3:
            loc = {"kind": "csv_row", "match": at, "regex": {"single_threaded": "(?i)^(true|yes|1)$"}}
            if n == 1 or not dm:
                kind = "wm_single_threaded_outbound" if cold else "wm_single_threaded"
                o.yes(kind, t, sk, "threads", F, loc, f"{n} engaged, decision-maker {'yes' if dm else 'no'}, at {stages[reach - 1]}")
            else:
                o.no("wm_single_threaded", t, sk, "threads", F, loc, f"{n} engaged with a decision-maker at {stages[reach - 1]}", row(**at))


# ------------------------------------------------------------------ territories: balance, idle accounts, segments

def carve(o):
    r, sk = o.rng("carve"), "territories"
    reps = [f"{p}" for p in o.people[:5]]
    shape = [1.0, 1.02, 0.97, 1.31, 0.70] if not o.odd else [1.0, 1.04, 0.95, 1.08, 0.93]
    accounts, pot, idle = [], defaultdict(float), 0
    per, total = 9, 0
    quiet = [r.sample([0, 1, 2, 3, 4, 6, 7, 8], r.randint(0, 4)) for _ in reps]
    for j, rep in enumerate(reps):
        cuts = [r.uniform(0.8, 1.2) for _ in range(per)]
        for k in range(per):
            i = j * per + k
            p = round(1000 * shape[j] * cuts[k] / sum(cuts), 1)
            pot[rep] += p
            days, pipe = r.randint(70, 240) if k in quiet[j] or k == 5 else r.randint(3, 50), 900 if k == 5 else 0
            gone = days > 60 and not pipe  # a quiet account with an open deal is being worked
            idle += gone
            total += 1
            accounts.append({"account_id": f"WG{i:02d}", "account_name": f"{o.names[i % len(o.names)]} {i}", "domain": f"wg{i:02d}.example", "owner": rep, "employees": 150 + i, "country": "US",
                             "open_pipeline": pipe, "arr": 0, "potential": p, "last_activity_date": cm.iso(o.asof - days), "_idle": gone})
    by_rep = {rep: sum(a["_idle"] for a in accounts if a["owner"] == rep) for rep in reps}
    for a in accounts:
        del a["_idle"]
    rows = [{"rep": p, "role": "AE", "segment": "Mid-market", "start_date": "2023-01-01", "quota": 500000, "ote": 120000, "location": "US", "active": "true"} for p in reps]
    W = lambda n, x: o.write(sk, "carve", n, x)  # noqa: E731
    o.job(sk, "carve", {"accounts": W("accounts.csv", accounts), "reps": W("reps.csv", rows), "config": W("config.json", {"idle_days": 60})})
    mean = statistics.mean(pot.values())
    F, S = "balance_scorecard.csv", "territories_summary.json"
    for j, rep in enumerate(reps):
        ratio = pot[rep] / mean
        at = {"rep": rep}
        gap = "|".join(sorted({f"^[+-]?{abs(round(100 * (ratio - 1) + e))}%$" for e in (-0.02, 0.02)}))
        sign = "" if abs(ratio - 1) < 0.006 else r"(?=\+)" if ratio > 1 else "(?=-)"
        o.add("numeric", "wm_territory_balance", f"ratio-{j}", sk, "carve", F, {"kind": "csv_row", "match": at, "regex": {"potential_vs_peer_mean": f"^{sign}(?:{gap.replace('^', '').replace('$', '')})$"}},
              {"hit": True}, f"potential {pot[rep]:.1f} / team mean {mean:.1f} = {ratio:.4f}, printed as the distance from the mean")
        out = {"kind": "csv_row", "match": at, "regex": {"in_band": "(?i)^(false|no|0)$"}}
        if abs(ratio - 1) > 0.15:
            o.yes("wm_unbalanced", f"out-{j}", sk, "carve", F, out, f"{ratio:.3f} of the mean, more than 15% away")
        else:
            o.no("wm_unbalanced", f"in-{j}", sk, "carve", F, out, f"{ratio:.3f} of the mean, within 15%", row(**at))
    o.num("wm_idle_rate", "rate", sk, "carve", S, ptr("/idle_owned_accounts/rate"), round(idle / total, 3), f"{idle} of {total} owned accounts: no open deal and nothing logged for 60 days")
    o.num("wm_idle_accounts", "count", sk, "carve", S, ptr("/idle_owned_accounts/idle"), idle, "quiet accounts with an open deal are left out")
    o.num("wm_idle_accounts", "rep", sk, "carve", S, ptr(f"/idle_owned_accounts/by_rep/{reps[0]}/idle"), by_rep[reps[0]], f"{by_rep[reps[0]]} of {reps[0]}'s {per} accounts")

    # do the size segments predict the deal?
    bands, split = [("Mid-market", 300), ("Enterprise", 3000)], not o.odd
    accounts, history = [], []
    for j, (band, staff) in enumerate(bands):
        for i in range(60):
            aid = f"WS{j}{i:02d}"
            accounts.append({"account_id": aid, "account_name": f"{o.names[(i + 60 * j) % len(o.names)]} {j}{i}", "domain": f"{aid.lower()}.example", "owner": reps[i % 4], "employees": staff + i, "country": "US", "potential": 10})
            big = j and split
            won = i % 5 < (1 if big else 3) if split else i % 5 < 2
            size, days = o.unit * (4 if big else 1) * (1 + (i * 7 % 13) / 100), (120 if big else 40) + i * 3 % 11
            history.append({"account_id": aid, "outcome": "won" if won else "lost", "amount": round(size, 2), "cycle_days": days, "close_date": cm.iso(o.asof - 20 - 3 * i), "rep": reps[i % 4]})
    W = lambda n, x: o.write(sk, "segments", n, x)  # noqa: E731
    o.job(sk, "segments", {"accounts": W("accounts.csv", accounts), "reps": W("reps.csv", rows), "history": W("history.csv", history), "segment-by": "size_band"})
    A = "/segments/separation/applied"
    o.yes("wm_segments_predict", "verdict", sk, "segments", S, ptr(f"{A}/status", equals="separates" if split else "tested_none_separate"),
          "win rate 60% against 20%, deals four times the size, three times the cycle" if split else "the two segments win, sell and take as long as each other")
    for j, (band, _) in enumerate(bands):
        mine = [h for h in history if h["account_id"].startswith(f"WS{j}")]
        w = [h for h in mine if h["outcome"] == "won"]
        for key, value, note in (("win_rate", len(w) / len(mine), f"{len(w)} won of {len(mine)}"), ("deal_size", median([h["amount"] for h in w]), "median won amount"),
                                 ("cycle", median([h["cycle_days"] for h in w]), "median days, won deals")):
            o.num("wm_deal_profile", f"{band[:3].lower()}-{key}", sk, "segments", S, find("/segments/options", {"dimension": "size_band", "scope": "all accounts"}, f"/outcomes/{key}/by_group/{band}"), value, f"{band}: {note}")


def csat(o):
    sk, r = "onboarding-support", o.rng("csat")
    deals = [{"deal_id": f"WV{i}", "account": o.names[i], "close_date": cm.iso(o.asof - 200), "tier": "Standard", "arr": round(o.unit), "currency": o.cur, "status": "won"} for i in range(6)]
    accounts = [{"account": d["account"], "tier": "Standard", "arr": d["arr"], "currency": o.cur, "active": "true"} for d in deals]
    marks = [r.choice([1, 2, 3, 4, 4, 5, 5]) for _ in range(24)] + [None] * 11
    rows = []
    for i, m in enumerate(marks):
        at = dt.datetime.combine(cm.D0 + dt.timedelta(days=o.asof - 40 + i % 30), dt.time(10))
        rows.append({"ticket_id": f"WT{i:03d}", "account": deals[i % 6]["account"], "tier": "Standard", "created_at": at.isoformat(sep=" "), "first_response_at": (at + dt.timedelta(hours=1)).isoformat(sep=" "),
                     "first_response_by": "human", "resolved_at": (at + dt.timedelta(hours=5)).isoformat(sep=" "), "status": "closed", "type": "question", "csat": "" if m is None else m})
    for i in range(3):  # spam the survey still went to
        rows.append({**rows[i], "ticket_id": f"WTS{i}", "type": "spam", "csat": 1})
    W = lambda n, x: o.write(sk, "csat", n, x)  # noqa: E731
    o.job(sk, "csat", {"deals": W("deals.csv", deals), "accounts": W("accounts.csv", accounts), "tickets": W("tickets.csv", rows)})
    given = [m for m in marks if m]
    S = "onboarding_support_summary.json"
    o.num("wm_csat", "score", sk, "csat", S, ptr("/support/csat/csat"), sum(m >= 4 for m in given) / len(given), f"{sum(m >= 4 for m in given)} of {len(given)} answers are 4 or 5; spam is left out")
    o.num("wm_csat", "answers", sk, "csat", S, ptr("/support/csat/responses"), len(given), f"{len(given)} answers to {len(marks)} resolved tickets")


def definitions(o):
    """A deck that claims four metrics, two of them with a written definition."""
    r, sk = o.rng("definitions"), "claim-check"
    q = next(x for x in o.quarters(3) if x[2] < o.asof)
    named = [("bookings", True), ("pilot conversion", True), ("activation rate", False), ("partner coverage", False)]
    rows = [{"metric": m, "period": q[0], "value": r.randint(11, 79)} for m, _ in named]
    claims, text = [], [f"# {o.c['name']} board update", ""]
    for i, x in enumerate(rows + rows[:1]):  # bookings is claimed twice: one metric all the same
        line = f"{x['metric'].capitalize()} for {q[0]} came to {x['value']}{'.' if i < 4 else ', as said above.'}"
        text.append(line)
        claims.append({"id": f"c{i}", "text": line, "metric": x["metric"], "period": q[0], "segment": "", "value": str(x["value"]), "unit": "count",
                       "source": {"agg": "value", "file": "figures.csv", "measure": "value", "period_column": "period", "filter": {"metric": x["metric"]}}})
    written = [{"name": m, "aliases": [], "formula": "count of the period, test records left out", "window": "fiscal quarter", "owner": "RevOps", "source": "CRM export"} for m, d in named if d]
    W = lambda n, x: o.write(sk, "definitions", n, x)  # noqa: E731
    W("data/figures.csv", rows)
    path = o.dir / sk / SUB / "definitions" / "deck.md"
    path.write_text("\n".join(text) + "\n", encoding="utf-8")
    o.job(sk, "definitions", {"doc": f"{{data}}/{sk}/{SUB}/definitions/deck.md", "claims": W("claims.json", {"claims": claims}), "data": f"{{data}}/{sk}/{SUB}/definitions/data",
                              "definitions": W("definitions.json", {"definitions": written}), "config": W("config.json", {"fiscal_year_start_month": o.fy})})
    S, P, K = "claim_check_summary.json", "/definition_coverage", "wm_definition_coverage"
    o.num(K, "metrics", sk, "definitions", S, ptr(f"{P}/metrics"), 4, "distinct metrics in the deck; bookings is claimed twice")
    o.num(K, "defined", sk, "definitions", S, ptr(f"{P}/defined"), 2, "2 of 4 have a formula, a window, a source and an owner: coverage 50%")
    for m, d in named:
        loc = {"kind": "json_contains", "pointer": f"{P}/undefined", "value": m}
        if d:
            o.no(K, m.split()[0], sk, "definitions", S, loc, "defined in the dictionary", ptr(f"{P}/undefined"))
        else:
            o.yes(K, m.split()[0], sk, "definitions", S, loc, "claimed in the deck, defined nowhere")


def usage_deals(o):
    """Open deals this quarter, some priced by usage: only what the customer committed is a booking."""
    r, sk, K = o.rng("usage"), "pipeline-forecast", "wm_usage_as_bookings"
    q = o.quarters(1)[0]
    rows, committed, left, n = [], 0, 0, 0
    for i, (model, share) in enumerate([("seat", None), ("usage", 0.4), ("hybrid", 0.7), ("usage", 0.0), ("seat", 0.5), ("hybrid", 1.0), ("seat", None)]):
        amount = round(o.unit * r.uniform(0.6, 2.4))
        booked = "" if share is None else round(amount * share)
        counts = booked if model != "seat" else amount  # a seat deal is booked whole, whatever the column says
        committed, left, n = committed + counts, left + amount - counts, n + (model != "seat")
        rows.append({"opportunity_id": f"WU{i:02d}", "account": o.names[i % len(o.names)], "owner": o.people[i % 3], "stage": "Proposal", "status": "open",
                     "amount": amount, "committed_amount": booked, "pricing_model": model, "created_date": cm.iso(o.asof - 50 - i),
                     "close_date": cm.iso(q[2] - i % 3), "next_step": "Pricing call", "last_activity_date": cm.iso(o.asof - 2), "currency": o.cur})
    o.job(sk, "usage", {"opportunities": o.write(sk, "usage", "opportunities.csv", rows), "fiscal-year-start": o.fy,
                        "targets": o.write(sk, "usage", "targets.csv", [{"period": q[0], "owner": "", "target": round(committed / 2)}])})
    S = "pipeline_summary.json"
    o.num(K, "pipeline", sk, "usage", S, ptr("/coverage/current/open_pipeline"), committed, f"committed amounts only; the deals' expected value is {committed + left}")
    o.num(K, "left-out", sk, "usage", S, ptr("/usage/consumption_left_out"), left, "expected consumption, kept apart from bookings; one usage deal commits to nothing")
    o.num(K, "deals", sk, "usage", S, ptr("/usage/usage_deals"), n, "usage and hybrid deals; a seat deal with a committed amount is not one")


def build(world, data_dir):
    o = Lane(world, data_dir)
    for part in (forecast, retained, scored, renewal_deals, boards, desk, crm, threads, carve, csat, definitions, usage_deals):
        part(o)
    return {"jobs": o.jobs, "checks": o.checks}
