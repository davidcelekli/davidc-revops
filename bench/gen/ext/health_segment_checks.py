"""One health matrix per customer segment (revops-renewals, `segments` in the profile): jobs and checks.

Expected figures come from the method's text and the documented interface, worked out here and in health_oracle.py. The book is
health_segments.py's idea with more in it: in the two largest segments (39 customers each with history, 13 of them lost or
shrunk) a signal may foretell leaving in one and mean nothing, or the opposite, in the other; the third segment is too small
to judge; a few live customers have no segment, one the profile doesn't know, or two that disagree; and there are look-alikes
for each: a renewed contract under an old label, two names for one segment, a customer that moved, a gap that chance explains.
The company's own signal is ranked by percentile, on a scale that differs by segment, so ranking against everyone is wrong.

Not in ext.MODULES yet. Jobs start x-ho-seg-, finding types hs_.
"""
import collections
import math

import common as cm
from ext import health_options as H, health_oracle as O, health_profiles as P, health_segments as G

SKILL, MATRIX, SUMMARY, AT_RISK, ACCOUNTS = H.SKILL, H.MATRIX, H.SUMMARY, H.AT_RISK, "health_accounts.csv"
STEPS = "{skills}/../bench/gen/ext/health_segment_steps.py"
LIFT, SPEC, PAGE = H.LIFT, H.SPEC, "segments/README.md"
# The method now says how a percentile is counted. The day stays open: a loss may be dated to its month's first or last day, and
# a customer that stayed sits "at the end" of the file, which may go with either ("mixed").
READINGS = [O.Reading(d, "spread", "days", 50) for d in ("first", "last", "mixed")]
# signal -> its part in the two largest segments; "near" predicts, but not by more than chance against the other segment
PARTS = {"usage": ("predicts", "nothing"), "nps": ("predicts", "wrong"), "late_payment": ("nothing", "predicts"), "seat_utilisation": ("predicts", "predicts"),
         "support": ("nothing", "nothing"), "own": ("near", "nothing")}
WANT = {**G.WANTS, "near": "predicts"}
BLOCKS = {"SMB": ("Small business", "Starter accounts", "smb"), "Mid-market": ("Mid-market", "Growth accounts", "mid-market"), "Enterprise": ("Enterprise", "Key accounts", "enterprise")}
SHARE, NOBODY = 0.3, "Public bodies"


# ------------------------------------------------------------------ figures from the method's text

def rounded(x, places=2):
    """None when x is a hair from a rounding edge."""
    a, b = round(x - 1e-7, places), round(x + 1e-7, places)
    return a if a == b else None


def lift(pairs):
    """Event rate of the lowest third (a third of the accounts, rounded up) over the rate of all; ties at the edge count in part."""
    n, k = len(pairs), math.ceil(len(pairs) / 3)
    edge = sorted(s for s, _ in pairs)[k - 1]
    under, at = [e for s, e in pairs if s < edge - 1e-9], [e for s, e in pairs if abs(s - edge) <= 1e-9]
    return ((sum(under) + sum(at) * (k - len(under)) / len(at)) / k) / (sum(e for _, e in pairs) / n)


def significant(p, q):
    """Is the gap between two AUCs more than chance? -> (gap, threshold)."""
    se2 = sum((len(x) + 1) / (12 * ev * (len(x) - ev)) for x in (p, q) for ev in [sum(e for _, e in x)])
    return abs(O.auc(p) - O.auc(q)), 1.96 * math.sqrt(se2)


class Part(O.Book):
    def lead_day(self, account, month, reading, signals):
        if reading.day == "mixed":
            left = any(e[1] == "churn" or e[2] >= SHARE for e in self.moves[account]["events"])
            reading = reading._replace(day="first" if left else "last")
        return super().lead_day(account, month, reading, signals)


def part_of(b, names):
    """The book as one segment sees it: every rank is among these accounts only."""
    s = Part(b.asof, {})
    s.scales = b.scales
    s.accounts = {a: c for a, c in b.accounts.items() if a in names}
    s.moves = {a: m for a, m in b.moves.items() if a in names}
    s.champion = {a: c for a, c in b.champion.items() if a in names}
    s.raw = {sig: {a: d for a, d in days.items() if a in names} for sig, days in b.raw.items()}
    return s


