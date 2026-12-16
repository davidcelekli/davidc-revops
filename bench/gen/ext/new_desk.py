"""New deal-desk outputs: quote turnaround, booking accuracy, non-standard deal share and quote data integrity."""
import datetime as dt

import common as cm
from ext.new_common import Day, Money, Retry, YES, apart, business_hours, median, na, p90, ptr, rnd, row, wilson

S, SK = "deal_desk_summary.json", "deal-desk"
POLICY = {"tiers": [{"max_discount": 10, "approver": "none"}, {"max_discount": 20, "approver": "Manager"}, {"max_discount": 100, "approver": "CFO"}],
          "term_min": 12, "term_max": 36, "standard_uplift_pct": 5, "standard_payment_terms": ["net_30", "annual_upfront"]}
PLANS = {"Plan A": 0.4, "Plan B": 0.7, "Plan C": 1, "Plan D": 1.5, "Plan E": 2.1, "Plan F": 2.8}  # list price in median deals


def coded(v, cur):
    """The deals file has no currency column: the code stands in the amount, and an amount without one names no currency."""
    return Money(v, cur, coded=True)


def price(o, plan):
    return float(round(o.unit * PLANS[plan], -2))


def at(day, hour, minute=0):
    return dt.datetime.combine(cm.D0 + dt.timedelta(days=int(day)), dt.time(hour, minute))


def stamp(t, zone=""):
    return "" if t is None else t.isoformat(sep=" ", timespec="minutes") + zone


def period(o):
    """The last full fiscal quarter, as the two dates a policy takes."""
    q = next(x for x in o.quarters(2) if x[2] < o.asof)
    return q, {"metrics_from": cm.iso(q[1]), "metrics_to": cm.iso(q[2]), "fiscal_year_start_month": o.fy}


def deal(o, i, name, cur, close, net, **kw):
    """One won, clean deal line unless kw says otherwise."""
    return {"deal_id": name, "account": o.names[i % len(o.names)], "rep": o.sellers[i % 4], "segment": "Mid-market", "status": "won", "close_date": Day(close), "product": "Plan C", "quantity": 1,
            "list_price": coded(net, cur), "net_price": coded(net, cur), "discount_pct": 0, "term_months": 12, "payment_terms": "Net 30", "contract_start": Day(close + 1), "uplift_pct": 5,
            "nonstandard_terms": "", "approver_role": "", "approved_at": "", "discount_reason": "volume", "currency": cur, **kw}


def book(o):
    recurring = [{"product": p, "unit": "year", "list_price": coded(price(o, p), o.cur), "charge_type": "recurring"} for p in PLANS]
    return recurring + [{"product": "Implementation", "unit": "project", "list_price": coded(0.2 * o.unit, o.cur), "charge_type": "one-time"}]


def deal_rows(deals):
    return [{k: v for k, v in d.items() if k != "currency"} for d in deals]


# ------------------------------------------------------------------ quote turnaround

def clock(r, start, length):
    """`length` of office time after `start`, in steps of six minutes, as a wall-clock time inside office hours."""
    t, left = start, length
    while left > 0 or t.weekday() > 4 or not 9 <= t.hour < 17:
        if t.weekday() < 5 and 9 <= t.hour < 17:
            left -= 1
        t += dt.timedelta(minutes=6)
        if left <= 0 and t.weekday() < 5 and 9 <= t.hour < 17:
            break
    return t


