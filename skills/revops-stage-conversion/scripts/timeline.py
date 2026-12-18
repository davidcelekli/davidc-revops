#!/usr/bin/env python3
"""Account timelines for revops-stage-conversion: every touchpoint, product-usage week and deal update on one
account's time axis, one lane per channel, with vertical lines at the commercial milestones (first touch,
first reply, deal opened, closed won or lost, each expansion and renewal won).

build() turns the loaded files into touchpoints and milestones; write() saves them as CSVs that
revops-dashboards' `journey` chart reads as they are, plus one SVG per chosen account that opens anywhere.
Standard library only.
"""

import datetime as dt
import html
import os
import re
from collections import Counter, defaultdict

# Lanes top to bottom. Communication lanes come first; usage and deal updates are events with no direction.
LANES = ["Email", "Phone", "Meeting", "Event", "Note", "Product usage", "Deal update", "Other"]
COMM_LANES = ("Email", "Phone", "Meeting", "Event", "Other")
# Colour per lane: Okabe-Ito hues, safe for the common colour-vision deficiencies; Other is neutral grey.
COLOURS = {"Email": "#0072B2", "Phone": "#E69F00", "Meeting": "#009E73", "Event": "#CC79A7", "Note": "#8C6D31",
           "Product usage": "#56B4E9", "Deal update": "#D55E00", "Other": "#7F7F7F"}
# Words that put an activity type in a lane (email, call and meeting words come from the config's comm_types).
LANE_WORDS = {"Event": ["event", "webinar", "conference", "trade show", "tradeshow", "booth", "summit", "workshop"],
              "Note": ["note", "comment"],
              "Product usage": ["usage", "login", "log in", "logged in", "product", "trial", "sign up", "signup",
                                "activation", "activated", "feature", "seat", "api call", "session"]}
KINDS = ("first_touch", "first_reply", "deal_created", "closed_won", "closed_lost", "expansion", "renewal")
LABEL = {"first_touch": "First touch", "first_reply": "First reply", "deal_created": "Deal opened",
         "closed_won": "Closed won", "closed_lost": "Closed lost", "expansion": "Expansion", "renewal": "Renewal"}
# The same milestones in the count of accounts, where each needs its scope: an account's later deals are counted apart.
REACHED = {"first_touch": "first touch", "first_reply": "first reply", "deal_created": "deal opened",
           "closed_won": "new business won", "closed_lost": "first deal lost and no new business won",
           "expansion": "expansion won", "renewal": "renewal won"}
TOUCH_HEAD = ["account", "timestamp", "channel", "direction", "subject", "person", "opportunity_id"]
MILESTONE_HEAD = ["account", "milestone", "date", "label", "opportunity_id"]
DEAL_HEAD = ["account", "opportunity_id", "type", "created", "closed", "outcome", "days_created_to_close",
             "first_touch", "days_first_touch_to_close", "touchpoints", "in_closed_window"]


