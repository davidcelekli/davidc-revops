"""New pipeline, ICP, territory and CRM outputs: close dates pushed to a later period, blank ICP fields, leaders left out of the averages,
and where the date comes from that a deal's time in stage is counted from."""
import common as cm
from ext.new_common import Day, Retry, apart, find, ptr, rnd, row

# ------------------------------------------------------------------ close-date push rate


def push_rate(o, r):
    SK, J, F = "pipeline-forecast", "pipeline_summary.json", "close_date_push_rate.csv"
    g = o.grade("new_push_rate", SK, "push")
    d, opps, history, truth, owners = cm.day, [], [], [], o.sellers[:3]
    stages = o.stages[-3:] if len(o.stages) >= 3 else o.stages

    def deal(tag, dates, original=None, status="open", in_history=True):
        """`dates`: every close date the deal had, first to last."""
        i = len(opps)
        created = min(dates[0] - 30, o.asof - 150)
        opps.append({"opportunity_id": f"NPD{i:03d}", "account": o.names[i % len(o.names)], "owner": owners[i % 3], "segment": "Mid-market", "amount": o.money(o.unit * r.uniform(0.5, 2)), "stage": {"open": stages[i % len(stages)], "won": "Closed Won", "lost": "Closed Lost"}[status],
                     "status": status, "loss_reason": "Price" if status == "lost" else "", "created_date": Day(created), "close_date": Day(dates[-1]), "original_close_date": Day(original) if original else None, "next_step": "Call", "last_activity_date": Day(o.asof - 5), "currency": o.cur})
        if in_history:
            for k, x in enumerate(dates):
                history.append({"opportunity_id": f"NPD{i:03d}", "changed_at": Day(created + (o.asof - 10 - created) * k // len(dates)), "close_date": Day(x)})
        if status == "open":
            one = dates[0] if in_history else original
            truth.append({"id": f"NPD{i:03d}", "tag": tag, "owner": opps[-1]["owner"], "stage": opps[-1]["stage"], "past": dates[-1] < o.asof, "known": one is not None, "pushes": sum(b > a for a, b in zip(dates, dates[1:])) if in_history else None,
                          "later": one is not None and cm.month_key(dates[-1]) > cm.month_key(one)})

    D = lambda s: d(s)  # noqa: E731
    cases = [("over a month end", ["2026-12-31", "2027-01-01"]), ("inside the month", ["2026-12-02", "2026-12-30"]), ("pulled in", ["2027-02-10", "2026-12-15"]), ("out and back", ["2026-12-10", "2027-02-10", "2026-12-20"]),
             ("in, then out again", ["2027-01-20", "2026-12-20", "2027-01-25"]), ("in, then out past it", ["2026-12-20", "2026-12-05", "2027-01-15"]), ("twice", ["2026-10-15", "2026-11-20", "2026-12-18"]),
             ("never moved", ["2026-12-18"]), ("due today", ["2026-11-30"]), ("due yesterday", ["2026-11-29"]), ("pushed and past due", ["2026-09-30", "2026-11-12"])]
    for tag, ds in cases:
        deal(tag, [D(x) for x in ds])
    for _ in range(r.randint(8, 14) + 8 * o.scale):
        tag, ds = r.choice(cases)
        deal(tag, [D(x) for x in ds])
    for tag, ds in (cases[-1], cases[-1], cases[-2]):  # dates that have passed: a deal closed after the as-of date was still open on it
        deal(tag, [D(x) for x in ds], status=r.choice(["won", "lost"]))  # closed deals are in neither side
    n_dated = len(truth)
    unknown = r.randint(1, 2 + o.scale)
    for _ in range(unknown):
        deal("no first date", [D("2027-01-14")], in_history=False)
    n, later, past = len(truth), sum(t["later"] for t in truth), sum(t["past"] for t in truth)
    moved = sum((t["pushes"] or 0) > 0 for t in truth)
    apart(later / n, moved / n)
    apart(later / n, later / n_dated, 0.006)
    P = "/slippage/push_rate"
    note = f"{later} of {n} open deals are due in a later month than first set; {unknown} with no first date stay in the base, closed deals don't"
    for k, v in (("open_deals", n), ("pushed_later_period", later), ("push_rate", round(later / n, 4)), ("past_due", past), ("past_due_rate", round(past / n, 4)), ("first_date_unknown", unknown),
                 ("pushes", sum(t["pushes"] or 0 for t in truth)), ("pushes_per_deal", round(sum(t["pushes"] or 0 for t in truth) / n_dated, 2))):
        g.num(k.replace("_", "-"), J, ptr(f"{P}/{k}"), v, note if "push" in k or "deals" in k else f"{past} closed before the as-of date; one due on it is not past due")
    for scope, key in (("rep", "owner"), ("stage", "stage")):
        for j, who in enumerate(sorted({t[key] for t in truth})):
            mine = [t for t in truth if t[key] == who]
            at = lambda f: row(f, {"scope": "^(rep|owner)$" if scope == "rep" else "^stage$"}, group=who)  # noqa: E731
            g.num(f"{scope}-{j}-n", F, at("open_deals"), len(mine), f"by {scope}")
            g.num(f"{scope}-{j}-rate", F, at("push_rate"), round(sum(t["later"] for t in mine) / len(mine), 4), f"by {scope}")
    W = lambda run, name, x: o.write(SK, run, name, x)  # noqa: E731
    r.shuffle(history)
    q = o.quarters(1)[0]
    fy = {"targets": W("push", "targets.csv", [{"period": q[0], "owner": "", "target": o.money(10 * o.unit)}]), "fiscal-year-start": o.fy}
    o.job(SK, "push", {"opportunities": W("push", "opportunities.csv", opps), "close-date-history": W("push", "close_dates.csv", history), **fy})

    # the first date from a column of the deals file, and no first date at all
    column = []
    for x in opps:
        dates = [h["close_date"] for h in sorted((h for h in history if h["opportunity_id"] == x["opportunity_id"]), key=lambda h: h["changed_at"])]
        column.append({**x, "original_close_date": dates[0] if dates else None})
    o.job(SK, "push-column", {"opportunities": W("push-column", "opportunities.csv", column), **fy})
    g = o.grade("new_push_rate", SK, "push-column")
    g.num("push-rate", J, ptr(f"{P}/push_rate"), round(later / n, 4), "no history: the original close date on the deal")
    o.job(SK, "push-none", {"opportunities": W("push-none", "opportunities.csv", [{k: v for k, v in x.items() if k != "original_close_date"} for x in opps]), **fy})
    g = o.grade("new_push_rate", SK, "push-none")
    g.yes("null", J, ptr(f"{P}/push_rate", equals=None), "no first close date anywhere: no rate")
    g.no("not-zero", J, ptr(f"{P}/push_rate", equals=0), "unknown is not 0", ptr(f"{P}/open_deals"))
    g.num("past-due-still", J, ptr(f"{P}/past_due_rate"), round(past / n, 4), "past due needs no first date")


# ------------------------------------------------------------------ blank ICP fields

FILL = ["", "", "-", "n/a", "unknown", "TBD", "None"]


def icp(o, r):
    SK, J, F = "icp-scoring", "icp_model.json", "icp_field_blanks.csv"
    g = o.grade("new_icp_blank", SK, "icp")
    MEASURE = "clients_managed"
    d, files, no_industry = cm.day, {}, o.odd  # the prospects file of these companies has no industry column
    lo, hi = d("2026-07-01"), d("2026-09-30")  # the calendar quarter before the one that holds 30 November
    pool = o.accounts[:]
    r.shuffle(pool)
    n1, n2 = min(len(pool) // 2, 36 + 14 * o.scale), min(len(pool) // 2, 30 + 12 * o.scale)
    for name, accts in (("customers", pool[:n1]), ("prospects", pool[n1:n1 + n2] + pool[:2])):  # two companies are in both files
        rows = []
        for i, a in enumerate(accts):
            made = [lo, hi, lo - 1, hi + 1, None][i] if i < 5 else r.randint(lo, hi) if i % 3 == 0 else r.randint(lo - 500, lo - 2)
            x = {("account_id" if name == "customers" else "prospect_id"): f"N{name[0].upper()}{i:03d}", "company": a["name"], "domain": a["domain"], "industry": a["industry"] or "Retail", "employees": a["employees"] or 40, "country": a["country"],
                 MEASURE: r.randint(1, 90), "created_date": Day(made) if made is not None else None}
            for field, share in (("employees", 0.2), ("industry", 0.13), (MEASURE, 0.4), ("domain", 0.08)):
                if r.random() < share:
                    x[field] = r.choice(FILL)
            if i in (6, 7):
                x["employees"] = "several teams"  # filled in, and no size can be read from it
            if i == 8:
                x["industry"] = "Other"  # says little, but it is not blank
            if name == "customers":
                gone = i % 4 == 1
                x.update({"status": "churned" if gone else "active", "churn_reason": "Price" if gone else "", "arr": o.money(o.unit * r.uniform(0.3, 3)), "nrr_pct": r.randint(70, 130)})
            else:
                x["engagement"] = round(r.random(), 2)
                if no_industry:
                    del x["industry"]
            rows.append(x)
        files[name] = rows
    blank = lambda v: str(v).strip().lower() in ("", "-", "n/a", "unknown", "tbd", "none")  # noqa: E731
    recent = [x for f in files.values() for x in f if x["created_date"] is not None and lo <= x["created_date"] <= hi]
    scopes = {"customers": files["customers"], "prospects": files["prospects"], "all": files["customers"] + files["prospects"], "created_last_quarter": recent}
    for scope, rows in scopes.items():
        for label, col in (("size", "employees"), ("industry", "industry"), (f"domain measure: {MEASURE}", MEASURE), ("website domain", "domain")):
            have = [x for x in rows if col in x]
            if not have:
                g.no(f"{scope}-{col}-no-column", J, ptr(f"/icp_fields/{scope}/{label}/blank_share", regex_value=r"\d"), "the file has no such column: not 0% and not 100% blank", ptr(f"/icp_fields/{scope}/size"))
                continue
            k, at = sum(blank(x[col]) for x in have), f"/icp_fields/{scope}/{label}"
            why = f"{label}, {scope.replace('_', ' ')}: {k} of {len(have)} blank or a filler" + ("; the file without the column is not in the base" if len(have) < len(rows) else "")
            g.num(f"{scope}-{col}-n", J, ptr(f"{at}/accounts"), len(have), why)
            g.num(f"{scope}-{col}-blank", J, ptr(f"{at}/blank"), k, why)
            g.num(f"{scope}-{col}-share", J, ptr(f"{at}/blank_share"), round(k / len(have), 4), why)
    odd = sum(x["employees"] == "several teams" for x in scopes["all"])
    g.num("unreadable", J, ptr("/icp_fields/all/size/unreadable"), odd, "a size that is filled in but can't be read is counted apart, not as blank")
    W = lambda run, name, x: o.write(SK, run, name, x, style=None if name.endswith("json") else "plain" if o.style == "spaced headers" else None)  # noqa: E731  (the config names a column as it is written)
    c, p = (W("icp", f"{k}.csv", v) for k, v in files.items())
    o.job(SK, "icp", {"customers": c, "prospects": p, "config": W("icp", "config.json", {"as_of": o.c["as_of"], "extra_attributes": [MEASURE]})})
    thin = {k: W("icp-unnamed", f"{k}.csv", [{f: v for f, v in x.items() if f != "created_date"} for x in rows]) for k, rows in files.items()}
    o.job(SK, "icp-unnamed", {**thin, "config": W("icp-unnamed", "config.json", {"as_of": o.c["as_of"]})})
    g = o.grade("new_icp_blank", SK, "icp-unnamed")
    cell = lambda regex, **match: {"kind": "csv_row", "match": match, "regex": regex}  # noqa: E731  (one column is itself called "field")
    g.yes("measure-said", F, cell(scope="all", field="domain measure", regex={"not_assessed": r"\w"}), "nobody named the domain measure")
    g.no("measure-figure", F, cell(scope="all", field="domain measure", regex={"blank_share": r"\d"}), "no measure named: no share, and never 0", {"kind": "text", "regex": "blank_share"})
    g.no("quarter-figure", F, cell(scope="created_last_quarter", field="size", regex={"blank_share": r"\d"}), "no created date: nothing to say about last quarter", {"kind": "text", "regex": "blank_share"})


# ------------------------------------------------------------------ a leader who owns a few accounts is no rep

def leaders(o, r):
    SK, J, F = "territories", "territories_summary.json", "balance_scorecard.csv"
    u, n_reps = o.unit, 5 + o.scale
    reps = o.sellers[:n_reps] if len(o.sellers) >= n_reps + 4 else o.sellers
    spare = [n for n in o.sellers[n_reps:] if n not in reps][:4]
    boss = o.boss["name"] if o.boss else spare.pop()
    title = o.boss["title"] if o.boss and any(w in o.boss["title"] for w in ("CEO", "Founder", "Chief")) else "CEO"
    vp, founder, player = spare[:3]
    roster = [{"rep": n, "role": "Account Executive", "segment": "Mid-market", "start_date": Day(o.asof - 900), "quota": o.money(u * 20), "active": "yes"} for n in reps]
    roster[-1]["quota"] = None  # a seller whose quota was never filled in is still a seller
    extra = [(boss, title, None, ""), (vp, "VP Sales", None, ""), (founder, "Co-founder", u * 6, ""), (player, "Head of Sales", None, "Mid-market")]
    roster += [{"rep": n, "role": t, "segment": s, "start_date": Day(o.asof - 1500), "quota": o.money(q) if q else None, "active": "yes"} for n, t, q, s in extra]
    accounts, books = [], {}

    def give(owner, count):
        for _ in range(count):
            i = len(accounts)
            v = round(u * r.uniform(0.8, 1.2), 2)
            books.setdefault(owner, []).append(v)
            accounts.append({"account_id": f"NT{i:03d}", "account_name": f"{o.names[i % len(o.names)]} {i // len(o.names) + 1}", "domain": f"nt{i}-{cm.sha(o.slug)[:5]}.example", "owner": owner, "employees": r.randint(220, 380), "country": "GB", "open_pipeline": o.money(0), "arr": o.money(0),
                             "potential": o.money(v), "last_activity_date": Day(o.asof - 10)})

    for n in reps + [founder, player]:
        give(n, r.randint(11, 14))
    give(boss, 4)
    give(vp, 3)
    counted = [n for n in reps + [founder, player]]
    size = {n: sum(v) for n, v in books.items()}
    mean, all_mean = sum(size[n] for n in counted) / len(counted), sum(size.values()) / len(size)
    apart(mean, all_mean, 0.05)
    W = lambda run, name, x, c=None: o.write(SK, run, name, x, c)  # noqa: E731
    a = W("leader", "accounts.csv", accounts)
    files = {"accounts": a, "reps": W("leader", "reps.csv", roster)}
    o.job(SK, "leader", files)
    g = o.grade("new_leader_not_rep", SK, "leader")
    left = lambda n: find("/balance/left_out", {"rep": n})  # noqa: E731
    g.yes("ceo", J, left(boss), f"{title}, no quota, no segment, 4 accounts: not in the average")
    g.yes("vp", J, left(vp), "a sales leader with no quota and no segment")
    g.num("ceo-companies", J, find("/balance/left_out", {"rep": boss}, "/companies"), 4, "the book stays visible")
    g.num("ceo-potential", J, find("/balance/left_out", {"rep": boss}, "/potential"), round(size[boss], 2), "the book stays visible")
    g.yes("ceo-scorecard", F, row(rep=boss, regex={"not_a_seller": r"\w"}), "the reason stands beside the book")
    there = ptr("/balance/left_out")
    for tag, n, why in (("founder", founder, "a founder who carries a quota sells"), ("player", player, "a sales leader with a segment of her own"), ("blank-quota", reps[-1], "an account executive with a blank quota"), ("rep", reps[0], "a rep")):
        g.no(tag, J, left(n), why, there)
        g.no(f"{tag}-scorecard", F, row(rep=n, regex={"not_a_seller": r"\w"}), why, row(rep=n))
    # the percentage against the peers' mean, with and without the leaders in it
    peer = lambda n, m: 100 * (size[n] / m - 1)  # noqa: E731
    sample = [n for n in reps if abs(peer(n, mean)) > 3 and abs(peer(n, all_mean) - peer(n, mean)) > 3][:2]
    if not sample:
        raise Retry("every book is the mean")
    for j, n in enumerate(sample):
        g.num(f"vs-mean-{j}", F, row("potential_vs_peer_mean", rep=n), rnd(peer(n, mean), 0), "whole percent against the mean of the reps, the leaders left out")
    o.job(SK, "leader-counted", {**files, "config": W("leader-counted", "config.json", {"exclude_house_owners": False})})
    g = o.grade("new_leader_not_rep", SK, "leader-counted")
    for j, n in enumerate(sample):
        g.num(f"vs-mean-{j}", F, row("potential_vs_peer_mean", rep=n), rnd(peer(n, all_mean), 0), "the company asked to count them: the mean of everyone")
    o.job(SK, "leader-no-role", {"accounts": a, "reps": W("leader-no-role", "reps.csv", [{k: v for k, v in x.items() if k != "role"} for x in roster])})
    g = o.grade("new_leader_not_rep", SK, "leader-no-role")
    g.yes("said", J, ptr("/balance/role_check", regex_value="(?i)^not possible"), "no role or title: says nobody could be left out this way")
    g.no("ceo", J, left(boss), "nothing in the files says who leads", ptr("/balance/role_check"))
    two = (boss, founder if o.odd else vp)  # two founders, or a chief executive and a sales leader
    only = [x for x in accounts if x["owner"] in two]
    o.job(SK, "leader-only", {"accounts": W("leader-only", "accounts.csv", only), "reps": W("leader-only", "reps.csv", [{**x, "quota": None} for x in roster if x["rep"] in two])})
    g = o.grade("new_leader_not_rep", SK, "leader-only")
    g.no("ceo", J, left(boss), "only leaders own accounts: they are the sales team", ptr("/balance/role_check"))


# ------------------------------------------------------------------ the date a deal's time in stage is counted from

def stage_age(o, r):
    SK, J, F = "data-audit", "audit_summary.json", "issues.csv"
    stages = (o.stages + ["Qualified", "Proposal", "Negotiation"])[:max(3, len(o.stages))]
    late, prev = stages[-1], stages[-2]
    if late == prev:
        raise RuntimeError("stages")
    opps, visits, truth, accts = [], [], [], o.names[:10]

    def deal(tag, kind, row_days, history, closed=None):
        """row_days: how long ago the deal's own row says it entered the stage. history: (stage, entered, left) in days ago."""
        i = len(opps)
        oid = f"NS{i:03d}"
        won = closed is not None
        opps.append({"opportunity_id": oid, "opportunity_name": f"{accts[i % 10]} deal {i}", "account_id": f"NSA{i % 10}", "owner": o.sellers[i % 4], "stage": "Closed Won" if won else late, "amount": o.money(o.unit), "close_date": Day(o.asof - closed if won else o.asof + 40),
                     "created_date": Day(o.asof - (closed + 200 if won else 150)), "last_activity_date": Day(o.asof - (closed if won else 3)), "stage_entered_date": Day(o.asof - row_days) if row_days is not None else None, "next_step": "" if won else "Call", "next_step_date": None if won else Day(o.asof + 5),
                     "is_closed": "true" if won else "false", "is_won": "true" if won else "false"})
        for s, a, b in history:
            visits.append({"opportunity_id": oid, "stage": s, "entered_date": Day(o.asof - a), "exited_date": Day(o.asof - b) if b is not None else None})
        if not won:
            truth.append((oid, tag, kind))

    for j in range(8 + 2 * o.scale):  # won deals spent 5 to 12 days in the last stage
        c = 30 + 9 * j
        deal("won", None, None if j % 2 else c, [(prev, c + 40, c + 5 + j % 8), (late, c + 5 + j % 8, c)], closed=c)
    many = lambda: r.randint(1, 2 + o.scale)  # noqa: E731
    for _ in range(many() + 1):
        deal("history-old", "stage history", None, [(prev, 140, 95), (late, 95, None)])
    for _ in range(many()):
        deal("history-new", "stage history", None, [(prev, 140, 3), (late, 3, None)])
    for _ in range(many()):
        deal("row-new", "opportunity row", 3, [(prev, 140, 95), (late, 95, None)])  # the two disagree: the deal's own row counts
    for _ in range(many()):
        deal("row-old", "opportunity row", 95, [(prev, 140, 3), (late, 3, None)])
    for _ in range(many()):
        deal("left-it", "neither", None, [(prev, 140, 95), (late, 95, 60)])  # the visit was closed, so the date is not of this one
    for _ in range(many()):
        deal("other-stage", "neither", None, [(prev, 95, None)])  # the latest visit is of another stage
    for _ in range(many()):
        deal("no-visit", "neither", None, [])
    for _ in range(3):  # the usual open deal is a few days into the stage
        deal("plain", "opportunity row", r.randint(3, 5), [(prev, 140, 6)])  # under twice the open deals' median of 3 or more: that is a sign of age too
    g = o.grade("new_stage_entry", SK, "stage-age")
    P = "/won_deal_age/stage_entry_from"
    for kind in ("opportunity row", "stage history", "neither"):
        g.num(kind.replace(" ", "-"), J, ptr(f"{P}/{kind}"), sum(k == kind for _, _, k in truth), "open deals by where the entry date of their current stage comes from; won deals are not counted")
    shown = set()
    told = r"(?i)entry date from the stage history"
    for oid, tag, _ in truth:
        if tag in shown:
            continue
        shown.add(tag)
        stale = row(check="stale_deal", record_id=oid)
        noted = {**stale, "regex": {"detail": told}}
        if tag == "history-old":
            g.yes(tag, F, noted, "95 days in the stage by its history, won deals took 5 to 12: aged, and says where the date is from")
        elif tag == "row-old":
            g.yes(tag, F, stale, "95 days in the stage by its own row")
            g.no(f"{tag}-source", F, noted, "its own row has the date", stale)
        else:
            g.no(tag, F, stale, {"history-new": "3 days in the stage by its history", "row-new": "its own row says 3 days; the history's 95 don't count", "left-it": "the visit of 95 days ago was closed", "other-stage": "the visit of 95 days ago is of another stage"}
                 .get(tag, "nothing says it is old"), {"kind": "text", "regex": "stale_deal"})
    W = lambda run, name, x: o.write(SK, run, name, x)  # noqa: E731
    files = {"opportunities": W("stage-age", "opportunities.csv", opps), "stages": W("stage-age", "stages.csv", [{"stage": s, "order": i + 1, "probability": 10 + 10 * i, "is_closed": "false", "is_won": "false"} for i, s in enumerate(stages)]
                                                                                       + [{"stage": "Closed Won", "order": 20, "probability": 100, "is_closed": "true", "is_won": "true"}, {"stage": "Closed Lost", "order": 21, "probability": 0, "is_closed": "true", "is_won": "false"}]),
             "accounts": W("stage-age", "accounts.csv", [{"account_id": f"NSA{i}", "account_name": a, "website": f"https://nsa{i}.example", "owner": o.sellers[0], "country": "GB", "created_date": Day(o.asof - 900)} for i, a in enumerate(accts)])}
    o.job(SK, "stage-age", {**files, "stage-history": W("stage-age", "stage_history.csv", visits)})
    bare = W("stage-age-none", "opportunities.csv", [{k: v for k, v in x.items() if k != "stage_entered_date"} for x in opps])
    o.job(SK, "stage-age-none", {**files, "opportunities": bare})
    g = o.grade("new_stage_entry", SK, "stage-age-none")
    for kind in ("opportunity row", "stage history"):
        g.no(f"{kind.replace(' ', '-')}-not-zero", J, ptr(f"{P}/{kind}", regex_value=r"\d"), "no entry date and no history in the files: no count, and never 0", ptr("/won_deal_age"))
    old = next(i for i, t, _ in truth if t == "history-old")
    g.no("nothing-to-go-by", F, row(check="stale_deal", record_id=old), "without the history nothing says how long it has been there", {"kind": "text", "regex": "record_id"})


PARTS = (push_rate, icp, leaders, stage_age)