class View:
    """One matrix: the accounts it looks at, its weights and bands, and everything that follows."""

    def __init__(self, b, names, start, ruled=(), bands=(80, 60)):
        self.b, self.start, self.ruled, self.bands = part_of(b, names), start, ruled, bands
        self.cal = []
        for rd in READINGS:
            h, counts = self.b.history(list(start), rd, SHARE)
            self.cal.append((h, counts, {s: O.pairs(h, s) for s in start if s != "champion"}, O.score_pairs(h, start)))
        self.verdicts = {s: O.agreed(O.verdict(c[2][s], 0.012) for c in self.cal) for s in self.cal[0][2]}
        self.aucs = {s: O.agreed(rounded(O.auc(c[2][s])) if O.auc(c[2][s]) is not None else None for c in self.cal) for s in self.cal[0][2]}
        self.small = O.agreed(len(c[3]) < O.BAR_N or sum(e for _, e in c[3]) < O.BAR_EVENTS for c in self.cal)
        self.recommended = None
        if self.small is False and all(self.verdicts.values()) and all(self.aucs[s] is not None for s, v in self.verdicts.items() if v == "predicts" and s not in ruled):
            self.recommended = O.recommended({s: (self.aucs[s] or 0.5, v) for s, v in self.verdicts.items()}, start, ruled_out=ruled)
        self.weights = start

    def printed(self, a):
        """The score to one decimal, or None when rounding the signals first or not would print another one."""
        values = self.b.now(a, list(self.weights), READINGS[0])
        ways = [O.weighted({s: None if v is None else round(v, p) for s, v in values.items()}, self.weights)[0] for p in (1, 9)]
        return O.agreed(rounded(x, 1) for x in ways) if None not in ways else None

    def score(self, a):
        """-> (score or None, coverage, band or None when the day's rounding could change it)."""
        c, m = self.b.accounts[a], self.b.moves[a]
        if cm.add_months(m["joined"], O.TENURE) > self.b.asof:
            return None, None, "not scored: new account"
        values = {s: (round(v, 1) if v is not None else None) for s, v in self.b.now(a, list(self.weights), READINGS[0]).items()}
        s, cov = O.weighted(values, self.weights)
        if cov < O.MIN_COVERAGE:
            return None, cov, "not assessed"
        green, red = self.bands
        return s, cov, None if min(abs(s - green), abs(s - red)) < 0.11 else "Green" if s >= green else "Yellow" if s >= red else "Red"


# ------------------------------------------------------------------ the book

class Story:
    pass


