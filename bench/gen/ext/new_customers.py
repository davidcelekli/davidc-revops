"""New renewals outputs: product adoption depth, contact only at renewal, churn with no usable reason, and fiscal quarters."""
import common as cm
from ext.new_common import Day, Retry, apart, fy_label, median, ptr, rnd, row

SK, J = "renewals", "renewals_summary.json"


def contract(o, account, i, start, end=None, **kw):
    end = end or o.asof + 60 + 3 * (i % 80)
    return {"account": account, "contract_id": f"NK{i:03d}", "start": Day(start), "end_date": Day(end), "renewal_date": Day(end), "term_months": 12, "auto_renew": "no", "notice_days": 30, "annual_value": o.money(o.unit),
            "currency": o.cur, "owner": o.sellers[i % 4], "status": "active", **kw}


# ------------------------------------------------------------------ adoption depth

def adoption(o, r):
    g = o.grade("new_adoption_depth", SK, "adoption")
    names = iter(f"{n}{s}" for s in ("", " Group") for n in o.names)
    contracts, rows, truth, sep = [], [], {}, o.asof
    F = "adoption_depth.csv"

    def customer(start=None, end=None):
        a = next(names)
        contracts.append(contract(o, a, len(contracts), start or sep - r.randint(200, 900), end))
        return a

    def use(a, day, unit, bought, active, item="", activity="", window=30, env="production", onboarding=""):
        rows.append({"account": a, "date": Day(day), "unit": unit, "item": item, "bought": bought, "active": "" if active is None else active, "activity": activity, "window_days": window, "environment": env, "onboarding": onboarding})

    def seats(a, day, unit="seats", before=True, **kw):
        """The latest reading on `day` and one 30 days before it. Returns what counts."""
        b = r.randint(12, 90) * 2 if unit in ("", "seats") else r.randint(4, 12)
        x = r.randint(1, b - 1)
        use(a, day, unit, b, x, **kw)
        old = None
        if before:
            b0, x0 = b, r.randint(1, b - 1)
            use(a, day - 30, unit, b0, x0, **kw)
            old = 100 * x0 / b0
        return {"bought": b, "active": x, "old": old}

    # what most of the book is measured in follows what the company sells
    main = {"subscription": "seats", "hybrid": "products", "usage": "api keys", "services": "use cases", "hardware_service": "integrations", "transactional": "integrations"}.get(o.c["model"], "seats")
    n = r.randint(9, 13) + 4 * o.scale
    for i in range(n):
        a = customer()
        truth[a, main] = seats(a, sep - r.randint(0, 25), unit=main)
    edge = customer()
    truth[edge, "seats"] = seats(edge, sep - 30, before=False)
    over = customer()  # more seats in use than bought: all of them count, and no more
    use(over, sep - 4, "seats", 20, 31)
    truth[over, "seats"] = {"bought": 20, "active": 20, "old": None, "why": "31 of 20 seats in use counts as 20"}
    ahead = customer()  # a reading dated after the as-of date is no reading yet
    truth[ahead, "seats"] = {**seats(ahead, sep - 6, before=False), "why": "a row dated after the as-of date is not read"}
    use(ahead, sep + 3, "seats", 400, 399)
    boxed = customer()
    truth[boxed, "seats"] = {**seats(boxed, sep - 8, before=False), "why": "its sandbox row is left out"}
    use(boxed, sep - 8, "seats", 300, 300, env="Sandbox")
    young = customer(start=sep - 90)
    truth[young, "seats"] = {**seats(young, sep - 5, before=False), "why": "its first contract started exactly 90 days ago"}
    blank = customer()  # no unit named: seats
    truth[blank, "seats"] = seats(blank, sep - 3, unit="", before=False)
    for _ in range(5 + o.scale):  # one row per product, active from one qualifying action
        a = customer()
        k = r.randint(3, 7)
        hits = [r.choice([0, 0, 1, 5, 240]) for _ in range(k)]
        for j, h in enumerate(hits):
            use(a, sep - 7, "products", 1, None, item=f"Module {j + 1}", activity=h)
        truth[a, "products"] = {"bought": k, "active": sum(h > 0 for h in hits), "old": None}
    for _ in range(4):
        a = customer()
        truth[a, "api keys"] = {"bought": 3, "active": 0, "old": None, "why": "keys named for a test or staging use are left out; Contest entry key is not one"}
        for item, hit in (("Billing key", r.choice([0, 12])), ("Contest entry key", 3), ("Latest orders key", r.choice([0, 9])), ("Staging key", 50), ("test key 2", 70)):
            use(a, sep - 2, "api keys", 1, None, item=item, activity=hit)
            if item[:2] in ("Bi", "Co", "La"):
                truth[a, "api keys"]["active"] += hit > 0
    out = {}
    out["stale"] = (customer(), "not assessed", "its last reading is 31 days old")
    seats(out["stale"][0], sep - 31, before=False)
    out["window"] = (customer(), "not assessed", "counted over 90 days, not 30")
    seats(out["window"][0], sep - 5, before=False, window=90)
    out["new"] = (customer(start=sep - 89), "left out", "its first contract started 89 days ago")
    out["onboarding"] = (customer(), "left out", "marked as onboarding")
    seats(out["onboarding"][0], sep - 5, before=False, onboarding="yes")
    out["ended"] = (customer(start=sep - 500, end=sep - 20), "left out", "its contract has ended")
    contracts[-1]["status"] = "churned"
    for k in ("new", "ended"):
        seats(out[k][0], sep - 5, before=False)
    r.shuffle(rows)

    shown = 0
    for (a, unit), t in truth.items():
        depth = 100 * t["active"] / t["bought"]
        if shown > 14 and "why" not in t:
            continue
        shown += 1
        at = lambda f: row(f, account=a, unit=unit)  # noqa: E731
        tag = f"{unit.replace(' ', '-')}-{contracts[[c['account'] for c in contracts].index(a)]['contract_id']}"
        g.num(tag, F, at("depth_pct"), rnd(depth, 1), t.get("why", f"{t['active']} of {t['bought']} {unit} in use on the latest date"))
        if t["old"] is not None:
            g.num(f"{tag}-change", F, at("change_points"), rnd(depth - t["old"], 1), "points since the reading before")
    for unit in dict.fromkeys(("seats", "products", "api keys", main)):
        mine = [t for (a, u), t in truth.items() if u == unit]
        b, x = sum(t["bought"] for t in mine), sum(t["active"] for t in mine)
        mid = median([100 * t["active"] / t["bought"] for t in mine])
        p = f"/adoption_depth/by_unit/{unit}"
        why = f"{len(mine)} assessed accounts; those left out or not assessed are in neither side"
        for k, v in (("accounts", len(mine)), ("bought", b), ("active", x), ("depth_pct", rnd(100 * x / b, 1)), ("median_depth_pct", rnd(mid, 1))):
            g.num(f"{unit.replace(' ', '-')}-{k.replace('_', '-')}", J, ptr(f"{p}/{k}"), v, f"{unit}: {why}")
    for tag, (a, status, why) in out.items():
        g.yes(f"{tag}-status", F, row(account=a, regex={"status": f"(?i)^{status}"}), why)
        g.no(f"{tag}-assessed", F, row(account=a, regex={"status": "(?i)^assessed"}), why, row(account=a))
    W = lambda run, name, x: o.write(SK, run, name, x)  # noqa: E731
    c = W("adoption", "contracts.csv", contracts)
    o.job(SK, "adoption", {"contracts": c, "adoption": W("adoption", "adoption.csv", rows)})

    # without an adoption file the seats of the signals file are read; without that either there is no figure
    few = [k["account"] for k in contracts[:n]]
    signals, used, held = [], 0, 0
    for a in few:
        b = r.randint(10, 200)
        x = r.randint(1, b)
        used, held = used + x, held + b
        signals.append({"account": a, "date": Day(sep - 10), "logins_30d": 10, "logins_prev_30d": 10, "seats_used": x, "seats_purchased": b, "open_tickets": 0})
    o.job(SK, "adoption-signals", {"contracts": c, "signals": W("adoption-signals", "signals.csv", signals)})
    g = o.grade("new_adoption_depth", SK, "adoption-signals")
    g.num("seats", J, ptr("/adoption_depth/by_unit/seats/depth_pct"), rnd(100 * used / held, 1), "seats used / seats purchased of the signals file")
    o.job(SK, "bare", {"contracts": c})
    present = ptr("/adoption_depth")
    o.grade("new_adoption_depth", SK, "bare").no("no-figure", J, ptr("/adoption_depth/by_unit/seats/depth_pct", regex_value=r"\d"), "no adoption and no signals file: no depth, and never 0", present)
    g = o.grade("new_contact_gap", SK, "bare")
    g.yes("status", J, ptr("/contact_only_at_renewal/status", regex_value="(?i)^not assessed"), "no activity file")
    g.no("no-figure", J, ptr("/contact_only_at_renewal/no_meeting_90_days/pct", regex_value=r"\d"), "no activity file: not 0% and not 100%", ptr("/contact_only_at_renewal"))