def _text(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def _has(text, words):
    return any(re.search(r"(?<![a-z])" + re.escape(_text(w)) + r"(?![a-z])", text) for w in words)


def lane_of(activity_type, comm_types):
    """The lane an activity type goes in: Email, Phone, Meeting, Event, Note, Product usage or Other."""
    t = _text(activity_type)
    lanes = (("Email", "email"), ("Phone", "call"), ("Meeting", "meeting"))
    for lane, key in lanes:     # the same order as comm_kind in deal_journeys.py: whole types and phrases first
        words = comm_types.get(key, [])
        if any(w.startswith("=") and t == _text(w) for w in words) or _has(t, [w for w in words if " " in _text(w)]):
            return lane
    for lane, key in lanes:
        if _has(t, [w for w in comm_types.get(key, []) if not w.startswith("=")]):
            return lane
    for lane in ("Event", "Note", "Product usage"):
        if _has(t, LANE_WORDS[lane]):
            return lane
    return "Other"


def deal_kind(deal_type):
    """renewal, expansion or new business, from the deal's type text."""
    t = _text(deal_type)
    if re.search(r"renew", t):
        return "renewal"
    if re.search(r"expan|upsell|up sell|cross sell|crosssell|add on|addon|upgrade|upgrad", t):
        return "expansion"
    return "new business"


def _direction(s):
    t = _text(s)
    if re.match(r"(in|inb\w*|incom\w*|received|reply|replied)\b(?! person| progress)", t):
        return "inbound"
    return "outbound" if re.match(r"(out|outb\w*|outg\w*|sent)\b", t) else ""


def usage_weeks(rows, as_of):
    """Usage rows -> one touchpoint per account and ISO week (Monday), summing counts, so a daily export stays
    readable. Returns (touches, dropped_counter)."""
    weeks, dropped = defaultdict(lambda: {"count": 0.0, "events": Counter(), "rows": 0}), Counter()
    for r in rows:
        acct, day = r["account"], r["date"]
        if not acct:
            dropped["usage row without an account"] += 1
            continue
        if day is None:
            dropped["usage row without a readable date"] += 1
            continue
        if day > as_of:
            dropped["usage row after the as-of date"] += 1
            continue
        monday = day - dt.timedelta(days=day.weekday())
        w = weeks[(acct, monday)]
        w["rows"] += 1
        w["count"] += r["count"] if r["count"] is not None else 1
        if r["event"]:
            w["events"][r["event"]] += 1
    out = []
    for (acct, monday), w in sorted(weeks.items()):
        top = ", ".join(e for e, _ in w["events"].most_common(3))
        n = int(w["count"]) if float(w["count"]).is_integer() else round(w["count"], 1)
        out.append({"account": acct, "date": monday, "lane": "Product usage", "direction": "", "count": n,
                    "subject": f"{n} usage event{'s' if n != 1 else ''} in the week of {monday.isoformat()}"
                               + (f" ({top})" if top else ""), "person": "", "opportunity_id": ""})
    return out, dropped


def build(deals, hist, activities, usage, as_of, comm_types):
    """touches: [{account, date, lane, direction, subject, person, opportunity_id}], sorted;
    milestones: {account: [(kind, date, opportunity_id)]}, at most one of each kind but expansion and renewal.

    activities: [{account, opportunity_id, date, type, direction, contact}], every readable row up to as_of,
    before or after any deal (the engagement numbers use only rows inside a deal's life; a timeline shows all).
    """
    touches = []
    for a in activities:
        touches.append({"account": a["account"], "date": a["date"], "lane": lane_of(a["type"], comm_types),
                        "direction": _direction(a["direction"]), "subject": str(a["type"] or "").strip(),
                        "person": a["contact"], "opportunity_id": a["opportunity_id"], "secs": a.get("secs")})
    touches += usage
    by_acct = defaultdict(list)
    for d in deals:
        if d["account"]:
            by_acct[d["account"]].append(d)
    for acct, ds in by_acct.items():
        for d in ds:
            what = f"{d['type'] or 'Deal'} {d['id']}"
            touches.append({"account": acct, "date": d["created"], "lane": "Deal update", "direction": "",
                            "subject": f"{what} opened", "person": d["owner"], "opportunity_id": d["id"]})
            for stage, day in hist.get(d["id"], []):
                if day > d["created"]:
                    touches.append({"account": acct, "date": day, "lane": "Deal update", "direction": "",
                                    "subject": f"{what} moved to {stage}", "person": d["owner"],
                                    "opportunity_id": d["id"]})
            if d["status"] in ("won", "lost") and d["close"] and d["close"] <= as_of:
                touches.append({"account": acct, "date": d["close"], "lane": "Deal update", "direction": "",
                                "subject": f"{what} closed {d['status']}", "person": d["owner"],
                                "opportunity_id": d["id"]})
    # Same day: by time of day when the export has one (a touch without a time goes first), then lane and subject,
    # then outbound before inbound. Person and deal settle what is left, so the file's row order never matters.
    touches.sort(key=lambda t: (t["account"], t["date"], -1 if t.get("secs") is None else t["secs"],
                                LANES.index(t["lane"]), t["subject"], t["direction"] != "outbound",
                                t["direction"], t["person"], t["opportunity_id"]))

    milestones = {}
    comm = defaultdict(list)
    for t in touches:
        if t["lane"] in COMM_LANES:
            comm[t["account"]].append(t)
    for acct in sorted({t["account"] for t in touches} | set(by_acct)):
        ms = []
        c = comm.get(acct, [])
        if c:
            first = c[0]
            ms.append(("first_touch", first["date"], first["opportunity_id"]))
            if first["direction"] == "outbound":   # a reply needs an outbound touch to answer
                reply = next((t for t in c if t["direction"] == "inbound" and t["date"] >= first["date"]), None)
                if reply:
                    ms.append(("first_reply", reply["date"], reply["opportunity_id"]))
        ds = sorted(by_acct.get(acct, []), key=lambda d: (d["created"], d["id"]))
        new = [d for d in ds if deal_kind(d["type"]) == "new business"]
        lead = new[0] if new else (ds[0] if ds else None)
        if lead:
            ms.append(("deal_created", lead["created"], lead["id"]))
        won_new = next((d for d in new if d["status"] == "won" and d["close"] and d["close"] <= as_of), None)
        if won_new:
            ms.append(("closed_won", won_new["close"], won_new["id"]))
        elif lead and lead["status"] == "lost" and lead["close"] and lead["close"] <= as_of:
            ms.append(("closed_lost", lead["close"], lead["id"]))
        for d in ds:
            k = deal_kind(d["type"])
            if k in ("expansion", "renewal") and d["status"] == "won" and d["close"] and d["close"] <= as_of:
                ms.append((k, d["close"], d["id"]))
        milestones[acct] = sorted(ms, key=lambda m: (m[1], KINDS.index(m[0])))
    return touches, milestones


def deal_rows(deals, touches, as_of):
    """One row per deal created up to as_of (won, lost or open as at as_of), each measured on its own: created to
    close, and its first linked touchpoint (an activity carrying its opportunity ID; deal updates are the deal's own
    moves, not touchpoints) to close. A deal closed without a readable close date has no outcome and is left out."""
    linked = defaultdict(list)
    for t in touches:
        if t["opportunity_id"] and t["lane"] != "Deal update":
            linked[t["opportunity_id"]].append(t["date"])
    rows = []
    for d in sorted(deals, key=lambda d: (d["account"], d["created"], d["id"])):
        if d["status"] not in ("won", "lost", "open") or d["created"] > as_of:
            continue
        closed = d["close"] if d["status"] in ("won", "lost") else None
        days = linked.get(d["id"], [])
        first = min(days) if days else None
        rows.append({"account": d["account"], "opportunity_id": d["id"], "type": d["type"],
                     "created": d["created"].isoformat(), "closed": closed.isoformat() if closed else "",
                     "outcome": d["status"], "days_created_to_close": (closed - d["created"]).days if closed else None,
                     "first_touch": first.isoformat() if first else "",
                     "days_first_touch_to_close": (closed - first).days if closed and first and first <= closed else None,
                     "touchpoints": len(days)})
    return rows


def deal_line(r, as_of):
    """One deal's own journey for the report: '<id> (<type>): opened <date>, closed won <date> after N days.'"""
    what = f"{r['opportunity_id']}" + (f" ({r['type']})" if r.get("type") else "")
    if r["outcome"] in ("won", "lost"):
        return (f"{what}: opened {r['created']}, closed {r['outcome']} {r['closed']} after "
                f"{r['days_created_to_close']} days.")
    days = (as_of - dt.date.fromisoformat(r["created"])).days
    return f"{what}: opened {r['created']}, still open ({days} days so far)."


def richness(acct, touches_n, ms):
    """Sort key, richest first: most milestone kinds, then most expansions and renewals won after the first
    win (a whole customer journey beats one whose renewal predates its first deal), then most touchpoints."""
    kinds = {k for k, _, _ in ms}
    won = next((d for k, d, _ in ms if k == "closed_won"), None)
    after = sum(1 for k, d, _ in ms if k in ("expansion", "renewal") and won and d > won)
    return (-len(kinds), -after, -touches_n, acct)


def choose(touches, milestones, wanted=None, n=3):
    """The accounts to draw: the ones asked for (in that order), else the n with the most milestone kinds,
    then the most touchpoints."""
    counts = Counter(t["account"] for t in touches)
    if wanted:
        return [a for a in wanted if counts.get(a) or milestones.get(a)]
    ranked = sorted(milestones, key=lambda a: richness(a, counts.get(a, 0), milestones[a]))
    return ranked[:max(0, n)]


def gaps(ms):
    """Days between consecutive milestones, as (label, days) pairs, in time order. A gap between two different
    deals names both ("Deal opened to closed won (O1 to O2)"), so it never reads as one deal's cycle."""
    out = []
    for (k0, d0, o0), (k1, d1, o1) in zip(ms, ms[1:]):
        two = f" ({o0} to {o1})" if o0 and o1 and o0 != o1 else ""
        out.append((f"{LABEL[k0]} to {LABEL[k1].lower()}{two}", (d1 - d0).days))
    return out


def account_record(acct, touches, ms, deals=None):
    lanes = Counter(t["lane"] for t in touches)
    return {"account": acct, "deals": [{k: r[k] for k in ("opportunity_id", "type", "created", "closed", "outcome",
                                                         "days_created_to_close")} for r in deals or []], "touchpoints": len(touches),
            "by_lane": {k: lanes[k] for k in LANES if lanes[k]},
            "first": min(t["date"] for t in touches).isoformat() if touches else None,
            "last": max(t["date"] for t in touches).isoformat() if touches else None,
            "milestones": [{"milestone": k, "label": LABEL[k], "date": d.isoformat(), "opportunity_id": o}
                           for k, d, o in ms],
            "gaps_days": [{"between": g, "days": n} for g, n in gaps(ms)]}


def sentence(rec):
    """One line for the report: each milestone with its date, and what it took to get there. No gaps between
    milestones: a gap from one milestone to the next reads as a deal's cycle when it is not one, so each deal's own
    span is given on its own line (deal_line)."""
    ms = rec["milestones"]
    if not ms:
        return f"{rec['account']}: {rec['touchpoints']} touchpoints, no milestone yet."
    # name the deal when milestones come from more than one
    several = len({m["opportunity_id"] for m in ms if m["opportunity_id"]}) > 1
    last = [None]

    def deal(m):
        o = m["opportunity_id"]
        if not several or not o or o == last[0]:
            return ""
        last[0] = o
        return f" ({o})"
    parts = [f"{m['label'].lower()} {m['date']}{deal(m)}" for m in ms]
    lanes = ", ".join(f"{n} {k.lower()}" for k, n in rec["by_lane"].items())
    return f"{rec['account']}: " + ", ".join(parts) + f". {rec['touchpoints']} touchpoints ({lanes})."


def safe_name(acct):
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", str(acct)).strip("-.")
    return (s or "account")[:80]


# ------------------------------------------------------------------ SVG

def _e(s):
    return html.escape(str(s), quote=True)


def _months(start, end):
    """First-of-month dates from start to end, thinned so ticks sit at least ~70px apart on a 1,000px axis."""
    out, d = [], dt.date(start.year, start.month, 1)
    while d <= end:
        if d >= start:
            out.append(d)
        d = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    step = max(1, -(-len(out) // 12))
    return out[::step]


def _wrap(text, chars):
    """Lines of at most `chars` characters, broken at spaces (an SVG text never wraps on its own)."""
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > chars:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return lines + ([cur] if cur else [])


def _deal_rows_of(deals, as_of):
    """Each deal's span (start, end, row) on the Deals lane: open deals run to as_of; overlapping deals take
    separate rows so no bar hides another."""
    spans, ends = [], []
    for r in sorted(deals or [], key=lambda r: (r["created"], r["opportunity_id"])):
        a = dt.date.fromisoformat(r["created"])
        b = dt.date.fromisoformat(r["closed"]) if r["closed"] else as_of
        row = next((i for i, e in enumerate(ends) if e < a), None)
        if row is None:
            row = len(ends)
            ends.append(b)
        else:
            ends[row] = b
        spans.append((r, a, max(a, b), row))
    return spans, max(1, len(ends))


def _deal_tip(r, as_of):
    if r["outcome"] in ("won", "lost"):
        how = f"closed {r['outcome']} {r['closed']} · {r['days_created_to_close']} days"
    else:
        how = f"still open · {(as_of - dt.date.fromisoformat(r['created'])).days} days so far"
    return " · ".join(x for x in (r["opportunity_id"], r.get("type") or "", f"opened {r['created']}", how) if x)


def _bands(ms, deals, as_of, hi):
    """(name, start, end, hover) for the shaded phases: before the deal, open deal, customer. The open-deal band is
    the lead deal's own life (from `deals` when given), never one deal's opening to another deal's close; without
    deal rows, a band whose ends belong to two deals says so."""
    when, oid = {}, {}
    for k, d, o in ms:
        when.setdefault(k, d)
        oid.setdefault(k, o)
    ft, dc, won = when.get("first_touch"), when.get("deal_created"), when.get("closed_won")
    lead = oid.get("deal_created") or ""
    close_k = "closed_won" if won else "closed_lost" if when.get("closed_lost") else None
    close, close_o = (when[close_k], oid.get(close_k) or "") if close_k else (None, "")
    row = {r["opportunity_id"]: r for r in deals or []}.get(lead)
    tag = f"{lead}, " if lead else ""
    open_end, open_tip = None, ""
    if dc and row:
        end = dt.date.fromisoformat(row["closed"]) if row["closed"] else None
        open_end = end or hi
        open_tip = f"Open deal: {tag}{dc} to {end}" if end else \
            f"Open deal: {tag}from {dc}, still open on the as-of date {as_of}"
    elif dc and close:
        open_end = close
        open_tip = (f"Open deal: {lead} opened {dc}; {close_o} closed {close} (two different deals)"
                    if lead and close_o and lead != close_o else f"Open deal: {tag}{dc} to {close}")
    elif dc:
        open_end, open_tip = hi, f"Open deal: {tag}from {dc}, still open on the as-of date {as_of}"
    won_o = oid.get("closed_won") or ""
    return [("Before the deal", ft, dc, f"Before the deal: {ft} to {dc}"),
            ("Open deal", dc, open_end, open_tip),
            ("Customer", won, hi if won else None,
             f"Customer: from {won}" + (f" ({won_o} won)" if won_o else "") + f" to the as-of date {as_of}")]


def render_svg(acct, touches, ms, as_of, width=1000, deals=None):
    """A standalone SVG: lanes as rows, time left to right, one dot per touchpoint coloured by lane (filled:
    inbound; hollow: outbound; square: an event with no direction), labelled milestone lines, and (with `deals`,
    rows from deal_rows) a Deals lane with one thin bar per deal from its opening to its close."""
    lanes = [ln for ln in LANES if any(t["lane"] == ln for t in touches)] or ["Other"]
    spans, deal_n = _deal_rows_of(deals, as_of)
    deal_h = 14 + 14 * deal_n if spans else 0
    dates = [t["date"] for t in touches] + [d for _, d, _ in ms] + [x for _, a, b, _ in spans for x in (a, b)]
    lo, hi = (min(dates), max(dates)) if dates else (as_of, as_of)
    span = max((hi - lo).days, 1)
    pad = max(3, round(span * 0.03))
    lo, hi = lo - dt.timedelta(days=pad), hi + dt.timedelta(days=pad)
    span = (hi - lo).days
    left, right, lane_h = 128, 24, 34
    gap_txt = "; ".join(f"{g} {n} days" for g, n in gaps(ms)) or "no milestones to time yet"
    sub = _wrap(gap_txt[0].upper() + gap_txt[1:] + ".", (width - left - right) // 7)
    head = 30 + 18 * len(sub)   # title and the wrapped subtitle
    plot_w = width - left - right

    def x(d):
        return left + plot_w * (d - lo).days / span

    labels = []   # (kind, date, text, anchor, row): a label steps down a row while it would touch another
    for k, d, _ in ms:
        xx = x(d)
        text = f"{LABEL[k]} {d.strftime('%d %b %Y').lstrip('0')}"
        w = 6.6 * len(text) + 8
        anchor = "start" if xx - w / 2 < 4 else "end" if xx + w / 2 > width - 4 else "middle"
        x0 = xx if anchor == "start" else xx - w if anchor == "end" else xx - w / 2
        row = 0
        while any(r == row and x0 < p1 and x0 + w > p0 for _, _, _, _, r, p0, p1 in labels):
            row += 1
        labels.append((k, d, text, anchor, row, x0, x0 + w))
    rows = max([r for *_, r, _, _ in labels], default=0) + 1
    top = head + 30 + rows * 15
    plot_h = len(lanes) * lane_h + deal_h
    note = _wrap("Filled dot: inbound · hollow dot: outbound · square: a deal update · product usage: one bar per "
                 "week, taller for busier weeks. Dotted lines: expansion and renewal; dashed red: closed lost."
                 + (" Deals lane: one bar per deal from its opening to its close (red: lost; grey: still open)."
                    if spans else ""), (width - left) // 6)
    height = top + plot_h + 84 + 15 * len(note)

    def ly(lane):
        return top + deal_h + lanes.index(lane) * lane_h + lane_h / 2

    gap = gap_txt
    title = f"{acct}: journey from {lo + dt.timedelta(days=pad)} to {hi - dt.timedelta(days=pad)}"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
           f'height="{height}" role="img" aria-labelledby="t d" font-family="system-ui, -apple-system, Segoe UI, '
           f'Roboto, sans-serif" font-size="12">',
           f'<title id="t">{_e(title)}</title>',
           f'<desc id="d">{_e(f"{len(touches)} touchpoints on {len(lanes)} lanes. Milestones: " + (", ".join(f"{LABEL[k]} {d}" for k, d, _ in ms) or "none") + f". Gaps: {gap}.")}</desc>',
           f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
           f'<text x="{left}" y="24" font-size="16" font-weight="600" fill="#1a1a1a">{_e(acct)}</text>',
           ] + [f'<text x="{left}" y="{46 + 18 * i}" fill="#555">{_e(line)}</text>' for i, line in enumerate(sub)]
    # stage bands: before the deal, open deal, customer
    bands = _bands(ms, deals, as_of, hi)
    for i, (name, a, b, tip) in enumerate(bands):
        if a and b and b > a:
            x0, x1 = x(a), x(b)
            out.append(f'<rect x="{x0:.1f}" y="{top - 6}" width="{x1 - x0:.1f}" height="{plot_h + 6}" '
                       f'fill="{"#f3f4f6" if i % 2 == 0 else "#e9f2fb"}"><title>{_e(tip)}</title></rect>')
            if x1 - x0 > 8 * len(name) + 12:
                out.append(f'<text x="{x0 + 6:.1f}" y="{top + plot_h - 6}" fill="#6b7280" font-size="11">'
                           f'{_e(name)}</text>')
    if spans:   # the Deals lane: one thin bar per deal, labelled with its ID
        out.append(f'<text x="{left - 10}" y="{top + 4 + 7 * deal_n:.1f}" text-anchor="end" fill="#1a1a1a">Deals</text>')
        for r, a, b, row in spans:
            x0, x1 = x(a), x(b)
            y0 = top + 4 + row * 14
            colour = "#b42318" if r["outcome"] == "lost" else "#1a1a1a" if r["outcome"] == "won" else "#6b7280"
            out.append(f'<rect class="deal" x="{x0:.1f}" y="{y0:.1f}" width="{max(x1 - x0, 2):.1f}" height="4" '
                       f'fill="{colour}"><title>{_e(_deal_tip(r, as_of))}</title></rect>')
            out.append(f'<text x="{x0 + 2:.1f}" y="{y0 + 13:.1f}" fill="{colour}" font-size="10">'
                       f'{_e(r["opportunity_id"])}</text>')
    for ln in lanes:
        y = ly(ln)
        out.append(f'<line x1="{left}" x2="{left + plot_w}" y1="{y:.1f}" y2="{y:.1f}" stroke="#d1d5db"/>')
        out.append(f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" fill="#1a1a1a">{_e(ln)}</text>')
    # time axis
    ax = top + plot_h
    out.append(f'<line x1="{left}" x2="{left + plot_w}" y1="{ax}" y2="{ax}" stroke="#9ca3af"/>')
    for m in _months(lo, hi):
        xx = x(m)
        out.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{ax}" y2="{ax + 4}" stroke="#9ca3af"/>')
        out.append(f'<text x="{xx:.1f}" y="{ax + 18}" text-anchor="middle" fill="#555">{m.strftime("%b %Y")}</text>')
    # milestone lines, labels stepped down a row when they would touch
    for (k, d, label, anchor, row, _, _), (_, _, oid) in zip(labels, ms):
        xx = x(d)
        y_lbl = head + 26 + row * 15
        colour = "#b42318" if k == "closed_lost" else "#1a1a1a"
        dash = ' stroke-dasharray="5 4"' if k == "closed_lost" else ' stroke-dasharray="2 3"' if k in (
            "expansion", "renewal") else ""
        tip = f"{LABEL[k]} · {d.isoformat()}" + (f" · deal {oid}" if oid else "")
        out.append(f'<line class="milestone" x1="{xx:.1f}" x2="{xx:.1f}" y1="{y_lbl + 4}" y2="{ax}" stroke="{colour}" '
                   f'stroke-width="1.5"{dash}><title>{_e(tip)}</title></line>')
        out.append(f'<text x="{xx:.1f}" y="{y_lbl}" text-anchor="{anchor}" fill="{colour}" font-size="11" '
                   f'font-weight="600">{_e(label)}</text>')
    # product usage: one bar per week, its height the week's count against the account's busiest week
    peak = max([t.get("count") or 0 for t in touches if t["lane"] == "Product usage"], default=0)
    weeks = sum(1 for t in touches if t["lane"] == "Product usage")
    bar_w = max(1.5, min(8.0, plot_w * 7 / span * 0.7)) if weeks else 0
    # dots
    for t in touches:
        cx, cy, colour = x(t["date"]), ly(t["lane"]), COLOURS[t["lane"]]
        tip = f"{t['date']} · {t['lane']}" + (f" · {t['direction']}" if t["direction"] else "") + \
              (f" · {t['subject']}" if t["subject"] else "") + (f" · {t['person']}" if t["person"] else "")
        if t["lane"] == "Product usage" and t.get("count") is not None and peak:
            h = max(2.0, (lane_h - 8) * t["count"] / peak)
            base = ly(t["lane"]) + lane_h / 2 - 4
            out.append(f'<rect x="{cx - bar_w / 2:.1f}" y="{base - h:.1f}" width="{bar_w:.1f}" height="{h:.1f}" '
                       f'fill="{colour}"><title>{_e(tip)}</title></rect>')
        elif not t["direction"]:
            out.append(f'<rect x="{cx - 4.5:.1f}" y="{cy - 4.5:.1f}" width="9" height="9" fill="{colour}" '
                       f'fill-opacity="0.85"><title>{_e(tip)}</title></rect>')
        else:
            fill = colour if t["direction"] == "inbound" else "#ffffff"
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5" fill="{fill}" stroke="{colour}" '
                       f'stroke-width="2"><title>{_e(tip)}</title></circle>')
    # legend
    lx, lyy = left, ax + 44
    for ln in lanes:
        out.append(f'<circle cx="{lx + 5}" cy="{lyy - 4}" r="5" fill="{COLOURS[ln]}"><title>{_e(ln)}</title></circle>')
        out.append(f'<text x="{lx + 14}" y="{lyy}" fill="#1a1a1a">{_e(ln)}</text>')
        lx += 22 + 7 * len(ln)
        if lx > width - 160:
            lx, lyy = left, lyy + 18
    for i, line in enumerate(note):
        out.append(f'<text x="{left}" y="{lyy + 22 + 15 * i}" fill="#555" font-size="11">{_e(line)}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def write(out_dir, touches, milestones, chosen, as_of, write_csv, deals=None):
    """The three CSVs (touchpoints, milestones and, with `deals` from deal_rows, one row per deal) and one SVG per
    chosen account. Returns the summary block."""
    deals = deals or []
    write_csv(os.path.join(out_dir, "timeline_deals.csv"), DEAL_HEAD, deals)
    deals_of = defaultdict(list)
    for r in deals:
        deals_of[r["account"]].append(r)
    write_csv(os.path.join(out_dir, "timeline_touchpoints.csv"), TOUCH_HEAD,
              [{"account": t["account"], "timestamp": t["date"].isoformat(), "channel": t["lane"],
                "direction": t["direction"], "subject": t["subject"], "person": t["person"],
                "opportunity_id": t["opportunity_id"]} for t in touches])
    write_csv(os.path.join(out_dir, "timeline_milestones.csv"), MILESTONE_HEAD,
              [{"account": a, "milestone": k, "date": d.isoformat(), "label": LABEL[k], "opportunity_id": o}
               for a in sorted(milestones) for k, d, o in milestones[a]])
    by_acct = defaultdict(list)
    for t in touches:
        by_acct[t["account"]].append(t)
    files, records = [], []
    if chosen:
        os.makedirs(os.path.join(out_dir, "timelines"), exist_ok=True)
    for acct in chosen:
        name = f"timelines/{safe_name(acct)}.svg"
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
            fh.write(render_svg(acct, by_acct.get(acct, []), milestones.get(acct, []), as_of,
                                deals=deals_of.get(acct)))
        files.append(name)
        rec = account_record(acct, by_acct.get(acct, []), milestones.get(acct, []), deals_of.get(acct))
        rec["svg"] = name
        records.append(rec)
    reached = Counter(k for ms in milestones.values() for k in {m[0] for m in ms})
    return {"accounts": len(milestones), "touchpoints": len(touches), "deals": len(deals),
            "by_lane": {k: v for k, v in Counter(t["lane"] for t in touches).most_common()},
            "accounts_reaching": {k: reached[k] for k in KINDS if reached[k]},
            "drawn": records, "files": ["timeline_touchpoints.csv", "timeline_milestones.csv", "timeline_deals.csv"]
            + files}