def book(o):
    """-> Story: b, segs {segment: names}, large, small, and the named cases."""
    pool = G.members(o)
    extra = 12
    large = [s for s in pool if len(pool[s]) >= G.BIG + extra][:2]
    small = [s for s in pool if s not in large and len(pool[s]) >= G.SMALL][:1]
    if not large:
        raise ValueError(f"{o.slug}: no segment is large enough to judge")
    r, t = o.rng("segments/book"), Story()
    t.large, t.small = large, small
    f = P.FITS.get(o.slug, P.OTHER)
    t.own, t.direction = next(((n, d) for n, d, _ in f.own if d == "lower"), f.own[2][:2])
    picked = {s: r.sample(pool[s], G.BIG + extra if s in large else G.SMALL) for s in large + small}
    one, two = large[0], large[-1]
    t.lead = large[o.n % len(large)]   # the one PARTS names first
    t.parts = {name: dict(zip([t.lead, *(s for s in large if s != t.lead)], parts)) for name, parts in PARTS.items()}
    t.segs = {s: picked[s][:G.BIG] for s in picked}
    tail = {s: picked[s][G.BIG:] for s in large}
    take = lambda s, n: [tail[s].pop() for _ in range(n)]  # noqa: E731
    t.blank, t.unmapped = take(one, 3), take(one, 2)
    t.conflict = take(two, 1) if small or len(large) > 1 else []
    t.new, t.thin, t.renewed, t.dual = take(one, 1)[0], take(one, 1)[0], take(one, 1)[0], take(one, 1)[0]
    t.moved = take(two, 1)[0] if len(large) > 1 else None
    t.segs[one] += [t.new, t.thin, t.renewed, t.dual]
    if t.moved:
        t.segs[two].append(t.moved)
    t.outside = t.blank + t.unmapped + t.conflict
    t.everyone = [a for names in t.segs.values() for a in names] + t.outside
    first, days = cm.month_start(o.asof), H.month_ends(o, 13)
    kind = {}
    fates = {}
    for s in picked:
        base = t.segs[s][:G.BIG]
        lost = r.sample(base, G.EVENTS if s in large else G.SMALL_EVENTS)
        fates.update({a: "contraction" if i % 4 == 0 else "churn" for i, a in enumerate(lost)})
        for a in [x for x in base if x not in lost][:2]:   # a fall that the profile's own line (0.3) does not count
            kind[a] = 0.24
    t.other = "USD" if o.cur != "USD" else "EUR"
    t.alt = set()
    for s in large:
        t.alt |= set(r.sample([a for a in t.segs[s][:G.BIG] if fates.get(a) != "churn"], 7))

    def fresh(attempt):
        b, q = O.Book(o.asof, {}), o.rng(f"segments/fates/{attempt}")
        b.scales[t.own] = (t.direction, None)
        for a in t.everyone:
            k = fates.get(a)
            events = [(cm.add_months(first, -q.randint(1, 7)), k, 1.0 if k == "churn" else round(q.uniform(0.4, 0.6), 2), False)] if k else \
                [(cm.add_months(first, -q.randint(2, 6)), "contraction", kind[a], False)] if a in kind else []
            b.moves[a] = {"joined": cm.add_months(first, -2 if a == t.new else -22), "events": events}
            b.accounts[a] = {"start": cm.add_months(first, -2 if a == t.new else -18 + q.randint(0, 2)), "months": 24, "status": "Churned" if k == "churn" else "Active",
                             "value": round(o.unit * q.uniform(0.3, 6), 2), "rate": 1.0}
        for s in t.segs:   # the champion is in place at one customer of each segment, gone at two others
            live = [a for a in t.segs[s][:G.BIG] if fates.get(a) != "churn"]
            for a, v in zip(q.sample(live, 3), (100.0, 0.0, 0.0)):
                b.champion[a] = v
        return b

    def fill(b, signal, names, part, q, low):
        b.raw.setdefault(signal, {})
        for a in names:
            m = b.moves[a]
            k = fates.get(a)
            calm = a in (t.dual, t.renewed, *t.conflict)
            when = m["events"][0][0] + 15 if k else first + 45 if not calm and cm.sha(a)[0] in "0123456" else first + 200
            seen = [d for d in days if d >= b.accounts[a]["start"] and not (k == "churn" and d >= m["events"][0][0])]
            if part == "near":
                g = min(0.97, max(0.03, q.gauss(0.45 if k else 0.62, 0.2)))
            else:
                g = 0.9 if calm else H.draw(q, part, bool(k))
            if signal == "support":
                v = 0 if calm else q.choice((0, 0, 1, 2, 4, 6))
                b.raw[signal][a] = {d: v for d in seen}
            elif signal == t.own:
                up = g if t.direction == "higher" else 1 - g
                flip = 1 - up
                b.raw[signal][a] = {d: round(low + 50 * (flip if when - 62 < d else up), 1) for d in seen}
            else:
                b.raw[signal][a] = H.series(q, signal, g, b, {"colours": False}, seen, when)
        if signal in ("usage", "seat_utilisation", "support", t.own) and t.thin in b.raw[signal]:
            del b.raw[signal][t.thin]   # two small signals are all there is on this customer

    def ok(b, signal, pairs_wanted):
        got = {}
        for s, part in pairs_wanted:
            v = View(b, set(t.segs[s]), {signal: 1})
            if v.verdicts[signal] != WANT[part] or (v.aucs[signal] is None and signal != t.own):
                return False
            got[s] = [c[2][signal] for c in v.cal]
        for p, q in zip(*got.values()) if len(got) == 2 else ():
            gap, line = significant(p, q)
            want = {"usage": True, "late_payment": True, "own": False}.get(signal if signal != t.own else "own")
            if want is not None and (gap < line + 0.02 if want else gap > line - 0.02):
                return False
        return True

    best = None
    for outer in range(25):
        b = fresh(outer)
        for name, parts in PARTS.items():
            signal = t.own if name == "own" else name
            for attempt in range(400):
                b.raw.pop(signal, None)
                b.forget()
                q = o.rng(f"segments/{signal}/{outer}/{attempt}")
                for i, s in enumerate(t.segs):
                    part = t.parts[name][s] if s in large else "wrong" if name == "nps" else "predicts"
                    fill(b, signal, t.segs[s], part, q, (5, 40, 75)[i])
                fill(b, signal, t.outside, "nothing", q, 20)
                if ok(b, signal, list(t.parts[name].items())):
                    break
            else:
                raise ValueError(f"{o.slug}: {signal} never plays {parts}")
        b.forget()
        t.b = b
        views(o, t)
        calm = [t.dual, t.renewed, *t.conflict]   # two contracts: their value on the list is not stated, so they must not be on it
        if any(not v.weights for v in t.views.values()) or any(t.view_of(a).score(a)[2] in ("Red", None) for a in calm):
            continue
        known = 1 + (t.company.recommended is not None)
        if best is None or known > best[0]:
            best = (known, b)
        if known == 2:
            break
    if best is None:
        raise ValueError(f"{o.slug}: no draw gives whole weights and calm two-contract customers")
    t.b = best[1]
    views(o, t)
    return t


