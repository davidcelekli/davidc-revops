"""New demand outputs: lead stage conversion by cohort, and the use of enablement content."""
import common as cm
from ext.new_common import Day, Retry, apart, first, last, row, wilson

# ------------------------------------------------------------------ lead stage conversion

NAMES = ("lead_id", "email", "domain", "created_at", "mql_at", "hand_raise", "source", "owner", "accepted_at", "sql_at", "sqo_at")


def leads(o, r):
    SK, F = "lead-lifecycle", "stage_conversion.csv"
    g = o.grade("new_lead_conversion", SK, "leads")
    rows, meetings, truth = [], [], []
    sources = ["Webinar", "Paid search", "Referral"]

    def lead(mql=None, sal=None, sql=None, sqo=None, hand=False, created=None, meet=None, source=None, why=None):
        """Every time as days before the as-of date."""
        i = len(rows)
        day = lambda k: None if k is None else Day(o.asof - k)  # noqa: E731
        made = created if created is not None else mql + (i % 3) if mql is not None else 200
        src = r.choice(sources) if source is None else source
        rows.append({"lead_id": f"NL{i:04d}", "email": f"buyer{i}@nl{i}-{cm.sha(o.slug)[:4]}.example", "domain": f"nl{i}-{cm.sha(o.slug)[:4]}.example", "created_at": day(made), "mql_at": day(mql), "hand_raise": "yes" if hand else "no", "source": src,
                     "owner": o.sellers[i % 4], "accepted_at": day(sal), "sql_at": day(sql), "sqo_at": day(sqo)})
        if meet is not None:
            meetings.append({"meeting_id": f"NM{len(meetings):03d}", "lead_id": f"NL{i:04d}", "sdr": o.sellers[4], "ae": o.sellers[0], "held_at": day(meet + 1), "outcome": "held", "accepted_at": day(meet)})
        enter = mql if mql is not None else made if hand else None
        truth.append({"source": src or "(blank)", "MQL->SAL": (enter, sal), "SAL->SQL": (sal, sql), "SQL->SQO": (sql, sqo if sqo is not None else meet)})

    for _ in range(o.scale * 30 + r.randint(25, 45)):  # the usual path, some too young to judge
        mql = r.choice([r.randint(95, 330), r.randint(95, 330), r.randint(5, 85)])
        sal = mql - r.randint(0, 30) if r.random() < 0.7 else None
        sql = sal - r.randint(1, 60) if sal is not None and r.random() < 0.6 else None
        sqo = sql - r.randint(1, 60) if sql is not None and r.random() < 0.5 else None
        sal, sql, sqo = (x if x is not None and x >= 0 else None for x in (sal, sql, sqo))
        if sal is None:
            sql = sqo = None
        if sql is None:
            sqo = None
        lead(mql, sal, sql, sqo)
    for mql, sal in ((200, 110), (200, 109), (91, 60), (89, 60), (150, 151)):  # day 90 counts, day 91 doesn't; a window still open; accepted before it was an MQL
        lead(mql, sal, source="Referral", created=220)
    lead(None, 170, 150, 140, hand=True, created=180)  # a hand-raiser enters on the day it came in
    for _ in range(3):
        lead(None, None, created=160)  # neither an MQL nor a hand-raiser: not in the first step
    for _ in range(2 + o.scale):
        lead(190, 180, 170, None, meet=r.randint(100, 160))  # the AE accepted the meeting: that is the SQO
    lead(190, 180, 170, None, meet=75)  # 95 days later
    for _ in range(3):
        lead(r.randint(100, 300), None, source="")

    def rate(step, source):
        mine = [t[step] for t in truth if source in ("all", t["source"]) and t[step][0] is not None and t[step][0] >= 90]
        return sum(b is not None and 0 <= a - b <= 90 for a, b in mine), len(mine)

    ever = [t["SAL->SQL"] for t in truth if t["SAL->SQL"][0] is not None]
    apart(rate("SAL->SQL", "all")[0] / rate("SAL->SQL", "all")[1], sum(b is not None for a, b in ever) / len(ever))
    for step in ("MQL->SAL", "SAL->SQL", "SQL->SQO"):
        for src in ["all"] + sources + ["(blank)"]:
            k, n = rate(step, src)
            if not n:
                continue
            at = lambda f: row(f, step=step, source=src)  # noqa: E731
            tag = f"{step.replace('->', '-')}-{src.strip('()').replace(' ', '-')}"
            why = f"{k} of the {n} leads that entered {step[:3]} at least 90 days ago got to {step[5:]} within 90 days, both ends in"
            g.num(f"{tag}-n", F, at("entered"), n, why)
            g.num(f"{tag}-k", F, at("converted"), k, why)
            g.num(f"{tag}-rate", F, at("conversion_rate"), round(k / n, 4), why)
            if src == "all" or n < 20:
                g.yes(f"{tag}-sample", F, row(step=step, source=src, regex={"small_sample": "(?i)^(yes|true)$" if n < 20 else "(?i)^(no|false|)$"}), f"{n} leads, the line is 20")
    there = row(step="MQL->SAL", source="all")
    g.no("mal", F, {"kind": "csv_row", "match": {"source": "all"}, "regex": {"step": "^MAL", "conversion_rate": r"\d"}}, "no time for entering MAL in the files: not assessed", there)
    W = lambda run, name, x, c=None: o.write(SK, run, name, x, c)  # noqa: E731
    o.job(SK, "leads", {"leads": W("leads", "leads.csv", rows, NAMES), "meetings": W("leads", "meetings.csv", meetings)})
    # nothing recorded after the MQL
    o.job(SK, "leads-bare", {"leads": W("leads-bare", "leads.csv", [{k: v for k, v in x.items() if k not in ("accepted_at", "sql_at", "sqo_at")} for x in rows])})
    g = o.grade("new_lead_conversion", SK, "leads-bare")
    for step in ("MQL->SAL", "SAL->SQL", "SQL->SQO"):
        g.no(step.replace("->", "-"), F, row(step=step, source="all", regex={"conversion_rate": r"^0(\.0+)?$"}), "no column for the later stage: not assessed, never a rate of 0", {"kind": "text", "regex": "conversion_rate"})

    # the wiki counts a lead that skipped a stage as passing through it, or the later rate is too high
    extra, n = [], 34 + 4 * o.scale
    sal_sql = []
    for i in range(n):
        mql = r.randint(170, 300)
        skipped = i % 3 == 0
        sal = mql - r.randint(1, 20)
        sql = sal - r.randint(1, 30) if skipped or i % 3 == 1 and i % 2 else None
        extra.append({**rows[0], "lead_id": f"NK{i:04d}", "email": f"b{i}@nk{i}-{cm.sha(o.slug)[:4]}.example", "domain": f"nk{i}-{cm.sha(o.slug)[:4]}.example", "created_at": Day(o.asof - mql), "mql_at": Day(o.asof - mql), "hand_raise": "yes" if skipped else "no", "source": "Webinar",
                      "accepted_at": None if skipped else Day(o.asof - sal), "sql_at": None if sql is None else Day(o.asof - sql), "sqo_at": None})
        sal_sql.append((skipped, sql is not None))
    o.job(SK, "leads-skipped", {"leads": W("leads-skipped", "leads.csv", extra, NAMES)})
    g = o.grade("new_lead_skipped_stage", SK, "leads-skipped")
    k = sum(b for _, b in sal_sql)
    other = sum(b for s, b in sal_sql if not s) / sum(not s for s, _ in sal_sql)
    apart(k / n, other)
    at = lambda f: row(f, step="SAL->SQL", source="all")  # noqa: E731
    why = f"{sum(s for s, _ in sal_sql)} hand-raisers went straight to SQL and count as having passed SAL: {k} of {n}; without them the rate reads {other:.4f}"
    g.num("entered", F, at("entered"), n, why)
    g.num("rate", F, at("conversion_rate"), round(k / n, 4), why)