# ------------------------------------------------------------------ contact only at renewal

def contact(o, r):
    g = o.grade("new_contact_gap", SK, "contact")
    names = iter(f"{n}{s}" for s in ("", " Group") for n in o.names)
    contracts, log, truth = [], [], {}
    in_touch, quiet, gap, new = "in contact", "no meeting in 60 days", "no meeting in 90 days", "new customer: not judged"
    words = ["Meeting", "QBR", "Call", "Check-in", "Business review", "Onsite visit", "video call"]

    def customer(flag, why, *events, start=None, end=None, key=None):
        a = next(names)
        contracts.append(contract(o, a, len(contracts), start or o.asof - r.randint(200, 900), end))
        for days, kind, status in events:
            log.append({"account": a, "date": Day(o.asof - days), "type": kind, "status": status})
        if flag:
            truth[a] = (flag, why, key)
        return a

    held = lambda d: (d, r.choice(words), r.choice(["held", "completed", ""]))  # noqa: E731
    for days, flag in ((0, in_touch), (60, in_touch), (61, quiet), (90, quiet), (91, gap)):
        customer(flag, f"last meeting {days} days ago", held(days), held(days + 40), key=f"day-{days}")
    customer(gap, "nothing logged at all", key="nothing")
    customer(gap, "an email last week, the last meeting 120 days ago", (7, "Email", "sent"), held(120), key="email")
    customer(gap, "a no-show last week, the last meeting 100 days ago", (6, "Meeting", "no-show"), held(100), key="no-show")
    customer(quiet, "a meeting next week and one cancelled, the last one held 75 days ago", (-7, "QBR", "scheduled"), (5, "Call", "cancelled"), held(75), key="planned")
    customer(gap, "a recall notice is not a call", (9, "Recall notice", "sent"), held(130), key="recall")
    customer(new, "first contract started 89 days ago, no meeting yet", start=o.asof - 89, key="new-89")
    customer(new, "first contract started 90 days ago, no meeting yet", start=o.asof - 90, key="new-90")
    customer(gap, "first contract started 91 days ago, no meeting", start=o.asof - 91, key="new-91")
    customer(in_touch, "a new customer met 20 days ago is judged", held(20), start=o.asof - 40, key="new-met")
    for _ in range(r.randint(12, 18) + 8 * o.scale):
        d = r.choice([3, 14, 25, 40, 58, 70, 85, 95, 140])
        customer(in_touch if d <= 60 else quiet if d <= 90 else gap, f"last meeting {d} days ago", held(d), held(d + 30))
    gone = customer(None, "", held(200), start=o.asof - 800, end=o.asof - 30)  # no open contract: no customer to call
    contracts[-1]["status"] = "churned"
    r.shuffle(log)
    F = "contact_gaps.csv"
    for a, (flag, why, key) in truth.items():
        if key:
            g.yes(key, F, row(account=a, regex={"flag": f"(?i)^{flag}"}), why)
    g.no("gone", F, row(account=gone, regex={"flag": "(?i)^no meeting"}), "its contract ended a month ago", {"kind": "text", "regex": "account"})
    judged = [f for f, _, _ in truth.values() if f != new]
    m, P = len(judged), "/contact_only_at_renewal"
    for key, hit in (("no_meeting_60_days", (quiet, gap)), ("no_meeting_90_days", (gap,))):
        x = sum(f in hit for f in judged)
        for k, v in (("x", x), ("n", m), ("pct", rnd(100 * x / m, 1))):
            g.num(f"{key.replace('_', '-')}-{k}", J, ptr(f"{P}/{key}/{k}"), v, f"{x} of {m} customers; two new ones with no meeting yet are left out" + ("; the 60-day figure includes the 90-day ones" if len(hit) == 2 else ""))
    nothing = next(a for a, t in truth.items() if t[2] == "nothing")
    g.yes("listed", J, {"kind": "json_contains", "pointer": f"{P}/accounts_without_contact", "value": nothing}, "named as without contact")
    W = lambda run, name, x: o.write(SK, run, name, x)  # noqa: E731
    c = W("contact", "contracts.csv", contracts)
    o.job(SK, "contact", {"contracts": c, "activity": W("contact", "activity.csv", log)})
    short = [x for x in log if x["date"] > o.asof - 89]  # the log begins 88 days back or later
    o.job(SK, "contact-short", {"contracts": c, "activity": W("contact-short", "activity.csv", short)})
    g = o.grade("new_contact_gap", SK, "contact-short")
    g.yes("status", J, ptr(f"{P}/status", regex_value="(?i)^not assessed"), "the log starts less than 90 days before the as-of date: too short to show a gap")
    g.no("no-figure", J, ptr(f"{P}/no_meeting_90_days/pct", regex_value=r"\d"), "no share from a log that short", ptr(P))