def views(o, t):
    """The company's profile, its blocks, and one View per matrix."""
    f = P.FITS.get(o.slug, P.OTHER)
    motion = P.MOTION.get(o.c["motion"], "")
    top = {k: v for k, v in (("pricing", f.pricing), ("motion", motion), ("product", f.product)) if v}
    top["signals"] = {t.own: {"weight": 12, "direction": t.direction, "scale": "percentile", "label": t.own.replace("_", " ")}}
    top["contraction_share"] = SHARE
    present = ["usage", "seat_utilisation", "support", "nps", "late_payment", t.own, "champion"]
    start = O.start_weights(top, present)
    out = [s for s in present if O.fits(top, s) is False]
    t.top, t.blocks, t.views, t.used = top, {}, {}, {}
    t.company = View(t.b, set(t.everyone), start, out)
    tuned = t.lead   # the segment whose team set its own weights and lines
    for s in t.segs:
        name, label, dim = BLOCKS[s]
        block = {"labels": [s, label] if name != s else [label], "segment": dim}
        w, lines = dict(start), (80, 60)
        ruled = list(out)
        if s == tuned:
            block["signals"] = {t.own: {"weight": 30}, "nps": {"weight": 5}}
            block["bands"] = {"green": 70, "red": 50}
            w.update({t.own: 30, "nps": 5})
            lines = (70, 50)
        else:
            block["weights"] = "recommended"
        if s in t.small:
            if o.n % 2 and "seat_utilisation" not in out:
                block["pricing"] = "usage"
                w["seat_utilisation"], ruled = 0, ruled + ["seat_utilisation"]
            else:
                block["signals"] = {"support": {"weight": 14}}
                w["support"] = 14
        v = View(t.b, set(t.segs[s]), w, ruled, lines)
        used = "start"
        if "weights" in block:
            if v.small is False:
                used, v.weights = "recommended", v.recommended
            elif v.small and t.company.small is False:
                used, rec = "recommended, company-wide", t.company.recommended
                v.weights = None if rec is None else {**rec, **({"support": 14} if "signals" in block else {}), **{x: 0 for x in ruled}}
        t.blocks[name], t.views[s], t.used[s] = block, v, used
    t.tuned = tuned
    t.blocks[NOBODY] = {"labels": ["Municipal"], "segment": "enterprise"}
    home = {a: s for s, names in t.segs.items() for a in names}
    t.home = home
    t.view_of = lambda a: t.views[home[a]] if a in home else t.company


# ------------------------------------------------------------------ the files

def files(o, t):
    b, contracts, wide, long = t.b, [], [], []
    styles = {}
    for s in t.segs:
        name, label, _ = BLOCKS[s]
        styles[s] = (label, s.upper().replace("-", " "), s)
    count = collections.Counter()

    def line(a, seg, start, months, value, status, **kw):
        end = cm.add_months(start, months)
        contracts.append({"account": a, "contract_id": f"HS{len(contracts) + 1:03d}", "segment": seg, "start": cm.iso(start), "end_date": cm.iso(end - 1), "renewal_date": cm.iso(end), "term_months": months,
                          "auto_renew": "no", "notice_days": 30, "notice_basis": "calendar", "annual_value": f"{value:.2f}", "currency": t.other if a in t.alt else o.cur,
                          "owner": o.people[len(contracts) % len(o.people)], "status": status})

    t.label = {}
    for a, c in b.accounts.items():
        s = t.home.get(a)
        seg = "" if a in t.blank else "Reseller" if a in t.unmapped else styles[s or t.large[-1]][count[s] % 3]
        count[s] += 1
        t.label[a] = seg
        if a == t.renewed:   # last year's contract carries another segment's name, and is over
            other = (t.large[1:] + t.small + [None])[0]
            line(a, styles[other][0] if other else "Reseller", cm.add_months(c["start"], -13), 12, c["value"], "Renewed")
        line(a, seg, c["start"], c["months"], c["value"], c["status"])
        if a in t.conflict:
            line(a, styles[t.large[0] if len(t.large) > 1 else t.small[0] if t.small[0] != s else t.large[0]][0], c["start"], c["months"], c["value"], "Active")
            if len(t.large) == 1:   # taken from the one large segment, so the second name is the small one's
                contracts[-2]["segment"] = styles[t.large[0]][0]
        if a == t.dual:
            line(a, styles[s][0] if seg != styles[s][0] else styles[s][1], c["start"], c["months"], c["value"], "Active")
    wide_signals = ["usage", "seat_utilisation", "support", "nps", "late_payment"]
    stamps = sorted({(a, d) for s in b.raw for a, ds in b.raw[s].items() for d in ds})
    last = max(d for _, d in stamps)
    for a, d in stamps:
        s = t.home.get(a)
        x = {"account": a, "date": cm.iso(d)}
        seg = t.label[a]
        if a == t.moved:
            seg = styles[t.large[0]][0] if d < last - 100 else "" if d == last else styles[t.large[1]][0]
        x["segment"] = seg
        for sig in wide_signals:
            v = b.raw[sig].get(a, {}).get(d)
            x.update(zip(H.WIDE[sig], v if isinstance(v, tuple) else ("" if v is None else v,) * len(H.WIDE[sig])))
        wide.append(x)
        if d in b.raw[t.own].get(a, {}):
            long.append({"account": a, "date": cm.iso(d), "signal": t.own, "value": b.raw[t.own][a][d]})
    contacts = [{"account": a, "contact": f"{cm.FIRST[i % len(cm.FIRST)]} {cm.FIRST[(i * 7 + 3) % len(cm.FIRST)]}son", "role": "Champion", "last_activity": cm.iso(o.asof - 9), "left": "no" if v else "yes"}
                for i, (a, v) in enumerate(b.champion.items())]
    moves = [{**m, "currency": t.other if m["account"] in t.alt else o.cur} for m in H.movements(o, b)]
    few = set(sorted(a for a in t.everyone if a not in t.home or t.home[a] in t.small)[:8]) | set(t.segs[t.large[0]][:8])
    drop = lambda rows: [{k: v for k, v in x.items() if k != "segment"} for x in rows]  # noqa: E731
    W = lambda name, rows: o.write(SKILL, f"seg/{name}.csv", rows)  # noqa: E731
    own = W("signals_long", long), W("contacts", contacts), W("arr_movements", moves)
    common = {"signals-long": own[0], "contacts": own[1], "arr-movements": own[2]}
    labelled, plain = W("labelled/contracts", contracts), W("plain/contracts", drop(contracts))
    t.contracts, t.few = contracts, few
    return {"by contract": {"contracts": labelled, "signals": W("plain/health_signals", drop(wide)), **common},
            "by signal": {"contracts": plain, "signals": W("labelled/health_signals", wide), **common},
            "no column": {"contracts": plain, "signals": f"{{data}}/{SKILL}/{o.sub}/seg/plain/health_signals.csv", **common},
            "short": {"contracts": labelled, "signals": f"{{data}}/{SKILL}/{o.sub}/seg/plain/health_signals.csv", **common, "arr-movements": W("arr_movements_short", [m for m in moves if m["account"] in few])}}