def turnaround(o, r):
    g = o.grade("new_quote_turnaround", SK, "turnaround")
    q, pol = period(o)
    n_basic, n_complex = [(12, 11), (12, 21), (22, 21), (32, 31)][o.scale - 1]  # with the edge cases every group has an odd count, so a median is one quote's hours
    monday = q[1] + 7 + (4 - (q[1] + 7)) % 7
    quotes, deals = [], []

    def quote(qid, did, kind, created, build, wait=None, ready_first=True, sent_after=1, zone="", **kw):
        """Building time runs before and after the approval; the approval may end before or after the quote is ready."""
        asked = approved = None
        if wait is None:
            ready = clock(r, created, build)
            end = ready
        else:
            head = max(1, build // 2)
            asked = clock(r, created, head)
            approved = clock(r, asked, wait)
            end = approved if ready_first else clock(r, approved, max(1, build - head))
            ready = asked if ready_first else end
        sent = end + dt.timedelta(days=sent_after, hours=1)
        row_ = {"quote_id": qid, "deal_id": did, "created_at": stamp(created, zone), "request_type": kind, "approval_requested_at": stamp(asked, zone), "approved_at": stamp(approved, zone),
                "ready_at": stamp(ready, zone), "sent_at": stamp(sent, zone), "status": "Sent", "revision": "", "test_quote": "", "currency": o.cur, **kw}
        quotes.append(row_)
        if did not in {d["deal_id"] for d in deals}:
            deals.append(deal(o, len(deals), did, o.cur, q[2], o.unit))
        total = business_hours(created, end)
        w = business_hours(asked, approved) if asked else None
        return {"id": qid, "deal": did, "kind": kind, "total": total, "wait": w, "build": total - (w or 0), "calendar": (end - created).total_seconds() / 3600, "sent": sent, "row": row_}

    good = []
    kinds = ["Basic"] * n_basic + ["Complex"] * n_complex + ["Renewal"] * 3
    r.shuffle(kinds)
    waits = {i for i, k in enumerate(kinds) if k == "Complex"} | {kinds.index("Basic"), kinds.index("Renewal")}
    room = max(1, (q[2] - monday - 30) // 1)
    for i, kind in enumerate(kinds):
        day = monday + r.randrange(0, room)
        hour = r.choice([7, 9, 10, 11, 13, 14, 15, 16, 16, 19])  # before opening and after closing too
        minute = 6 * r.randrange(10)
        long_ = kind == "Complex"
        good.append(quote(f"NQ{i:03d}", f"ND{i:03d}", kind, at(day, hour, minute), r.randint(*((25, 160) if long_ else (3, 40))), r.randint(10, 120) if i in waits else None, r.random() < 0.5,
                          zone="+05:30" if i == 2 else ""))
    # a second quote drawn up while the first was still a draft is a quote of its own, not a revision
    twin = good[4]
    twin["row"]["sent_at"] = stamp(twin["sent"] + dt.timedelta(days=6))
    twin["sent"] += dt.timedelta(days=6)
    start = at((twin["sent"] - dt.timedelta(days=5)).toordinal() - cm.D0.toordinal(), 10, 0)
    extra = quote("NQ900", twin["deal"], "Basic", start, r.randint(3, 20))
    if extra["sent"] > twin["sent"]:
        raise Retry("the twin went out later")
    good.append(extra)
    # edges of the period: sent on its first and last day counts, the days outside do not
    edge_in = quote("NQ901", "NDE1", "Basic", at(q[1] - 3, 10), 6)
    edge_out = quote("NQ902", "NDE2", "Basic", at(q[2] - 60, 10), 900)
    edge_last = quote("NQ903", "NDE3", "Basic", at(q[2] - 9, 10), 12)
    edge_before = quote("NQ904", "NDE4", "Basic", at(q[1] - 45, 10), 900)
    for x, day in ((edge_in, q[1]), (edge_last, q[2]), (edge_out, q[2] + 1), (edge_before, q[1] - 1)):
        x["sent"] = at(day, 18)
        x["row"]["sent_at"] = stamp(x["sent"])
        if x["sent"] < dt.datetime.fromisoformat(x["row"]["ready_at"]):
            raise Retry("sent before ready")
    good += [edge_in, edge_last]
    # left out: revisions after sending (one marked, the rest shown by the order of events), drafts, test quotes
    revised = [x for x in good[5:5 + r.randint(2, 2 + o.scale)]]
    for j, x in enumerate(revised):
        created = at((x["sent"] + dt.timedelta(days=1)).toordinal() - cm.D0.toordinal(), 10)
        rev = quote(f"NQ8{j:02d}", x["deal"], x["kind"], created, 700, revision="yes" if j == 0 else "")
        rev["row"]["sent_at"] = stamp(min(rev["sent"], at(q[2], 12)))
    drafts = r.randint(2, 5)
    for j in range(drafts):
        x = quote(f"NQ7{j:02d}", f"NDF{j}", "Basic", at(monday + j, 9), 500)
        x["row"].update(sent_at="", status="Draft")
    tests = r.randint(1, 3)
    for j in range(tests):
        quote(f"NQ6{j:02d}", f"NDT{j}", "Basic", at(monday + j, 9), 600, test_quote="yes")
    if any(x["sent"] > at(q[2], 23) for x in good) or any(dt.datetime.fromisoformat(y["sent_at"]) < dt.datetime.fromisoformat(y["ready_at"]) for y in quotes if y["revision"] == "yes"):
        raise Retry("outside the period")
    bad = {"a created date with no time of day": {"created_at": cm.iso(monday)}, "approval asked for, no approval time": {"approval_requested_at": stamp(at(monday, 11)), "approved_at": ""},
           "one time with a zone, the others without": {"ready_at": stamp(at(monday + 1, 12), "+02:00")}, "ready before it was created": {"created_at": stamp(at(monday + 2, 12))}}
    spoiled = []
    for j, (why, change) in enumerate(bad.items()):
        x = quote(f"NQ5{j:02d}", f"NDB{j}", "Custom", at(monday, 9), 14)
        x["row"].update(change)
        spoiled.append((x["id"], why))

    note = f"{len(good)} quotes sent {cm.iso(q[1])} to {cm.iso(q[2])}; {len(revised)} revisions, {drafts} drafts, {tests} test quotes left out"
    for label, base, mine in (("", "/quote_turnaround/all", good), ("basic-", "/quote_turnaround/by_request_type/Basic", [x for x in good if x["kind"] == "Basic"]),
                              ("complex-", "/quote_turnaround/by_request_type/Complex", [x for x in good if x["kind"] == "Complex"])):
        for part, key, rows in (("all", "total", mine), ("building", "build", mine), ("approval_wait", "wait", [x for x in mine if x["wait"] is not None])):
            xs = [x[key] for x in rows]
            for stat, v in (("n", len(xs)), ("median", median(xs)), ("p90", p90(xs))):
                if part == "all" and stat == "median":
                    apart(v, median([x["calendar"] for x in rows]))
                g.num(f"{label}{part.replace('_', '-')}-{stat}", S, ptr(f"{base}/{stat}" if part == "all" else f"{base}/{part}/{stat}"), v if stat == "n" else rnd(v, 1), f"business hours, {part.replace('_', ' ')}: {note}")
    for tag, p, v, why in (("drafts", "drafts_never_sent", drafts, "quotes with no sent time"), ("revisions", "revisions_after_sending", len(revised), "created after a quote of the same deal had gone out"),
                           ("tests", "test_quotes_left_out", tests, "test quotes")):  # whether a deal whose only sent quote has unreadable times counts in deals_with_a_sent_quote is not written down: findings
        g.num(tag, S, ptr(f"/quote_turnaround/{p}"), v, why)
    F = "quote_turnaround.csv"
    for tag, x in (("no-approval", next(x for x in good if x["wait"] is None)), ("approval", next(x for x in good if x["wait"])), ("offset", good[2]), ("twin", extra), ("first-day", edge_in), ("last-day", edge_last)):
        why = {"offset": "every time carries +05:30: counted on its own clock", "twin": "created before the deal's other quote was sent, so not a revision"}.get(tag, f"{tag} quote")
        g.num(f"row-{tag}", F, row("turnaround_hours", quote_id=x["id"]), round(x["total"], 2), why)
        g.num(f"row-{tag}-building", F, row("building_hours", quote_id=x["id"]), round(x["build"], 2), f"{why}: turnaround less the approval wait")
    for j, (qid, why) in enumerate(spoiled):
        g.no(f"unreadable-{j}", F, row(quote_id=qid, regex={"turnaround_hours": r"\d"}), f"not assessed: {why}", {"kind": "text", "regex": "turnaround_hours"})
    g.no("custom-not-zero", S, ptr("/quote_turnaround/by_request_type/Custom/median", equals=0), "the four quotes of this type have times that give no hours", ptr("/quote_turnaround/all/n"))

    W = lambda n, x: o.write(SK, "turnaround", n, x)  # noqa: E731
    o.job(SK, "turnaround", {"deals": W("deals.csv", deal_rows(deals)), "price-book": W("price_book.csv", book(o)), "quotes": W("quotes.csv", quotes), "policy": W("policy.json", {**POLICY, **pol})})
    i = o.grade("new_quote_integrity", SK, "turnaround")
    i.not_assessed("lines", S, na("/quote_data_integrity/incomplete_quotes"), ptr("/quote_data_integrity/incomplete_quotes/share"), "no file of quote lines")
    i.not_assessed("open", S, na("/quote_data_integrity/missing_quotes/open"), ptr("/quote_data_integrity/missing_quotes/open/share"), "the deals file has no stage")


# ------------------------------------------------------------------ booking accuracy and non-standard deals

ODD = {  # what makes a deal non-standard: (types, columns that differ)
    "band": (["discount_above_band"], {"discount_pct": 17}), "deep": (["discount_above_band"], {"discount_pct": 31}), "terms": (["payment_terms"], {"payment_terms": "Net 60"}),
    "monthly": (["billing_frequency"], {"billing_frequency": "monthly"}), "long": (["term_length_or_ramp"], {"term_months": 48}), "short": (["term_length_or_ramp"], {"term_months": 6}),
    "uplift": (["renewal_or_uplift"], {"uplift_pct": 2}), "redline": (["redlines"], {"redlined": "yes"}), "roadmap": (["roadmap_dependency"], {"nonstandard_terms": "roadmap"}),
    "mfn": (["other_term"], {"nonstandard_terms": "mfn"}), "custom": (["custom_product"], {"product": "Bespoke connector"}),
    "two": (["discount_above_band", "payment_terms"], {"discount_pct": 14, "payment_terms": "Net 90"}), "kept": (["discount_above_band"], {"discount_pct": 18, "type": "renewal", "auto_renewed": "yes", "terms_changed": "yes"})}
FINE = {"limit": {"discount_pct": 10}, "term-12": {"term_months": 12}, "term-36": {"term_months": 36}, "uplift-5": {"uplift_pct": 5}, "no-redline": {"redlined": "no"}, "plain": {}, "upfront": {"payment_terms": "annual upfront"}}
GATES = ["before", "before", "after", "none", "low", "log-no", "log-fixed"]  # how the approval of a non-standard deal went


def booked(o, r):
    q, pol = period(o)
    curs = [o.cur] + o.others[:2]
    deals, logs, truth = [], [], []

    def add(did, kind, change, cur, close, gate=None, **kw):
        plan = r.choice(list(PLANS))
        pct, listed = change.get("discount_pct", 0), price(o, plan)
        net = round(listed * (1 - pct / 100), 2)
        role, when = "", ""
        need = "CFO" if pct > 20 else "Manager"
        if gate in ("before", "log-no", "log-fixed"):
            role, when = "CFO", Day(close - 3)
        elif gate == "after":
            role, when = "CFO", Day(close + 2)
        elif gate == "low":
            role, when = "Manager", Day(close - 3)
        if gate in ("log-no", "log-fixed"):
            for k, verdict in enumerate(["approved", "rejected"] if gate == "log-no" else ["rejected", "approved"]):
                logs.append({"request_id": f"{did}-{k}", "deal_id": did, "level": "Legal", "requested_at": stamp(at(close - 9 + 3 * k, 10)), "decided_at": stamp(at(close - 8 + 3 * k, 12)), "decision": verdict})
        base = {"type": "new business", "billing_frequency": "annual", "redlined": "", "auto_renewed": "", "terms_changed": "", "charge_type": "recurring"}
        x = deal(o, len(truth), did, cur, close, net, **{**base, "product": plan, "approver_role": role, "approved_at": when, **change, **kw})
        x["list_price"], x["net_price"] = coded(listed, cur), coded(net, cur)
        deals.append(x)
        fee = 0.0
        if kind in ("plain", "band", "terms") and r.random() < 0.6:  # a one-time fee is in the contract value, once
            fee = round(0.2 * o.unit, 2)
            deals.append({**x, "product": "Implementation", "list_price": coded(fee, cur), "net_price": coded(fee, cur), "discount_pct": 0, "charge_type": "one-time"})
        truth.append({"id": did, "kind": kind, "cur": cur, "value": net + fee, "close": close, "gate": gate, "need": need, "types": ODD.get(kind, ([],))[0]})

    odd_kinds = list(ODD) + r.choices(list(ODD), k=3 * o.scale)
    fine_kinds = list(FINE) + r.choices(list(FINE), k=r.randint(5, 9) * o.scale)
    plan = [("odd", k) for k in odd_kinds] + [("fine", k) for k in fine_kinds]
    r.shuffle(plan)
    gates = GATES[:]
    r.shuffle(gates)
    turn = 0
    for i, (side, kind) in enumerate(plan):
        gate = None
        if side == "odd":
            gate = gates[turn % len(gates)]
            turn += 1
            if kind == "custom" or (gate == "low" and kind != "deep"):  # a lower approver is only wrong where the CFO is needed
                gate = "before"
            if kind == "deep":
                gate = "low" if o.odd else "before"
        cur = curs[i % len(curs)] if i % 2 else o.cur
        add(f"NB{i:03d}", kind, ODD[kind][1] if side == "odd" else FINE[kind], cur, r.randint(q[1] + 12, q[2] - 10), gate)
    inside = list(truth)
    quiet = r.randint(1, 3)
    for j in range(quiet):  # renewed by itself on the same terms: in no count, whatever its old discount
        add(f"NBR{j}", "auto", {"discount_pct": 25, "type": "renewal", "auto_renewed": "yes", "terms_changed": "no"}, o.cur, q[1] + 20 + j, "none")
    for j, close in enumerate((q[1] - 1, q[2] + 1)):
        add(f"NBO{j}", "outside", {"discount_pct": 30}, o.cur, close, "none")
    add("NBL0", "lost", {"discount_pct": 40, "status": "lost"}, o.cur, q[1] + 25, "none")
    odd = [d for d in inside if d["types"]]
    done = [d for d in odd if d["gate"] in ("before", "log-fixed")]

    g = o.grade("new_nonstandard_share", SK, "booked")
    N = "/non_standard_share"
    share = len(odd) / len(inside)
    apart(share, (len(odd) + quiet) / (len(inside) + quiet), 0.006)
    note = f"{len(odd)} of {len(inside)} won deals; {quiet} renewals on unchanged terms, a lost deal and two closed a day outside the quarter left out"
    g.num("count-k", S, ptr(f"{N}/all/k"), len(odd), note)
    g.num("count-n", S, ptr(f"{N}/all/n"), len(inside), note)
    g.num("count-share", S, ptr(f"{N}/all/share"), round(share, 4), note)
    for cur in dict.fromkeys(d["cur"] for d in inside):
        mine = [d for d in inside if d["cur"] == cur]
        total, part = sum(d["value"] for d in mine), sum(d["value"] for d in mine if d["types"])
        for tag, key, v in (("won", "won", round(total, 2)), ("odd", "non_standard", round(part, 2)), ("share", "share", round(part / total, 4))):
            g.num(f"value-{cur}-{tag}", S, ptr(f"{N}/all/value/{cur}/{key}"), v, f"net contract value in {cur} only: one year and one-time fees")
    if len(curs) > 1:
        g.no("currencies-added", S, ptr(f"{N}/all/value/{o.cur}/won", equals=round(sum(d["value"] for d in inside), 2)), "amounts in other currencies are not added to the home currency", ptr(f"{N}/all/value/{o.cur}/won"))
    for t in sorted({t for d in inside for t in d["types"]}):
        g.num(f"type-{t.replace('_', '-')}", S, ptr(f"{N}/by_type/{t}"), sum(t in d["types"] for d in inside), "a deal can count in several types")
    for j in range(quiet):
        g.yes(f"auto-renewed-{j}", S, {"kind": "json_contains", "pointer": f"{N}/auto_renewed_left_out", "value": f"NBR{j}"}, "renewed by itself on unchanged terms: named as left out")
    A = f"{N}/all/approval_completeness"
    g.num("approved-k", S, ptr(f"{A}/k"), len(done), "every approval needed was given before the close date: not after it, not by a level too low, not turned down by legal in the end")
    g.num("approved-n", S, ptr(f"{A}/n"), len(odd), "the base is the non-standard deals")
    g.num("approved-share", S, ptr(f"{A}/share"), round(len(done) / len(odd), 4), f"{len(done)} of {len(odd)}")
    F = "non_standard_deals.csv"
    seen = set()
    for d in inside:
        if d["types"] and d["kind"] not in seen:
            seen.add(d["kind"])
            g.yes(f"deal-{d['kind']}", F, row(deal_id=d["id"], regex={"non_standard": YES, "types": "(?s)" + "".join(f"(?=.*{t})" for t in d["types"])}), f"won with: {', '.join(d['types'])}")
            if d["gate"] in ("after", "none", "low", "log-no", "log-fixed"):
                want = d["gate"] == "log-fixed"
                why = {"after": "approved two days after the close", "none": "no approval on record", "low": "a manager approved what needs the CFO", "log-no": "legal turned the last request down",
                       "log-fixed": "legal said no first and yes before the close"}[d["gate"]]
                loc = row(deal_id=d["id"], regex={"approvals_complete": YES})
                g.yes(f"approval-{d['kind']}", F, loc, why) if want else g.no(f"approval-{d['kind']}", F, loc, why, row(deal_id=d["id"]))
        if not d["types"] and d["kind"] not in seen:
            seen.add(d["kind"])
            g.no(f"standard-{d['kind']}", F, row(deal_id=d["id"], regex={"non_standard": YES}), {"limit": "10% is the limit itself, and a limit reads up to", "no-redline": "the redlined column says no"}.get(d["kind"], "inside every standard"), row(deal_id=d["id"]))

    # order management's log
    b = o.grade("new_booking_accuracy", SK, "booked")
    checks, marks = [], {}
    fates = ["pass"] * 12 + ["quiet"] * 2 + ["noted"] + ["reject-fixed"] * 3 + ["reject"] * 2
    reasons = ["Missing signature", "Quote and opportunity differ", "Unapproved term"]
    months = {}

    def submit(did, day, result, reason="", fields="", own=""):
        checks.append({"deal_id": did, "submitted_at": stamp(at(day, 11)), "result": result, "reason": reason, "corrected_fields": fields, "self_serve": own})

    pool = inside[:]
    r.shuffle(pool)
    pending, own = pool[2:4], pool[4:6]  # the first two were never submitted: in no count
    for i, d in enumerate(pool[6:]):
        fate = fates[i % len(fates)] if i >= 5 else ["pass", "quiet", "reject-fixed", "reject", "noted"][i]
        day = d["close"] + r.randint(1, 4)
        marks[d["id"]], months[d["id"]] = fate, cm.month_key(day)
        if fate in ("pass", "quiet", "noted"):
            submit(d["id"], day, "Approved with corrections" if fate == "noted" else "Approved", "", "payment terms; start date" if fate == "quiet" else "")
        else:
            submit(d["id"], day, "Rejected", reasons[i % 3])
            if fate == "reject-fixed":
                submit(d["id"], day + 2, "Approved")
    r.shuffle(checks)  # the file's order says nothing about which came first
    for d in pending:
        submit(d["id"], d["close"] + 2, "Pending")
    for d in own:
        submit(d["id"], d["close"] + 2, "Rejected", own="yes")
    submit("NBL0", q[1] + 30, "Rejected", "Missing signature")
    submit("NBO0", q[1] - 1, "Rejected", "Missing signature")  # the first check was before the quarter; the repair is inside it
    submit("NBO0", q[1] + 2, "Approved")
    k, n = sum(f == "pass" for f in marks.values()), len(marks)
    apart(k / n, sum(f != "reject" for f in marks.values()) / n)
    note = f"{k} of {n} passed the first check untouched; a later approval does not repair a failed one"
    B = "/booking_accuracy"
    for tag, p, v in (("k", "k", k), ("n", "n", n), ("share", "share", round(k / n, 4)), ("rejected", "rejected", sum(f.startswith("reject") for f in marks.values())),
                      ("corrected", "corrected", sum(f in ("quiet", "noted") for f in marks.values()))):
        b.num(tag, S, ptr(f"{B}/all/{p}"), v, note + f"; {len(pending)} still pending, {len(own)} self-serve, one lost deal and one first checked before the quarter left out")
    low = wilson(k, n)[0]
    if low > 0.05:
        b.num("ci-low", S, ptr(f"{B}/all/ci_low"), round(low, 4), "95% Wilson interval")
    for m in sorted(set(months.values())):
        mine = [f for d, f in marks.items() if months[d] == m]
        b.num(f"month-{m}-n", S, ptr(f"{B}/by_month/{m}/n"), len(mine), f"first submissions of {m}")
        b.num(f"month-{m}-k", S, ptr(f"{B}/by_month/{m}/k"), sum(f == "pass" for f in mine), f"passed untouched in {m}")
    F = "booking_checks.csv"
    for fate, why in (("quiet", "approved, with two fields corrected on the quiet"), ("reject-fixed", "rejected, then approved")):
        d = next(d for d, f in marks.items() if f == fate)
        b.num(f"row-{fate}", F, row("submissions", deal_id=d), 2 if fate == "reject-fixed" else 1, why)
        if fate == "reject-fixed":
            why_not = next(c["reason"] for c in checks if c["deal_id"] == d and c["result"] == "Rejected")
            b.yes("row-reason", F, row(deal_id=d, reason=why_not), "the reason of the first check is kept")
    W = lambda n_, x: o.write(SK, "booked", n_, x)  # noqa: E731
    files = {"deals": W("deals.csv", deal_rows(deals)), "price-book": W("price_book.csv", book(o))}
    o.job(SK, "booked", {**files, "booking-checks": W("booking_checks.csv", checks), "approval-requests": W("approval_requests.csv", logs),
                         "policy": W("policy.json", {**POLICY, **pol, "standard_billing_frequencies": ["annual"]})})

    # the same deals with nothing else to read
    o.job(SK, "bare", {**files, "policy": o.write(SK, "bare", "policy.json", {**POLICY, **pol})})
    o.grade("new_booking_accuracy", SK, "bare").not_assessed("no-log", S, na("/booking_accuracy"), ptr("/booking_accuracy/all/share"), "no log from order management")
    o.grade("new_quote_turnaround", SK, "bare").not_assessed("no-quotes", S, na("/quote_turnaround"), ptr("/quote_turnaround/all/median"), "no quotes file")
    o.grade("new_quote_integrity", SK, "bare").not_assessed("no-quotes", S, na("/quote_data_integrity"), ptr("/quote_data_integrity/orphan_quotes/share"), "no quotes file")
    g = o.grade("new_nonstandard_share", SK, "bare")
    g.yes("billing-null", S, ptr(f"{N}/by_type/billing_frequency", equals=None), "the approved billing frequencies are not stated, so this type has no count")
    g.no("billing-not-zero", S, ptr(f"{N}/by_type/billing_frequency", equals=0), "no count is not a count of 0", ptr(f"{N}/by_type/payment_terms"))
    without = [d for d in inside if d["types"] and d["types"] != ["billing_frequency"]]
    g.num("count-k", S, ptr(f"{N}/all/k"), len(without), "the deals billed monthly and otherwise standard are not called non-standard when nobody said which frequency is")


def unstated(o, r):
    """Two currencies in the file and a few deals that name none: a group of their own."""
    if not o.others:
        return
    q, pol = period(o)
    deals, truth = [], []
    for i in range(12 + 2 * o.scale):
        cur = ["", o.cur, o.others[0], o.cur][i % 4]
        plan = r.choice(list(PLANS))
        pct, net = [0, 0, 15][i % 3], price(o, plan)
        x = deal(o, i, f"NU{i:02d}", cur, q[1] + 5 + i, net, approver_role="CFO", approved_at=Day(q[1]), product=plan)
        x["net_price"], x["discount_pct"] = coded(net * (1 - pct / 100), cur), pct
        deals.append(x)
        truth.append((cur or "unstated", float(x["net_price"]), pct > 10))
    part = lambda *curs: sum(x[1] for x in truth if x[0] in curs and x[2]) / sum(x[1] for x in truth if x[0] in curs)  # noqa: E731
    for cur in (o.cur, o.others[0]):  # added to either currency, the unstated deals would show
        apart(part(cur), part(cur, "unstated"))
    g = o.grade("new_nonstandard_share", SK, "unstated")
    for cur in ("unstated", o.cur, o.others[0]):
        mine = [x for x in truth if x[0] == cur]
        g.num(f"won-{cur}", S, ptr(f"/non_standard_share/all/value/{cur}/won"), round(sum(x[1] for x in mine), 2), "deals that name no currency are added to no other")
        g.num(f"share-{cur}", S, ptr(f"/non_standard_share/all/value/{cur}/share"), round(sum(x[1] for x in mine if x[2]) / sum(x[1] for x in mine), 4), "by value, inside one currency")
    W = lambda n, x: o.write(SK, "unstated", n, x)  # noqa: E731
    o.job(SK, "unstated", {"deals": W("deals.csv", deal_rows(deals)), "price-book": W("price_book.csv", book(o)), "policy": W("policy.json", {**POLICY, **pol})})


# ------------------------------------------------------------------ quote data integrity

def integrity(o, r):
    g = o.grade("new_quote_integrity", SK, "integrity")
    q, pol = period(o)
    late, early = ["Proposal", "Negotiation"], "Discovery"
    if o.odd:  # stage names no word list would know: the policy names them
        late, early = ["Numbers out", "Paperwork"], "First look"
        pol["quote_stages"] = late
    deals, quotes, lines = [], [], []
    won, opened = [], []
    missing, off, fine = {"won": [], "open": []}, {"won": [], "open": []}, {}

    def offer(qid, d, created, total, primary="yes", sent=True, rows=None, **kw):
        quotes.append({"quote_id": qid, "deal_id": d["deal_id"] if d else "", "created_at": stamp(at(created, 10)), "sent_at": stamp(at(created + 1, 15)) if sent else "", "status": "Sent" if sent else "Draft",
                       "primary": primary, "quote_total": o.money(total, d["currency"] if d else o.cur), "currency": d["currency"] if d else o.cur, "term_months": d["term_months"] if d else 12,
                       "start_date": d["contract_start"] if d else Day(created + 30), "test_quote": "", **kw})
        for x in rows or [{"product": d["product"] if d else "Plan C", "quantity": 1, "net_price": o.money(total, d["currency"] if d else o.cur)}]:
            lines.append({"quote_id": qid, "approved_free": "", **x})

    cases = {  # what is wrong with the primary quote: (kind of fault or None, deal columns, quote columns, factor on the total)
        "amount": (True, {}, {}, 1.04), "just-over": (True, {}, {}, 1.0065), "rounding": (False, {}, {}, 1.0035), "term": (True, {}, {"term_months": 24}, 1), "start": (True, {}, {"start_date": Day(q[1] + 200)}, 1),
        "product": (True, {}, "product", 1), "currency": (True, {}, {"currency": "CHF" if o.cur != "CHF" else "EUR"}, 1), "same": (False, {}, {}, 1), "re-marked": (False, {}, "two", 1), "later-draft": (False, {}, "draft", 1)}
    kinds = list(cases) + r.choices(["same", "rounding", "term", "amount"], k=4 * o.scale)
    sent = []
    for side in ("won", "open"):
        for i, kind in enumerate(kinds if side == "won" else r.sample(kinds, len(kinds))):
            did = f"NI{side[0].upper()}{i:02d}"
            net = round(o.unit * r.uniform(0.5, 2.2), -2)
            d = deal(o, i, did, o.cur, r.randint(q[1] + 20, q[2] - 2) if side == "won" else o.asof + 20 + i, net, stage="Closed Won" if side == "won" else late[i % 2], status=side, amount=coded(net, o.cur),
                     self_serve="")
            deals.append(d)
            bad, _, change, factor = cases[kind]
            created = r.randint(q[1] + 2, q[1] + 18)
            if change == "product":
                offer(f"{did}A", d, created, net, rows=[{"product": "Plan F", "quantity": 1, "net_price": o.money(net)}])
            elif change == "two":
                offer(f"{did}A", d, created, net * 1.3)
                offer(f"{did}B", d, created + 3, net)
                sent.append(1)
            elif change == "draft":
                offer(f"{did}A", d, created, net)
                offer(f"{did}B", d, created + 4, net * 1.5, primary="", sent=False)
            else:
                offer(f"{did}A", d, created, net * factor, **change)
                if "currency" in change:
                    quotes[-1]["quote_total"] = o.money(net, change["currency"])
                    lines[-1]["net_price"] = o.money(net, change["currency"])
            sent.append(1)
            (off[side] if bad else fine.setdefault(side, [])).append((did, kind))
            (won if side == "won" else opened).append(d)
        for j in range(r.randint(2, 3 + o.scale)):  # no quote at all, or only one nobody marked as the primary
            did = f"NM{side[0].upper()}{j:02d}"
            d = deal(o, j, did, o.cur, q[1] + 30 + j if side == "won" else o.asof + 30, o.unit, stage="Closed Won" if side == "won" else late[j % 2], status=side, amount=coded(o.unit, o.cur), self_serve="no")
            deals.append(d)
            (won if side == "won" else opened).append(d)
            missing[side].append(did)
            if j == 1:
                offer(f"{did}A", d, q[1] + 5, o.unit, primary="")
                sent.append(1)
    calm = []
    for did, change in (("NX01", {"status": "open", "stage": early}), ("NX02", {"status": "open", "stage": late[0], "self_serve": "yes"}), ("NX03", {"status": "lost", "stage": "Closed Lost"}),
                        ("NX04", {"self_serve": "yes", "stage": "Closed Won"}), ("NX05", {"stage": "Closed Won", "close_date": Day(q[1] - 1)})):
        close = o.asof + 30 if change.get("status") == "open" else q[1] + 40
        deals.append({**deal(o, 1, did, o.cur, close, o.unit, stage="", amount=coded(o.unit, o.cur), self_serve=""), **change})
        calm.append(did)
    orphans, tests = r.randint(1, 3 + o.scale), r.randint(1, 2)
    for j in range(orphans):
        offer(f"NOQ{j}", None, q[1] + (0 if j == 0 else 10 + j), o.unit, primary="", sent=False)
    for j in range(tests):
        offer(f"NTQ{j}", None, q[1] + 10 + j, o.unit, primary="", sent=False, test_quote="yes")
    offer("NOLD", None, q[1] - 1, o.unit, primary="", sent=False)  # created the day before the period
    # unfinished quotes: extra offers on deals whose primary is sound
    sound = [x for x, k in fine["won"] if k == "same"]
    host = next(d for d in deals if d["deal_id"] == sound[0])
    p, m = "Plan C", o.money
    faults = {"no-product": {"product": "", "quantity": 1, "net_price": m(90)}, "no-quantity": {"product": p, "quantity": "", "net_price": m(90)}, "no-price": {"product": p, "quantity": 2, "net_price": ""},
              "zero-price": {"product": p, "quantity": 2, "net_price": m(0)}}
    for tag, bad in faults.items():
        offer(f"NF-{tag}", host, q[1] + 1, o.unit, primary="", rows=[{"product": p, "quantity": 1, "net_price": m(o.unit)}, bad])
    offer("NF-free", host, q[1] + 1, o.unit, primary="", rows=[{"product": p, "quantity": 1, "net_price": m(o.unit)}, {**faults["zero-price"], "approved_free": "yes"}])
    offer("NF-draft", host, q[1] + 1, o.unit, primary="", sent=False, rows=[faults["no-price"]])
    offer("NF-early", host, q[1] - 5, o.unit, primary="", rows=[faults["no-price"]])  # sent before the period
    offer("NF-empty", host, q[1] + 1, o.unit, primary="")
    lines[:] = [x for x in lines if x["quote_id"] != "NF-empty"]
    for x in quotes:
        if x["quote_id"] in ("NF-early",) and x["sent_at"][:10] >= cm.iso(q[1]):
            raise Retry("sent inside the period")
    n_sent, n_bad = len([x for x in quotes if x["sent_at"] and cm.iso(q[1]) <= x["sent_at"][:10] <= cm.iso(q[2])]), len(faults)
    n_made = len([x for x in quotes if cm.iso(q[1]) <= x["created_at"][:10] <= cm.iso(q[2]) and not x["test_quote"]])

    I = "/quote_data_integrity"

    def rate(tag, p_, k, n, note):
        g.num(f"{tag}-k", S, ptr(f"{I}/{p_}/k"), k, note)
        g.num(f"{tag}-n", S, ptr(f"{I}/{p_}/n"), n, note)
        g.num(f"{tag}-share", S, ptr(f"{I}/{p_}/share"), round(k / n, 4), note)

    rate("orphan", "orphan_quotes", orphans, n_made, f"quotes tied to no opportunity / quotes created in the quarter; {tests} test quotes and one created the day before left out")
    rate("incomplete", "incomplete_quotes", n_bad, n_sent, "a line lacks its product, quantity or price, or has a zero price nobody approved; an unsent draft and one sent earlier left out")
    g.num("no-lines", S, ptr(f"{I}/incomplete_quotes/sent_quotes_with_no_lines_in_the_file"), 1, "a quote sent whose lines are not in the file: counted apart, and in the base")
    both = {s: (len(missing[s]), len(won if s == "won" else opened)) for s in ("won", "open")}
    for s, (k, n) in both.items():
        rate(f"missing-{s}", f"missing_quotes/{s}", k, n, "no primary quote / deals won in the quarter" if s == "won" else "no primary quote / open deals at the quote stage or later; self-serve and earlier stages left out")
        base = len(off[s]) + len(fine[s])
        rate(f"mismatch-{s}", f"mismatches/{s}", len(off[s]), base, "amount, product, term, currency or start date differs from the primary quote; 0.35% on the amount is rounding")
    rate("missing-all", "missing_quotes/all", sum(k for k, _ in both.values()), sum(n for _, n in both.values()), "won and open together")
    rate("mismatch-all", "mismatches/all", len(off["won"]) + len(off["open"]), sum(len(off[s]) + len(fine[s]) for s in off), "won and open together")
    X, there = "quote_integrity_exceptions.csv", {"kind": "text", "regex": "quote_id"}
    at_ = lambda check, **kw: {"kind": "csv_row", "match": kw, "regex": {"check": check}}  # noqa: E731
    for s in ("won", "open"):
        for j, did in enumerate(missing[s][:2]):
            g.yes(f"row-missing-{s}-{j}", X, at_("^missing quote", deal_id=did), "only a quote nobody marked as the primary" if j == 1 else "no quote at all")
        shown = set()
        for did, kind in off[s]:
            if kind not in shown:
                shown.add(kind)
                g.yes(f"row-{kind}-{s}", X, at_("mismatch", deal_id=did), f"the primary quote differs: {kind}")
        for did, kind in fine[s]:
            if kind not in shown:
                shown.add(kind)
                g.no(f"row-{kind}-{s}", X, at_("mismatch", deal_id=did), {"rounding": "0.35% apart", "re-marked": "the older primary quote differs, the latest one matches", "later-draft": "a newer draft that is not the primary differs"}
                     .get(kind, "the same in every field"), there)
    for did in calm:
        g.no(f"row-calm-{did}", X, at_("^missing quote", deal_id=did), {"NX01": "still at an early stage", "NX03": "lost", "NX05": "won the day before the quarter"}.get(did, "bought without a seller"), there)
    for tag in [*faults, "free", "draft", "early"]:
        loc = at_("^incomplete quote", quote_id=f"NF-{tag}")
        if tag in faults:
            g.yes(f"row-incomplete-{tag}", X, loc, f"one line has {tag.replace('-', ' ')}")
        else:
            g.no(f"row-incomplete-{tag}", X, loc, {"free": "the zero price is approved as free", "draft": "never sent", "early": "sent before the quarter"}[tag], there)
    g.yes("row-orphan", X, at_("^orphan quote", quote_id="NOQ0"), "created on the first day of the quarter, tied to no opportunity")
    g.no("row-orphan-test", X, at_("^orphan quote", quote_id="NTQ0"), "a test quote", there)
    g.no("row-orphan-old", X, at_("^orphan quote", quote_id="NOLD"), "created the day before the quarter", there)
    W = lambda n, x: o.write(SK, "integrity", n, x)  # noqa: E731
    o.job(SK, "integrity", {"deals": W("deals.csv", deal_rows(deals)), "price-book": W("price_book.csv", book(o)), "quotes": W("quotes.csv", quotes), "quote-lines": W("quote_lines.csv", lines), "policy": W("policy.json", {**POLICY, **pol})})


PARTS = (turnaround, booked, unstated, integrity)