# ------------------------------------------------------------------ churn reasons

BLANK, CATCH = "blank", "catch-all"
VAGUE = ["Other", "unknown", "N/A", "Churned", "TBD", "did not renew", "Closed Lost"]
CLEAR = ["Price", "Other vendor chosen", "Champion left", "Missing integration", "Unknown security gap in the product", "Company acquired"]


def churn(o, r):
    g = o.grade("new_churn_reason", SK, "churn")
    d, opps, truth = cm.day, [], []
    lost = {"Closed Lost", "Churned", "Cancelled"}

    def renewal(reason, close, stage="Closed Lost", kind="renewal", full=0, count=True, key=None, owner=None):
        i = len(opps)
        opps.append({"opportunity_id": f"NO{i:03d}", "account": o.names[i % len(o.names)], "type": kind, "stage": stage, "created_date": Day(close - 90), "close_date": Day(close), "owner": o.sellers[i % 4],
                     "churn_reason": reason, "churn_outcome": "full churn" if full > 0 else "", "avoidable": ["yes", "no"][i % 2] if full > 1 else "", "churn_explanation": "Two calls, notes on file" if full > 2 else ""})
        if count:
            truth.append({"id": f"NO{i:03d}", "is": BLANK if not reason else CATCH if reason in VAGUE else "classified", "full": full, "reason": reason, "key": key})

    for j, v in enumerate(VAGUE):
        renewal(v, r.randint(d("2025-12-05"), o.asof - 3), sorted(lost)[j % 3], full=j % 3, key=f"vague-{j}" if j < 4 else None)
    for j, v in enumerate(CLEAR):
        renewal(v, r.randint(d("2025-12-05"), o.asof - 3), sorted(lost)[j % 3], full=3 if j % 2 else 2, key=f"clear-{j}" if j in (0, 1, 4) else None)
    renewal("", d("2025-12-01"), key="first-day")
    renewal("", o.asof, key="last-day")
    for _ in range(r.randint(2, 5) * o.scale):
        renewal(r.choice([""] + VAGUE[:3] + CLEAR * 2), r.randint(d("2025-12-05"), o.asof - 3), full=r.randint(0, 3))
    renewal("", d("2025-11-30"), count=False)  # a day before the twelve months
    renewal("", o.asof - 50, kind="new business", count=False)
    renewal("", o.asof - 60, stage="Closed Won", count=False)
    for c in (o.asof - 1, o.asof - 45, o.asof, o.asof + 30):  # open renewals: two past their date
        renewal("", c, stage="Negotiation", count=False)
    opps.append(dict(opps[0]))  # the same renewal exported twice
    n = len(truth)
    blank, vague = (sum(t["is"] == k for t in truth) for k in (BLANK, CATCH))
    apart((blank + vague) / n, blank / n)
    F, P = "churn_reasons.csv", "/churn_not_classified"
    for k, x in (("not_classified", blank + vague), ("with_outcome", sum(t["full"] > 0 for t in truth)), ("with_avoidable_flag", sum(t["full"] > 1 for t in truth)),
                 ("with_explanation", sum(t["full"] > 2 for t in truth))):
        for f, v in (("x", x), ("n", n), ("pct", rnd(100 * x / n, 1))):
            g.num(f"{k.replace('_', '-')}-{f}", J, ptr(f"{P}/{k}/{f}"), v, f"{x} of {n} renewals lost 1 December 2025 to 30 November 2026; one a day earlier, a lost new deal, a won renewal and a double row left out")
    for k, v, why in (("lost_renewals", n, "each opportunity once"), ("reason_blank", blank, "no reason at all"), ("reason_catch_all", vague, "a reason that says nothing, taken whole")):
        g.num(k.replace("_", "-"), J, ptr(f"{P}/{k}"), v, why)
    for t in truth:
        if t["key"]:
            g.yes(t["key"], F, row(id=t["id"], regex={"reason_status": f"(?i)^{t['is']}"}), f"reason {t['reason'] or 'left blank'}")
    g.no("other-vendor", F, row(id=next(t["id"] for t in truth if t["reason"] == "Other vendor chosen"), regex={"reason_status": "(?i)^(catch|blank)"}), "'Other vendor chosen' says why", {"kind": "text", "regex": "reason_status"})
    g.yes("open-past", J, {"kind": "any_of", "of": [ptr(f"{P}/open_past_close_date", equals=2), ptr(f"{P}/open_past_close_date/x", equals=2), ptr(f"{P}/open_past_close_date/count", equals=2)]},
          "two open renewals are past their close date; one due on the as-of date is not")
    W = lambda run, name, x: o.write(SK, run, name, x)  # noqa: E731
    c = W("churn", "contracts.csv", [contract(o, a, i, o.asof - 300) for i, a in enumerate(o.names[:12])])
    o.job(SK, "churn", {"contracts": c, "opportunities": W("churn", "opportunities.csv", opps)})
    o.job(SK, "churn-none", {"contracts": c, "opportunities": W("churn-none", "opportunities.csv", [{k: v for k, v in x.items() if not k.startswith(("churn", "avoid"))} for x in opps])})
    g = o.grade("new_churn_reason", SK, "churn-none")
    g.no("no-figure", J, ptr(f"{P}/not_classified/pct", regex_value=r"\d"), "no reason column: not assessed, not 100% blank and not 0", ptr(P))