# ------------------------------------------------------------------ jobs and checks

def ptr(p, **kw):
    return H.ptr(p, **kw)


def base(s):
    return f"/segments/matrices/{BLOCKS[s][0]}"


def figures(o, t, run):
    """Per segment: calibration, verdicts, weights, the account rows."""
    J = MATRIX
    for s, v in t.views.items():
        name, at, big = BLOCKS[s][0], base(s), s in t.large
        tag = s.lower()
        n = O.agreed(len(c[3]) for c in v.cal)
        ev = O.agreed(sum(e for _, e in c[3]) for c in v.cal)
        o.num("hs_segment_outcomes", f"{tag}-n", run, J, ptr(at + "/calibration/score/accounts"), n, f"customers of {name} with a score 120 days before", LIFT)
        o.num("hs_segment_outcomes", f"{tag}-events", run, J, ptr(at + "/calibration/score/events"), ev, f"of them left or shrank by {SHARE:.0%}: the line set for the whole company holds here too", LIFT)
        o.yes("hs_small_sample_said", f"{tag}-size", run, J, ptr(at + "/calibration/small_sample", equals=not big), f"{ev} events among {n}: the bar is ten and thirty", LIFT)
        for sig, verdict in v.verdicts.items():
            if verdict:
                o.yes("hs_segment_verdict", f"{tag}-{sig}", run, J, H.find(at + "/calibration/rows", {"signal": sig, "verdict": verdict}), f"{sig} within {name}", LIFT, hard=sig in ("nps", t.own))
            if big and v.aucs[sig]:
                o.num("hs_segment_auc", f"{tag}-{sig}", run, J, H.find(at + "/calibration/rows", {"signal": sig}, "auc"), v.aucs[sig], f"{sig} within {name}, ranked among its own customers", LIFT)
                li = O.agreed(rounded(lift(c[2][sig])) for c in v.cal)
                if li:
                    o.num("hs_segment_lift", f"{tag}-{sig}", run, J, H.find(at + "/calibration/rows", {"signal": sig}, "lift_lowest_third"), li, f"{sig} within {name}", LIFT)
        if big and v.recommended:
            for sig, w in v.recommended.items():
                if sig == "champion":
                    continue
                loc = ptr(f"{SUM}/{name}/recommended_weights/{sig}")
                if w:
                    o.num("hs_segment_recommended", f"{tag}-{sig}", run, SUMMARY, loc, w, f"{sig}: its share of what predicts in {name}", LIFT)
                else:
                    o.yes("hs_segment_recommended_none", f"{tag}-{sig}", run, SUMMARY, ptr(f"{SUM}/{name}/recommended_weights/{sig}", regex_value=r"^0(\.0)?$"), f"{sig} says nothing, or the opposite, in {name}", LIFT)
        o.yes("hs_weights_used", tag, run, J, ptr(at + "/weights_used", equals=t.used[s]), f"{name}: " + ("its own block keeps the company's setting" if s == t.tuned else "the block asks for recommended weights"))
        if v.weights:
            for sig, w in v.weights.items():
                if w:
                    o.num("hs_segment_weight", f"{tag}-{sig}", run, SUMMARY, ptr(f"{SUM}/{name}/weights/{sig}"), w, f"{name}: {t.used[s]}", hard=sig == t.own)
        if not big:
            o.yes("hs_fallback_labelled", tag, run, J, ptr(at + "/calibration/fallback/source", equals="company-wide calibration"), f"{name} has too few outcomes of its own", LIFT)
            o.yes("hs_fallback_labelled", f"{tag}-text", run, J, ptr(at + "/calibration/fallback/text", regex_value="(?i)company.?wide"), "said in words, not only used", LIFT, cls="robust")
            o.no("hs_small_no_recommendation", tag, run, SUMMARY, ptr(f"{SUM}/{name}/recommended_weights", regex_value=r"\d"), ptr(f"{SUM}/{name}"), f"{ev} events are too few to fit weights to {name}", LIFT)
        else:
            o.no("hs_fallback_labelled", f"{tag}-not", run, SUMMARY, ptr(f"{SUM}/{name}/fallback", regex_value="(?i)company"), ptr(f"{SUM}/{name}"), f"{name} stands on its own history", LIFT)
    o.num("hs_segment_empty", "nobody", run, J, ptr(f"/segments/matrices/{NOBODY}/accounts_in_segment"), 0, "in the profile, and no customer carries it")