# ------------------------------------------------------------------ enablement content

def content(o, r):
    SK, J, F = "win-loss", "win_loss_summary.json", "content_usage.csv"
    g = o.grade("new_content_usage", SK, "content")
    qs = o.quarters(4)[1:]  # the four full quarters, newest first
    begin, end = qs[-1][1], qs[0][2]
    rivals = sorted({x["competitor"] for x in o.w["opportunities"] if x.get("competitor")})[:3]
    rivals += ["Brightwold", "Orrimoor", "Quessant"][:3 - len(rivals)]
    people = [{"person": n, "role": "Account Executive", "start_date": None, "end_date": None} for n in o.sellers[:min(9, 5 + o.scale)]]
    spare = [n for n in o.sellers if n not in {p["person"] for p in people}]
    coach, author = spare[0], spare[1]
    month_end, month_start = last("2026-10"), first("2026-10")
    starts = [cm.add_months(month_end, -1), cm.add_months(month_end, -2) - 3, cm.add_months(month_end, -3) - 5, cm.add_months(month_end, -11) + 2, cm.add_months(month_end, -12) - 4]
    for i, p in enumerate(people):
        p["start_date"] = Day(starts[i] if i < len(starts) else month_end - r.randint(500, 1500))
    reps = people + [{"person": coach, "role": "Sales Enablement Manager", "start_date": Day(month_end - 800), "end_date": None}, {"person": author, "role": "Account Executive", "start_date": Day(month_end - 900), "end_date": Day(month_end)},
                     {"person": spare[2], "role": "Account Executive", "start_date": Day(month_end + 1), "end_date": None}]  # left on the last day; starts the day after
    pages = [{"content_id": f"NB{i}", "title": f"Against {c}", "type": "battlecard", "competitor": c, "owner": author, "status": "live", "published": Day(begin - 200)} for i, c in enumerate(rivals[:2])]
    switch = qs[1][1] + 20  # the third rival's page came out during the window
    pages.append({"content_id": "NB2", "title": f"Against {rivals[2]}", "type": "battlecard", "competitor": rivals[2], "owner": author, "status": "live", "published": Day(switch)})
    pages.append({"content_id": "NB9", "title": f"Against {rivals[0]}, old", "type": "battlecard", "competitor": rivals[0], "owner": author, "status": "archived", "published": Day(begin - 900)})
    for i in range(6 + 2 * o.scale):
        pages.append({"content_id": f"NG{i:02d}", "title": f"Guide {i}", "type": ["playbook", "SOP", "video"][i % 3], "competitor": "", "owner": author if i % 2 else coach, "status": ["live", "published", ""][i % 3], "published": Day(begin - 100 - i)})
    pages.append({"content_id": "NGR", "title": "Retired guide", "type": "playbook", "competitor": "", "owner": author, "status": "retired", "published": Day(begin - 900)})
    opps, opens, truth = [], [], []

    def see(page, who, day, deal=""):
        opens.append({"content_id": page, "person": who, "date": Day(day), "opportunity_id": deal})

    def deal(rival, close, status, act=None, page=None, kind="new business", counts=True):
        i = len(opps)
        oid, who = f"NW{i:03d}", people[i % len(people)]["person"]
        opps.append({"opportunity_id": oid, "account": o.names[i % len(o.names)], "stage": "Closed Won" if status == "won" else "Closed Lost", "status": status, "close_date": Day(close), "created_date": Day(close - 80), "loss_reason": "" if status == "won" else "No decision" if status == "no decision" else "Price",
                     "competitor": rival, "segment": "Mid-market", "type": kind, "amount": o.money(o.unit), "currency": o.cur, "owner": who})
        card = f"NB{rivals.index(rival)}" if rival in rivals else None
        if act == "used":
            see(card, who, close - r.randint(1, 40), oid)
            if i % 3 == 0:
                see(card, who, close - 41, oid)
        elif act == "on the day":
            see(card, who, close, oid)
        elif act == "after":
            see(card, who, close + 1, oid)
        elif act == "owner":
            see(card, author, close - 5, oid)
        elif act == "coach":
            see(card, coach, close - 5, oid)
        elif act == "old page":
            see("NB9", who, close - 5, oid)
        elif act == "other rival":
            see("NB1" if card != "NB1" else "NB0", who, close - 5, oid)
        elif act == "no deal named":
            see(card, who, close - 5)
        elif act == "a guide":
            see("NG00", who, close - 5, oid)
        if counts and card:
            truth.append({"id": oid, "rival": rival, "close": close, "used": act in ("used", "on the day"), "available": rival != rivals[2] or close >= switch, "won": status == "won"})

    acts = ["on the day", "after", "owner", "coach", "other rival", "no deal named", "a guide"]
    outcome = lambda: r.choice(["won", "lost", "lost", "won", "no decision"])  # noqa: E731
    for j, act in enumerate(acts):
        deal(rivals[j % 2], r.randint(begin + 15, end - 5), outcome(), act)
    deal(rivals[0], r.randint(begin + 15, end - 5), "lost", "old page")
    for _ in range(26 + 14 * o.scale):
        deal(r.choice(rivals + [rivals[0], ""]), r.randint(begin + 45, end), outcome(), None)
        if opps[-1]["competitor"] and r.random() < 0.45:
            t, x = truth[-1], opps[-1]
            if t["available"] and (t["rival"] != rivals[2] or t["close"] > switch + 41):
                t["used"] = True
                see(f"NB{rivals.index(t['rival'])}", x["owner"], t["close"] - r.randint(1, 40), x["opportunity_id"])
    deal(rivals[0], begin, "won", None)  # the first and the last day of the window are in it, the days outside are not
    deal(rivals[0], end, "lost", "used")
    deal(rivals[0], begin - 1, "won", None, counts=False)
    deal(rivals[0], end + 1, "won", "used", counts=False)
    deal(rivals[2], switch - 1, "lost", None)  # closed the day before its page came out: no page to use
    two = [qs[1][1], qs[0][2]]  # two quarters of the library
    guides = [p["content_id"] for p in pages if p["content_id"].startswith("NG") and p["content_id"] != "NGR"]
    for i, gid in enumerate(guides[:-2]):
        if i % 2 == 0:
            see(gid, people[i % len(people)]["person"], r.randint(two[0] + 1, two[1] - 1))
        elif i % 4 == 1:
            see(gid, people[0]["person"], two[0] - 1)  # the day before the two quarters
    see(guides[-1], coach, two[1] - 20)  # opened by enablement itself
    see(guides[-2], "someone", o.asof + 4)  # a date in the future
    see("NZZZ", people[0]["person"], two[1] - 9)  # not in the library
    see(guides[0], people[1]["person"], begin - 30)  # the log begins before the window
    if sum(t["used"] for t in truth) < 5:
        raise Retry("little use")
    # reach in October: some reps open a page, one only on 1 November
    for i, p in enumerate(people):
        if i % 3 == 0:
            see(guides[0], p["person"], month_start + 4 * (i % 5))
            if i == 0:
                see(guides[0], p["person"], month_start)
    see(guides[0], people[1]["person"], month_end + 1)
    r.shuffle(opens)
    live = {p["content_id"]: p for p in pages if p["status"] not in ("archived", "retired")}
    valid = [x for x in opens if x["content_id"] in {p["content_id"] for p in pages} and x["date"] <= o.asof and x["person"] != coach and x["person"] != next(p["owner"] for p in pages if p["content_id"] == x["content_id"])]
    reach = {x["person"] for x in valid if month_start <= x["date"] <= month_end}
    used_pages = {x["content_id"] for x in valid if two[0] <= x["date"] <= two[1] and x["content_id"] in live}

    def share(tag, measure, group, period, k, n, note):
        at = lambda f: row(f, {"measure": f"(?i){measure}", **({"group": f"(?i)^{group}$"} if group else {}), **({"period": period} if period else {})})  # noqa: E731
        g.num(f"{tag}-used", F, at("used"), k, note)
        g.num(f"{tag}-base", F, at("base"), n, note)
        g.num(f"{tag}-share", F, at("share"), round(k / n, 4), note)
        if n >= 8 and wilson(k, n)[0] > 0.05:
            g.num(f"{tag}-low", F, at("low"), round(wilson(k, n)[0], 4), "95% Wilson interval")

    base = [t for t in truth if t["available"]]
    apart(sum(t["used"] for t in base) / len(base), sum(t["used"] for t in base) / len(truth), 0.006)
    note = "closed deals with a live page on their competitor; opened by a rep, from that deal, up to the close date"
    share("window", "deal", "all", f"^(FY)?{qs[-1][0]} to (FY)?{qs[0][0]}$", sum(t["used"] for t in base), len(base), note)
    for q in qs:
        mine = [t for t in base if q[1] <= t["close"] <= q[2]]
        if mine:
            share(q[0], "deal", "all", f"^(FY)?{q[0]}$", sum(t["used"] for t in mine), len(mine), note)
    for j, c in enumerate(rivals):
        mine = [t for t in base if t["rival"] == c]
        share(f"rival-{j}", "deal", c, None, sum(t["used"] for t in mine), len(mine), f"{note}; {c} over the window")
    share("library", "library", None, None, len(used_pages), len(live), "live pages opened in the last two full quarters; archived and retired pages are in neither side")
    share("reach", "reach", "all", None, len({p["person"] for p in people} & reach), len(people), "active reps who opened a page in October; enablement, a rep who left on the 31st and one who starts in November left out")
    for c in guides[-2:]:
        g.yes(f"never-{c}", J, {"kind": "any_of", "of": [{"kind": "json_contains", "pointer": "/content_usage/never_opened", "value": v} for v in (c, c.lower())]}, "opened only by enablement staff or on a date in the future")
    W = lambda run, name, x: o.write(SK, run, name, x)  # noqa: E731
    conf = {"fiscal_year_start_month": o.fy}
    files = {"opportunities": W("content", "opportunities.csv", opps), "content": W("content", "content.csv", pages), "config": W("content", "config.json", conf)}
    o.job(SK, "content", {**files, "content-opens": W("content", "content_opens.csv", opens), "reps": W("content", "reps.csv", reps)})
    # a log that begins inside the window, and opens that name no deal
    young = [x for x in opens if x["date"] >= two[0] + 5]
    o.job(SK, "content-short", {**files, "content-opens": W("content-short", "content_opens.csv", young), "reps": W("content", "reps.csv", reps)})
    g = o.grade("new_content_usage", SK, "content-short")
    early = row(None, {"measure": "(?i)deal", "group": "(?i)^all$", "period": f"^(FY)?{qs[3][0]}$"})
    g.yes("status", F, {**early, "regex": {**early["regex"], "status": "(?i)^not assessed"}}, "the log begins after this quarter did")
    g.no("no-figure", F, {**early, "regex": {**early["regex"], "share": r"\d"}}, "no log for this quarter: no share, and never 0", {"kind": "text", "regex": "measure"})
    g.no("library", F, {"kind": "csv_row", "match": {}, "regex": {"measure": "(?i)library", "share": r"\d"}}, "the log begins after the two quarters did", {"kind": "text", "regex": "measure"})
    o.job(SK, "content-no-deal", {**files, "content-opens": W("content-no-deal", "content_opens.csv", [{k: v for k, v in x.items() if k != "opportunity_id"} for x in opens])})
    g = o.grade("new_content_usage", SK, "content-no-deal")
    g.no("no-figure", F, {"kind": "csv_row", "match": {"group": "all"}, "regex": {"measure": "(?i)deal", "share": r"\d"}}, "no open names a deal: page views alone can't show it", {"kind": "text", "regex": "measure"})


PARTS = (leads, content)