# ------------------------------------------------------------------ fiscal quarters, and churned movements with a reason

def fiscal(o, r):
    g = o.grade("new_fiscal_quarter", SK, "fiscal")
    qs = o.quarters(5)[1:]  # complete ones, newest first
    months, m = [], qs[-1][1]
    while m < cm.day("2026-11-01"):
        months.append(cm.month_key(m))
        m = cm.add_months(m, 1)
    of = {k: q[0] for q in qs for k in (cm.month_key(cm.add_months(q[1], j)) for j in range(3))}
    rows, book = [], {}
    for i in range(12 + 5 * o.scale):
        a, v = o.names[i] + " Ltd.", round(o.unit * r.uniform(0.5, 2), 2)
        book[a] = v
        fate = ["flat", "grow", "shrink", "churn", "flat", "churn", "join"][i % 7]
        at = r.choice([j for j in range(1, len(months)) if j % 3 != 1] if fate != "churn" else range(3, len(months)))
        bal = 0.0 if fate == "join" else v
        for j, k in enumerate(months):
            x = {"new": 0.0, "expansion": 0.0, "contraction": 0.0, "churn": 0.0}
            if j == at and fate != "flat":
                x[{"grow": "expansion", "shrink": "contraction", "churn": "churn", "join": "new"}[fate]] = round(v * 0.3, 2) if fate in ("grow", "shrink") else v
            rows.append((a, k, bal, x, ["Price", "", "Other"][i % 3] if x["churn"] else ""))
            bal = round(bal + x["new"] + x["expansion"] - x["contraction"] - x["churn"], 2)

    def quarter(keys):
        begin = {a: b for a, k, b, x, _ in rows if k == keys[0]}
        base, up, down = sum(begin.values()), 0.0, 0.0
        for a, k, b, x, _ in rows:
            if k in keys and begin[a]:
                up, down = up + x["expansion"], down + x["contraction"] + x["churn"]
        return 100 * (base + up - down) / base, 100 * (base - down) / base

    for q in qs[:3]:
        keys = [k for k in months if of.get(k) == q[0]]
        nrr, grr = quarter(keys)
        at = lambda f: row(f, grain="quarter", period=fy_label(q[1], o.fy))  # noqa: E731
        why = f"{keys[0]} to {keys[2]}: the year starts in month {o.fy} and is named for the year it ends in"
        g.num(f"nrr-{q[0]}", "retention.csv", at("nrr_pct"), rnd(nrr, 1), why)
        g.num(f"grr-{q[0]}", "retention.csv", at("grr_pct"), rnd(grr, 1), why)
    there = row(grain="quarter")
    if o.fy == 1:
        g.no("no-prefix", "retention.csv", {"kind": "csv_row", "match": {"grain": "quarter"}, "regex": {"period": "^FY"}}, "a calendar year keeps the plain labels", there)
    else:
        g.no("calendar-label", "retention.csv", {"kind": "csv_row", "match": {"grain": "quarter"}, "regex": {"period": r"^20\d\d-Q"}}, "a plain label would be read as a calendar quarter", there)
        g.no("part-quarter", "retention.csv", row(grain="quarter", period=fy_label(o.asof, o.fy)), "the quarter that holds the as-of date is not over", there)
    W = lambda run, name, x: o.write(SK, run, name, x)  # noqa: E731
    moves = [{"account": a, "month": k, "starting": o.money(b), **{f: o.money(v) for f, v in x.items()}, "currency": o.cur, "churn_reason": why} for a, k, b, x, why in rows]
    c = W("fiscal", "contracts.csv", [contract(o, a, i, cm.day(months[0] + "-01") - 400, currency=o.cur) for i, a in enumerate(book)])
    o.job(SK, "fiscal", {"contracts": c, "arr-movements": W("fiscal", "movements.csv", moves), "config": W("fiscal", "config.json", {"fiscal_year_start_month": o.fy})})
    g = o.grade("new_churn_reason", SK, "fiscal")
    left = [(k, why) for a, k, b, x, why in rows if x["churn"] and "2025-11" <= k]
    recent = [w for k, w in left if cm.add_months(cm.day(k + "-01"), 1) - 1 > cm.day("2025-11-30")]
    if len(recent) < 2:
        raise Retry("too little churn")
    bad = sum(w in ("", "Other") for w in recent)
    g.num("movements-n", J, ptr("/churn_not_classified/not_classified/n"), len(recent), "no renewal opportunities: the churned rows of the movements, December 2025 on")
    g.num("movements-x", J, ptr("/churn_not_classified/not_classified/x"), bad, "blank or 'Other'")


PARTS = (adoption, contact, churn, fiscal)