SUM = "/health_matrix/segments/matrices"


def rows(o, t, run):
    """health_accounts.csv and who went where."""
    for s, v in t.views.items():
        name, tag = BLOCKS[s][0], s.lower()
        if not v.weights:
            continue
        live = [a for a in t.segs[s] if t.b.accounts[a]["status"] == "Active"]
        got = {a: v.score(a) for a in live}
        whole = {a: t.company.score(a) for a in live}
        usable = [a for a in live if got[a][0] and whole[a][0] and v.printed(a) and t.company.printed(a) and got[a][2] and whole[a][2]]
        usable.sort(key=lambda a: -abs(got[a][0] - whole[a][0]))
        split = [a for a in usable if got[a][2] != whole[a][2]][:2]
        for i, a in enumerate(dict.fromkeys(split + usable[:2] + usable[-1:])):
            sc, cov, bd = got[a]
            key = {"account": a, "matrix_used": name}
            o.num("hs_account_score", f"{tag}-{i}", run, ACCOUNTS, H.row({"account": a}, field="score"), v.printed(a), f"{a} on {name}'s weights and ranks; company-wide {whole[a][0]:.1f}", hard=True)
            o.num("hs_account_coverage", f"{tag}-{i}", run, ACCOUNTS, H.row({"account": a}, field="coverage"), round(cov, 3), f"{a}: the share of {name}'s weight its signals carry")
            o.yes("hs_account_band", f"{tag}-{i}", run, ACCOUNTS, H.row({**key, "segment": name, "band": bd}), f"{a}: {sc:.1f} on {name}'s lines {v.bands[0]} and {v.bands[1]}")
            o.num("hs_company_wide_beside", f"{tag}-{i}", run, ACCOUNTS, H.row({"account": a}, field="company_wide_score"), t.company.printed(a), f"{a} on the company-wide matrix")
            o.yes("hs_company_wide_beside", f"{tag}-{i}-band", run, ACCOUNTS, H.row({"account": a, "company_wide_band": whole[a][2]}), f"{a} on the company-wide matrix")
    for tag, names, why in (("blank", t.blank, "no segment"), ("unmapped", t.unmapped, "segment not in the profile"), ("conflict", t.conflict, "conflicting segments")):
        for i, a in enumerate(names):
            o.yes("hs_outside_listed", f"{tag}-{i}", run, MATRIX, H.find("/segments/company_wide_accounts", {"account": a, "reason": why}), f"{a}: {why}")
            o.yes("hs_outside_company_wide", f"{tag}-{i}", run, ACCOUNTS, H.row({"account": a, "matrix_used": "company-wide", "why_company_wide": why}), f"{a}: {why}")
            sc, _, bd = t.company.score(a)
            if sc and bd and t.company.printed(a):
                o.num("hs_outside_score", f"{tag}-{i}", run, ACCOUNTS, H.row({"account": a}, field="score"), t.company.printed(a), f"{a} is ranked among everyone")
        if names:
            o.num("hs_outside_counted", tag, run, MATRIX, ptr(f"/segments/company_wide_by_reason/{why}"), len(names), why)
    o.yes("hs_unmapped_named", "label", run, MATRIX, ptr("/segments/unmapped_labels", regex_value="Reseller"), "the label to add to the profile")
    for a in t.conflict:
        o.yes("hs_conflict_named", "conflict", run, MATRIX, H.find("/segments/conflicts", {"account": a}), f"{a}: two open contracts, two segments")
    for tag, a, why in (("renewed", t.renewed, "the contract under the other name is over"), ("dual", t.dual, "both names lead to one block")):
        o.no("hs_conflict_named", tag, run, MATRIX, H.find("/segments/conflicts", {"account": a}), ptr("/segments/conflicts"), f"{a}: {why}", hard=True)
        o.yes("hs_label_matched", tag, run, ACCOUNTS, H.row({"account": a, "segment": BLOCKS[t.large[0]][0], "why_company_wide": None}), f"{a}: {why}", hard=True)
    o.yes("hs_new_not_scored", "new", run, ACCOUNTS, H.row({"account": t.new, "band": "not scored: new account", "score": None}), f"{t.new} has paid for two months", hard=True)
    if t.view_of(t.thin).weights and t.view_of(t.thin).score(t.thin)[2] == "not assessed":
        o.yes("hs_thin_not_assessed", "thin", run, ACCOUNTS, H.row({"account": t.thin}, regex={"band": "(?i)^not assessed"}), f"{t.thin}: payment and NPS only, under half the weight")


