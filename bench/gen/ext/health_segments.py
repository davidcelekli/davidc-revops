"""A customer book whose segments behave differently, for a health matrix worked out per segment. Data and truth only: no job
reads it and no check names it until the skill documents that interface.

Every account keeps the segment the company's own CRM gives it. In the two largest segments there is history enough to judge
(39 customers, 13 of them lost or shrunk); a third segment, where the company has one, is too small; three accounts have no
segment and one has two contracts that disagree. One signal foretells leaving in both large segments, one only in the first,
one only in the second, and one points the wrong way in the second. segment_book() returns the Book and the truth, so any
figure can be worked out for one segment with Book.history(..., only=truth["segments"][name]).
"""
import collections

import common as cm
from ext import health_options as H, health_oracle as O

BIG, EVENTS, SMALL, SMALL_EVENTS, BLANK = 39, 13, 12, 3, 3
PARTS = {"usage": ("predicts", "nothing"), "nps": ("predicts", "wrong"), "late_payment": ("nothing", "predicts"), "seat_utilisation": ("predicts", "predicts"), "support": ("nothing", "nothing")}
WANTS = {"predicts": "predicts", "nothing": "predicts nothing", "wrong": "points the wrong way"}


def members(o):
    """-> {segment: [names]}, largest first: the CRM's own segment, for names that stand for one account only."""
    seen = collections.Counter(a["name"] for a in o.w["accounts"])
    out = collections.defaultdict(list)
    for a in o.w["accounts"]:
        if a.get("segment") and seen[a["name"]] == 1 and not a.get("duplicate_of"):
            out[a["segment"]].append(a["name"])
    return dict(sorted(out.items(), key=lambda kv: (-len(kv[1]), kv[0])))


def segment_book(o):
    """-> (Book, truth) or None for a company that sells to one segment. truth: segments {name: [accounts]}, none [accounts],
    conflicting {account: (segment, segment)}, parts {segment: {signal: part}}, large [segments], small [segments]."""
    pool = members(o)
    large = [s for s, names in pool.items() if len(names) >= BIG + BLANK + 1][:2]
    if len(large) < 2:
        return None
    small = [s for s in pool if s not in large and len(pool[s]) >= SMALL][:1]
    r, b = o.rng("segments"), O.Book(o.asof, {})
    first, days = cm.month_start(o.asof), H.month_ends(o, 13)
    picked = {s: r.sample(pool[s], n) for s, n in zip(large + small, (BIG + BLANK, BIG + 1, SMALL))}
    truth = {"segments": {s: picked[s][:BIG] for s in picked}, "none": picked[large[0]][BIG:BIG + BLANK], "conflicting": {picked[large[1]][-1]: (large[1], large[0])},
             "parts": {}, "large": large, "small": small}
    gone = {}
    for s, names in picked.items():
        lost = set(r.sample(range(min(BIG, len(names))), EVENTS if s in large else SMALL_EVENTS))
        for i, a in enumerate(names):
            kind = None if i not in lost else "contraction" if i % 4 == 0 else "churn"
            gone[a] = bool(kind)
            b.moves[a] = {"joined": cm.add_months(first, -22), "events": [(cm.add_months(first, -r.randint(1, 7)), kind, 1.0 if kind == "churn" else round(r.uniform(0.3, 0.5), 2), False)] if kind else []}
            b.accounts[a] = {"start": cm.add_months(first, -18 + r.randint(0, 2)), "months": 24, "status": "Churned" if kind == "churn" else "Active", "value": round(o.unit * r.uniform(0.3, 6), 2), "rate": 1.0}

    def fill(signal, names, part, r):
        for a in names:
            left = b.moves[a]["events"][0] if b.moves[a]["events"] else None
            when = left[0] + 15 if left else first + 45
            seen = [d for d in days if d >= b.accounts[a]["start"] and not (left and left[1] == "churn" and d >= left[0])]
            g = H.draw(r, part, gone[a])
            if signal == "support":
                b.raw[signal][a] = {d: r.choice((0, 1, 2, 4, 6)) for d in seen[:1]}
                b.raw[signal][a] = {d: next(iter(b.raw[signal][a].values())) for d in seen}
            else:
                b.raw[signal][a] = H.series(r, signal, g, b, {"colours": False}, seen, when)

    for signal, (one, two) in PARTS.items():
        b.raw[signal] = {}
        for s, part in [*zip(large, (one, two)), *((s, one) for s in small)]:
            truth["parts"].setdefault(s, {})[signal] = part if s in large else "few"
            for attempt in range(80):
                b.forget()
                fill(signal, picked[s], part, o.rng(f"segments/{s}/{signal}/{attempt}"))
                if s in small or {verdict(b, signal, truth["segments"][s], rd) for rd in O.READINGS} == {WANTS[part]}:
                    break
            else:
                raise ValueError(f"{o.slug}: {signal} never plays '{part}' in {s}")
    b.forget()
    return b, truth


def verdict(b, signal, accounts, reading, share=0.2):
    return O.verdict(O.pairs(b.history([signal], reading, share, set(accounts))[0], signal), 0.02)


def build(o):
    """Write the book under renewals/x-ho/segments/; nothing runs on it yet."""
    made = segment_book(o)
    if not made:
        return
    b, truth = made
    of = {a: s for s, names in truth["segments"].items() for a in names} | {a: "" for a in truth["none"]} | {a: pair[0] for a, pair in truth["conflicting"].items()}
    contracts, wide = [], []
    for a, c in b.accounts.items():
        for seg in [of[a], *([truth["conflicting"][a][1]] if a in truth["conflicting"] else [])]:
            end = cm.add_months(c["start"], c["months"])
            contracts.append({"account": a, "contract_id": f"HZ{len(contracts) + 1:03d}", "segment": seg, "start": cm.iso(c["start"]), "end_date": cm.iso(end - 1), "renewal_date": cm.iso(end), "term_months": c["months"],
                              "auto_renew": "no", "notice_days": 30, "notice_basis": "calendar", "annual_value": f"{c['value']:.2f}", "currency": o.cur, "owner": o.people[len(contracts) % len(o.people)], "status": c["status"]})
    for a, d in sorted({(a, d) for s in b.raw for a, seen in b.raw[s].items() for d in seen}):
        line = {"account": a, "date": cm.iso(d)}
        for s in PARTS:
            v = b.raw[s][a][d]
            line.update(zip(H.WIDE[s], v if isinstance(v, tuple) else (v,)))
        wide.append(line)
    for name, rows in (("contracts", contracts), ("health_signals", wide), ("arr_movements", H.movements(o, b)), ("accounts", [{"account": a, "segment": of[a]} for a in b.accounts])):
        o.write(H.SKILL, f"segments/{name}.csv", rows)