def differences(o, t, run):
    """Only between the two segments that are large enough, and only when the gap is more than chance."""
    D = "/segments/differences"
    here = ptr(D)
    if len(t.large) == 2:
        pair = list(t.parts["usage"])
        one, two = (BLOCKS[s][0] for s in pair)
        va, vb = (t.views[s] for s in pair)
        for name, parts in PARTS.items():
            sig = t.own if name == "own" else name
            good, other, v, w = (one, two, va, vb) if parts[0] in ("predicts", "near") else (two, one, vb, va)
            say = f"AUC {O.auc(v.cal[0][2][sig]):.2f} in {good}, {O.auc(w.cal[0][2][sig]):.2f} in {other}"
            if parts == ("predicts", "wrong"):
                o.yes("hs_opposite_directions", sig, run, MATRIX, H.find(D, {"signal": sig, "kind": "opposite directions", "predicts_in": good, "other": other, "auc_predicts": v.aucs[sig], "auc_other": w.aucs[sig]}), say, LIFT, hard=True)
            elif set(parts) == {"predicts", "nothing"}:
                o.yes("hs_predicts_in_one", sig, run, MATRIX, H.find(D, {"signal": sig, "kind": "predicts in one only", "predicts_in": good, "other": other}), say + ": more than chance", LIFT)
            else:
                o.no("hs_no_false_difference", sig, run, MATRIX, H.find(D, {"signal": sig}), here, say + (": the gap is within chance" if parts[0] == "near" else ": no difference to report"), LIFT, hard=parts[0] == "near")
    for s in t.small:
        name = BLOCKS[s][0]
        for k in ("predicts_in", "other"):
            o.no("hs_no_small_difference", f"{s.lower()}-{k}", run, MATRIX, H.find(D, {k: name}), here, f"{name} has {G.SMALL_EVENTS} events: nothing it seems to show is called a difference", LIFT, hard=True)
    if len(t.large) == 1:
        o.no("hs_no_small_difference", "single", run, MATRIX, H.find(D, {}, regex={"signal": "."}), here, "only one segment has the history to compare", LIFT, hard=True)


def ranking(o, t, run):
    """at_risk.csv: Red, then Yellow, then Green (the last two only for a champion who left); one currency at a time; largest first."""
    listed = []
    for a, c in t.b.accounts.items():
        if c["status"] != "Active":
            continue
        v = t.view_of(a)
        if not v.weights:
            return
        _, _, bd = v.score(a)
        if bd is None:
            return
        gone = t.b.champion.get(a) == 0.0
        if bd == "Red" or gone:
            listed.append(((["Red", "Yellow", "not assessed", "Green"].index(bd) if bd in ("Red", "Yellow", "Green") else 2, t.other if a in t.alt else o.cur, -c["value"]), a, v.score(a)[0]))
    listed.sort()
    n = len(listed)
    by_score = {a: i for i, (_, a, _) in enumerate(sorted(listed, key=lambda x: x[2] or 0))}
    show = sorted(range(n), key=lambda i: -abs(i - by_score[listed[i][1]]))[:3]
    for i in sorted({0, n - 1, *show}):
        (b, cur, value), a, _ = listed[i]
        s = t.home.get(a)
        o.num("hs_at_risk_rank", f"rank-{i}", run, AT_RISK, H.row({"account": a}, field="risk_rank"), i + 1, f"{a}: {('Red', 'Yellow', 'not assessed', 'Green')[b]}, {cur} {-value:.2f}; place {by_score[a] + 1} if sorted by score", hard=i in show)
        o.yes("hs_at_risk_matrix", f"matrix-{i}", run, AT_RISK, H.row({"account": a, "matrix_used": BLOCKS[s][0] if s else "company-wide"}), f"{a}: the matrix its band comes from")
    calm = next((a for a, c in t.b.accounts.items() if c["status"] == "Active" and t.home.get(a) == t.tuned and t.b.champion.get(a) != 0.0 and (t.views[t.tuned].score(a)[2] in ("Yellow", "Green")) and t.company.score(a)[2] == "Red"), None)
    if calm:
        o.no("hs_at_risk_not_listed", "calm", run, AT_RISK, H.row({"account": calm}), {"kind": "text", "regex": "risk_rank"}, f"{calm}: red company-wide, not red on its own segment's lines", hard=True)


SPOIL = [("pricng", lambda b: b.update(pricng="seat"), "pricng"), ("weigths", lambda b: b.update(weigths="start"), "weigths"), ("expansion", lambda b: b.update(expansion_owner="CSM"), "expansion_owner"),
         ("lines", lambda b: b.update(bands={"green": 60, "red": 60}), "red|green|bands"), ("band-key", lambda b: b.update(bands={"green": 80, "amber": 60}), "amber"),
         ("motion", lambda b: b.update(motion="inbound"), "motion"), ("twice", None, "Municipal"), ("signal-key", lambda b: b.update(signals={"nps": {"wieght": 10}}), "wieght")]


def build(world, data_dir):
    o = H.Lane(world, data_dir)
    o.sub = H.SUB
    t = book(o)
    data = files(o, t)
    prof = {**t.top, "segments": t.blocks}

    def step(files_, profile, out="{run}", name="run"):
        path = o.write(SKILL, f"seg/{profile[0]}.json", profile[1])
        return {"name": name, "argv": ["python3", H.SCRIPT, *(x for k, v in files_.items() for x in (f"--{k}", v)), "--profile", path, "--as-of", "{as_of}", "--out", out]}

    full, top = ("profile_segments", prof), ("profile_company", t.top)
    run = "seg-contracts"
    o.job(SKILL, run, [step(data["by contract"], full)])
    figures(o, t, run)
    rows(o, t, run)
    differences(o, t, run)
    ranking(o, t, run)
    for s in t.segs:
        o.yes("hs_report_names_segment", s.lower(), run, "health_matrix.md", {"kind": "text", "regex": rf"^## Segment: {BLOCKS[s][0]}"}, "each segment has its own section", cls="robust")
    o.yes("hs_report_names_segment", "report", run, "report.md", {"kind": "text", "regex": "^### By segment"}, "the report shows the segments side by side", cls="robust")

    run = "seg-signals"   # the only segment column is on the monthly signals
    o.job(SKILL, run, [step(data["by signal"], full)])
    if t.moved:
        o.yes("hs_moved_follows_latest", "moved", run, ACCOUNTS, H.row({"account": t.moved, "matrix_used": BLOCKS[t.large[1]][0]}), f"{t.moved} moved segment four months ago; the newest month has no label", hard=True)
        o.no("hs_conflict_named", "moved", run, MATRIX, H.find("/segments/conflicts", {"account": t.moved}), ptr("/segments/conflicts"), f"{t.moved} moved: that is not a conflict", hard=True)
    for i, a in enumerate(t.blank[:1] + t.unmapped[:1]):
        why = "no segment" if a in t.blank else "segment not in the profile"
        o.yes("hs_outside_company_wide", f"signals-{i}", run, ACCOUNTS, H.row({"account": a, "matrix_used": "company-wide", "why_company_wide": why}), f"{a}: {why}")

    run = "seg-none"      # no block: nothing new, and the segment column changes nothing
    compare = {"name": "compare", "argv": ["python3", STEPS, "compare", "{run}/same.txt", "with and without the column", "{run}/with", "{run}/without", "with and without the block", "{run}/with", "{run}/block"]}
    o.job(SKILL, run, [step(data["by contract"], top, "{run}/with", "column, no block"), step(data["no column"], top, "{run}/without", "no column, no block"), step(data["by contract"], full, "{run}/block", "block"), compare])
    says = lambda what: {"kind": "text", "regex": f"^{what}$"}  # noqa: E731
    for f in (AT_RISK, "renewal_calendar.csv", "health_matrix.json", "health_matrix.md"):   # report.md names the column it did not read
        o.yes("hs_no_block_same_bytes", f.replace(".", "-"), run, "same.txt", says(f"with and without the column: {f}: same"), "without a block the segment column is not read", cls="robust")
    o.yes("hs_no_block_same_bytes", "data", run, "same.txt", says("with and without the column: company-wide matrix: same"), "without a block the segment column is not read", cls="robust")
    o.yes("hs_company_wide_unchanged", "matrix", run, "same.txt", says("with and without the block: company-wide matrix: same"), "the company-wide matrix is the same with the block", cls="robust")
    o.no("hs_no_block_no_segments", "accounts", run, "same.txt", says("with and without the column: health_accounts.csv: .*"), says("with and without the block: health_accounts.csv: only in one"), "the file is written only with the block")
    o.no("hs_no_block_no_segments", "json", run, "with/health_matrix.json", ptr("/segments"), ptr("/calibration"), "no block, no key")

    if t.small:
        run = "seg-short"
        o.job(SKILL, run, [step(data["short"], full)])
        for s in t.segs:
            at = base(s)
            o.yes("hs_no_fallback_when_all_small", s.lower(), run, MATRIX, ptr(at + "/calibration/fallback/source", regex_value="^none: company-wide history too small"), "a history this short fits nobody", LIFT)
            o.yes("hs_no_fallback_when_all_small", f"{s.lower()}-weights", run, MATRIX, ptr(at + "/weights_used", equals="start"), "so the start weights stay", LIFT)

    first = BLOCKS[t.large[0]][0]
    for k in range(3):
        tag, spoil, key = SPOIL[(o.n // 2 + 3 * k) % len(SPOIL)]
        bad = {n: dict(x) for n, x in t.blocks.items()}
        if spoil:
            spoil(bad[first])
        else:
            bad[first]["labels"] = bad[first]["labels"] + ["municipal"]
        o.job(SKILL, f"seg-bad-{tag}", [step(data["by contract"], (f"profile_bad_{tag}", {**t.top, "segments": bad}))])
        o.yes("hs_bad_block_refused", "refused", f"seg-bad-{tag}", "", {"kind": "exit_code", "code": "nonzero", "stdout_regex": f"(?i){key}"}, f"one wrong entry in a block: the run stops and names {key}", cls="robust")
    return {"jobs": o.jobs, "checks": o.checks}
