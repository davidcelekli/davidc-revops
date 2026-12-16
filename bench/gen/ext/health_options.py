"""Cohort 3: the renewals skill's health matrix, fitted to each company, and the skill options no other job uses.

Each company gets a customer book of its own: the pricing, product, links and go-live steps in health_profiles.py, eighteen
months of dated signals and real outcomes. Every signal is given a part before any value is drawn: it foretells who leaves,
says nothing, points the wrong way, was read for too few customers, never varies, doesn't fit the way the company charges,
or is the CSM's own opinion. health_oracle.py works the expected figures out from the method's text; a value is keyed only
when every reading the text allows gives the same one. health_flags.py holds the jobs for the other unused options.

A dozen accounts ("probes") have no ARR history: their present signals are known exactly, so their score, band and place
on the at-risk list can be worked out by hand. One finding type per promise, all starting hm_ or ho_.
"""
import csv
import json
from pathlib import Path

import common as cm
from ext import health_oracle as O, health_profiles as P

SKILL, SUB, SCRIPT = "renewals", "x-ho", "{skills}/revops-renewals/scripts/renewals.py"
TOL = 0.005
SPEC, LIFT, AREA = "templates/customer-health-score-spec.md", "metrics/health-score-churn-lift.md", "areas/customer-success.md"
MATRIX, SUMMARY, AT_RISK = "health_matrix.json", "renewals_summary.json", "at_risk.csv"
TRENDS = {"api_keys_active": (40, 900), "active_users_trend": (900, 9000), "transaction_volume": (30000, 400000)}
CONTRACT = ["account", "contract_id", "start", "end_date", "renewal_date", "term_months", "auto_renew", "notice_days", "notice_basis", "annual_value",
            "commitment", "pricing_model", "currency", "owner", "status"]
PRICED = {"seat": "per seat", "usage": "usage commitment", "hybrid": "hybrid", "services-heavy": "services retainer", "marketplace": "marketplace commission",
          "": "yearly agreement"}
WIDE = {"usage": ("logins_30d", "logins_prev_30d"), "seat_utilisation": ("seats_used", "seats_purchased"), "support": ("open_tickets",), "nps": ("nps",),
        "late_payment": ("days_late",)}


def ptr(p, **kw):
    return {"kind": "json_value", "pointer": p, **kw}


def find(p, match, field=None, **kw):
    return {"kind": "json_find", "pointer": p, "match": match, **({"field": "/" + field} if field else {}), **kw}


def row(match, **kw):
    return {"kind": "csv_row", "match": match, **kw}


class Lane:
    """One company: its people and names, files written under <skill>/x-ho/, jobs and checks."""

    def __init__(self, world, data_dir):
        self.w, self.c = world, world["company"]
        self.slug, self.dir = self.c["slug"], Path(data_dir)
        self.cur, self.asof = self.c["home_currency"], cm.day(self.c["as_of"])
        self.jobs, self.checks = [], []
        self.n = int(cm.sha(self.slug + "/health")[:8], 16)  # which story this company tells
        won = sorted(o["amount"] for o in world["opportunities"] if o["status"] == "won" and o["currency"] == self.cur and o["amount"])
        self.unit = max(1000.0, float(round(won[len(won) // 2] if won else 10000.0, -2)))
        r = self.rng("names")
        self.names = list(dict.fromkeys(a["name"] for a in world["accounts"] if not a.get("duplicate_of")))
        r.shuffle(self.names)
        while len(self.names) < 90:
            name = cm.company_name(r)
            if name not in self.names:
                self.names.append(name)
        self.people = list(dict.fromkeys(e["name"] for e in world["employees"])) + ["Wrenna Ostqual", "Tavi Brelloux"]

    def rng(self, what):
        return cm.stream(self.c["seed"], f"{self.slug}/health_options/{what}")

    def write(self, skill, name, rows, cols=None):
        path = self.dir / skill / SUB / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            if isinstance(rows, str):
                fh.write(rows)
            elif name.endswith(".json"):
                fh.write(json.dumps(rows, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
            else:
                out = csv.DictWriter(fh, cols or list(rows[0]), lineterminator="\n", extrasaction="raise")
                out.writeheader()
                out.writerows(rows)
        return f"{{data}}/{skill}/{SUB}/{name}"

    def job(self, skill, run, steps, phase=4):
        self.jobs.append({"skill": skill, "run": f"x-ho-{run}", "phase": phase, "steps": steps})

    def add(self, cls, kind, tag, run, file, loc, expect, note, wiki, skill=SKILL, requires=None, hard=False):
        c = {"id": f"{skill}-{run}-{tag}-{kind.split('_', 1)[1]}".replace(" ", "-").replace("_", "-"), "skill": skill, "run": f"x-ho-{run}", "class": cls, "finding_type": kind, "output_file": file,
             "locate": loc, "expect": expect, "note": f"{note}; wiki={wiki}"}
        self.checks.append({**c, **({"requires": requires} if requires else {}), **({"hard": True} if hard else {})})

    def yes(self, kind, tag, run, file, loc, note, wiki=SPEC, cls="recall", **kw):
        self.add(cls, kind, tag, run, file, loc, {"hit": True}, note, wiki, **kw)

    def no(self, kind, tag, run, file, loc, requires, note, wiki=SPEC, **kw):
        self.add("decoy", kind, tag, run, file, loc, {"hit": False}, note, wiki, requires=requires, **kw)

    def num(self, kind, tag, run, file, loc, value, note, wiki=SPEC, **kw):
        self.add("numeric", kind, tag, run, file, loc, {"value": round(float(value), 6), "rel_tol": TOL}, note, wiki, **kw)


# ------------------------------------------------------------------ the company's profile and the part each signal plays

def plan(o):
    """-> (profile, {signal: part}, facts). Parts: predicts, nothing, wrong, few (too few readings), flat, opinion."""
    f = P.FITS.get(o.slug, P.OTHER)
    motion, segment = P.MOTION.get(o.c["motion"], ""), P.SEGMENT.get(o.c.get("customer_base"), "")
    prof = {k: v for k, v in (("pricing", f.pricing), ("motion", motion), ("segment", segment), ("product", f.product)) if v}
    if f.links:
        prof["key_integrations"] = f.links
    if f.steps:
        prof["success_milestones"] = f.steps
    calls = [s for s in ("commitment_burn", "milestone_progress", "transaction_volume", "api_keys_active", "products_used", "active_users_trend", "plan_limit_used",
                         "integrations_live") if O.fits(prof, s)]
    spare = [s for s in calls if s not in O.LISTS or not prof.get(O.LISTS[s])]
    missing = spare[o.n % len(spare)] if len(spare) > 1 else None  # one input the business calls for and nobody tracks yet
    misfit = f.pricing in ("usage", "services-heavy", "marketplace")  # admin seats are counted, and say nothing about how it charges
    first, second, third = f.own
    few = [first, second][o.n // 3 % 2][0]
    kept = ([first, second][1 - o.n // 3 % 2])
    prof["signals"] = {kept[0]: {"weight": 10 + 5 * (o.n % 4), "direction": kept[1], "scale": kept[2]},
                       few: {"weight": 8, "direction": dict((x[0], x[1]) for x in f.own)[few], "scale": dict((x[0], x[2]) for x in f.own)[few]}}
    if misfit and o.n % 5 == 0:  # the company insists on it: the profile's own weight stands
        prof["signals"]["seat_utilisation"] = {"weight": 12}
    share = 0.3 if o.n % 4 == 1 else 0.2
    if share != 0.2:
        prof["contraction_share"] = share
    have = (["usage"] if "l" in f.columns else []) + (["seat_utilisation"] if "s" in f.columns or misfit else []) + ["support", "nps", "late_payment"]
    have += [s for s in calls if s != missing]
    opinion = o.n % 2 == 0
    part = {}
    wrong = third[0] if o.n // 2 % 2 else "nps"
    deck = ["predicts", "nothing", "predicts", "nothing", "nothing"]
    order = [s for s in have if s not in ("support", "nps", "late_payment", "seat_utilisation")] + [kept[0], third[0]]
    k = o.n // 7 % len(order)
    for i, s in enumerate(order[k:] + order[:k]):
        part[s] = deck[i % len(deck)]
    part.update({"nps": "nothing", "late_payment": "flat" if o.n % 3 == 0 else "predicts" if o.n % 3 == 1 else "nothing", few: "few", "support": "tickets"})
    if "seat_utilisation" in have:
        part["seat_utilisation"] = "predicts" if misfit else ["nothing", "predicts"][o.n // 5 % 2]
    part[wrong] = "wrong"
    if opinion:
        part["csm_sentiment"] = "opinion"
    return prof, part, {"fit": f, "missing": missing, "misfit": misfit, "few": few, "third": third, "metered": f.pricing in ("usage", "hybrid") and missing != "commitment_burn", "share": share, "colours": opinion and o.n // 2 % 2 == 0}


# ------------------------------------------------------------------ the customers and what became of them

def month_ends(o, back):
    first = cm.month_start(o.asof)
    return [cm.add_months(first, -i + 1) - 1 for i in range(back, -1, -1)]


def customers(o, prof, facts):
    """45 customers with history (a third leave or shrink), some set aside, and the book's contracts and movements."""
    r, b = o.rng("book"), O.Book(o.asof, prof)
    share, first = facts["share"], cm.month_start(o.asof)
    n_churn, n_shrink = r.randint(10, 11), r.randint(3, 4)
    n_stay = 45 - n_churn - n_shrink
    metered = facts["metered"]
    fates = [("churn", "")] * n_churn + [("shrink", "")] * n_shrink + [("stay", "dip")] * 2 + [("stay", "")] * (n_stay - 2)
    fates += [("churn", "acquired")] * 2 + [("churn", "young")] * 2 + [("stay", "")] * 0
    r.shuffle(fates)
    for i, (fate, why) in enumerate(fates):
        a, start = o.names[i], cm.add_months(first, -18 + r.randint(0, 2))
        joined, events = cm.add_months(first, -22), []
        if why == "young":
            joined = cm.add_months(first, -9 + r.randint(0, 2))
            start = joined
            events = [(cm.add_months(joined, 6), "churn", 1.0, False)]
        elif fate == "churn":
            events = [(cm.add_months(first, -r.randint(1, 7)), "churn", 1.0, why == "acquired")]
        elif fate == "shrink":
            events = [(cm.add_months(first, -r.randint(1, 7)), "contraction", round(share + r.uniform(0.06, 0.2), 2), False)]
        elif why == "dip":
            events = [(cm.add_months(first, -r.randint(1, 7)), "contraction", round(share - r.uniform(0.05, 0.1), 2), False)]
        b.moves[a] = {"joined": joined, "events": events}
        b.accounts[a] = {"start": start, "months": 24, "fate": fate, "why": why, "rate": 1.0, "status": "Churned" if fate == "churn" else "Active",
                         "champion": "here", "metered": metered}
    return b


def sized(o, b, names):
    """Small, middling and large customers in equal number, so that a third is a third however it is cut."""
    r = o.rng("sizes")
    for i, a in enumerate(names):
        lo, hi = ((0.12, 0.3), (0.9, 1.8), (5.0, 12.0))[i % 3]
        c = b.accounts[a]
        c["value"] = round(o.unit * r.uniform(lo, hi) + i, 2)
        c["tier"] = i % 3
        if c["metered"]:
            c["commitment"] = round(c["value"] * c["months"] / 12)


GOOD, BAD = (0.75, 0.15), (0.39, 0.15)


def draw(r, part, gone):
    """How well the customer looks on this signal, 0 to 1, given its part and the customer's fate."""
    mu, sd = {"predicts": BAD if gone else GOOD, "wrong": GOOD if gone else BAD, "opinion": (0.24, 0.13) if gone else (0.82, 0.12)}.get(part, (0.58, 0.2))
    return min(0.97, max(0.05, r.gauss(mu, sd)))


def tickets(r, part, tier, gone):
    """Small customers file most tickets. Within a size, the ones about to leave file more ("tier") or fewer ("quiet")."""
    if part == "quiet":
        return r.randint(0, 1) if gone else (r.randint(5, 14), r.randint(3, 6), r.randint(2, 4))[tier]
    low, high = ((4, 9), (0, 1), (0, 1))[tier], ((9, 16), (1, 2), (1, 2))[tier]
    return r.randint(*(high if gone else low))


def raw_of(r, signal, g, b, facts):
    """One steady reading that scales to about 100 x g. Trends are handled in series()."""
    direction, scale = b.scales.get(signal, ("higher", None))
    good = g if direction == "higher" else 1 - g
    if signal == "usage":
        base = r.randint(180, 900)
        return (round(base * g * 1.12), base)
    if signal == "seat_utilisation":
        seats = r.randint(90, 600)
        return (min(seats, round(seats * g * 1.05)), seats)
    if signal == "nps":
        return r.randint(0, 6) if g < 0.42 else r.randint(7, 8) if g < 0.68 else r.randint(9, 10)
    if signal == "late_payment":
        return 0 if g > 0.55 else r.randint(2, 30) if g > 0.34 else r.randint(33, 75)
    if signal in O.LISTS:
        n = len(b.profile.get(O.LISTS[signal], [])) or 4
        live = min(n, int(g * (n + 1)))
        return tuple([1] * live + [0] * (n - live)) if b.profile.get(O.LISTS[signal]) else round(1 + 11 * g) if signal == "integrations_live" else round(0.05 + 0.9 * g, 3)
    if signal == "plan_limit_used":
        return round(0.04 + 0.92 * g, 3)
    if signal == "csm_sentiment":
        return ("red" if g < 0.35 else "yellow" if g < 0.7 else "green") if facts["colours"] else round(100 * g)
    if scale == "share":
        return round(0.02 + 0.96 * good, 3) if len(signal) % 2 else round(5 + 90 * good, 1)
    if scale == "score":
        return round(4 + 92 * good, 1)
    return round(3 + 60 * good, 1) if signal not in ("products_used",) else round(1 + 11 * good)


def series(r, signal, g, b, facts, days, outcome):
    """The signal on each month end: steady around the reading date, then turned over in the last weeks, so a late look would lie."""
    trending = signal in TRENDS or b.scales.get(signal, ("", ""))[1] == "trend"
    lead = outcome - O.LEAD
    if not trending:
        steady, late = raw_of(r, signal, g, b, facts), raw_of(r, signal, 1 - g, b, facts)
        return {d: late if outcome - 62 < d else steady for d in days}
    lo, hi = TRENDS.get(signal, (800, 9000))
    v, out, pace = r.randint(lo * 2, hi * 2), {}, min(1.04, 0.35 + 0.8 * g)
    for d in days:
        if lead - 75 < d < lead + 45:
            v = max(1, round(v * pace))
        out[d] = v
    return out


def with_history(o, b, part, facts):
    """Draw each signal for every customer until it plays its part under every reading of the method."""
    gone = {a: bool(kind) for a, _, kind, left in b.outcomes(facts["share"]) if not left}
    first, days, made = cm.month_start(o.asof), month_ends(o, 13), {}
    counted = [a for a, c in b.accounts.items() if c["why"] not in ("acquired", "young") and a in b.moves]
    few = o.rng("few").sample([a for a in counted if gone[a]], 4) + o.rng("few2").sample([a for a in counted if not gone[a]], 15)
    wants = {"predicts": "predicts", "opinion": "predicts", "nothing": "predicts nothing", "flat": "predicts nothing", "wrong": "points the wrong way", "few": "small sample"}

    def dates(a):
        ev = [e for e in b.moves[a]["events"] if e[1] == "churn"]
        return [d for d in days if d >= b.accounts[a]["start"] and (not ev or d < ev[0][0])]

    def outcome(a):
        ev = [e for e in b.moves[a]["events"] if e[1] == "churn" or e[2] >= facts["share"]]
        return ev[0][0] + 15 if ev else first + 45  # mid-month: both ends of the month stay inside the steady stretch

    def fill(signal, p, r):
        if signal == "commitment_burn":
            for a in b.accounts:
                g = draw(r, p, gone.get(a, False))
                b.accounts[a]["rate"] = round(1.08 if g > 0.7 else 0.12 + 1.15 * g, 3)
            return
        b.raw[signal] = {}
        for a in b.accounts:
            if p == "few" and a not in few:
                continue
            g = draw(r, p, gone.get(a, False))
            if signal == "support":
                n = tickets(r, p, b.accounts[a]["tier"], gone.get(a, False))
                b.raw[signal][a] = {d: 0 if d > outcome(a) - 62 and gone.get(a) else n for d in dates(a)}
            elif p == "flat":
                b.raw[signal][a] = {d: 0 for d in dates(a)}
            else:
                b.raw[signal][a] = series(r, signal, g, b, facts, dates(a), outcome(a))

    def verdicts(signal):
        out = []
        for rd in O.READINGS:
            h, _ = b.history([signal], rd, facts["share"])
            out.append(O.verdict(O.pairs(h, signal), 0.02))
        return out

    part["support"] = "quiet" if o.n % 3 == 2 else "tier"
    for signal, p in part.items():
        b.raw.setdefault(signal, {})
    for signal, p in sorted(part.items()):
        for attempt in range(60):
            b.forget()
            fill(signal, p, o.rng(f"{signal}/{attempt}"))
            got = set(verdicts(signal))
            if signal == "support":
                tier = set(verdicts("support_by_tier"))
                if (got, tier) in (({"predicts nothing"}, {"predicts"}), ({"points the wrong way"}, {"points the wrong way"})):
                    break
            elif got == {wants[p]}:
                break
        made[signal] = attempt
    b.raw.pop("commitment_burn", None)
    b.forget()
    return made


# ------------------------------------------------------------------ probes: accounts whose present is known exactly

LOOKS = {"well": 1.0, "ill": 0.0, "middling": 0.7}


def probes(o, b, part, facts, start):
    """name -> story. Their signals are read twice (the last two month ends), so trends exist and nothing is in doubt."""
    r, names, out = o.rng("probes"), iter(o.names[len(b.accounts):]), {}
    now, before, first = o.asof, cm.month_start(o.asof) - 1, cm.month_start(o.asof)
    stories = [("well", "well", {}), ("ill", "ill", {}), ("middling", "middling", {}), ("champion-left", "well", {"champion": "left"}),
               ("champion-quiet", "well", {"champion": "quiet"}), ("champion-60", "well", {"champion": "60"}), ("thin", "ill", {"only": ("nps", "late_payment"), "champion": None}),
               ("gone", "ill", {"status": "Cancelled"}), ("seats-empty", "well", {"seats": "ill"}), ("new", "ill", {"new": True}), ("user-left", "well", {"user_left": True})]
    for i, (story, look, kw) in enumerate(stories):
        a = next(names)
        out[story] = a
        begun = cm.add_months(first, -1) if kw.get("new") else cm.add_months(first, -8 - (story in ("middling", "seats-empty")))
        b.accounts[a] = {"start": begun, "months": 12, "why": story, "fate": "probe", "rate": {"well": 1.1, "ill": 0.0, "middling": 0.7}[look],
                         "status": kw.get("status", "Active"), "champion": kw.get("champion", "here"), "user_left": kw.get("user_left"),
                         "metered": facts["metered"] and not kw.get("only"), "value": 0.0}
        if kw.get("new"):
            b.moves[a] = {"joined": begun, "events": []}
        for s in part:
            if s in ("commitment_burn", "products_used", facts["third"][0]) or kw.get("only") and s not in kw["only"]:
                continue
            if s == "csm_sentiment" and facts["colours"]:
                continue
            g = LOOKS[kw["seats"] if s == "seat_utilisation" and kw.get("seats") else look]
            if s == "integrations_live" and not b.profile.get("key_integrations"):
                continue
            days = [d for d in (before, now) if d >= begun]
            if part[s] == "flat":
                vals = {d: 0 for d in days}
            elif s == "support":
                n = {1.0: 0, 0.0: 7, 0.7: 2}[g]
                vals = {d: n for d in days}
            elif s in TRENDS or b.scales.get(s, ("", ""))[1] == "trend":
                vals = dict(zip((before, now), (2000, round(2000 * (1.05 if g == 1 else 0.7 if g else 0.1)))))
                vals = {d: v for d, v in vals.items() if d in days}
            else:
                v = exact(s, g, b)
                vals = {d: v for d in days}
            b.raw[s][a] = vals
    r.shuffle(stories)
    return out


def exact(s, g, b):
    if s == "usage":
        return (round(300 * (1.05 if g == 1 else 0.7 if g else 0.1)), 300)
    if s == "seat_utilisation":
        return (round(200 * (0.95 if g == 1 else 0.7 if g else 0.08)), 200)
    if s == "nps":
        return 10 if g == 1 else 8 if g else 2
    if s == "late_payment":
        return 0 if g == 1 else 12 if g else 48
    if s in O.LISTS and b.profile.get(O.LISTS[s]):
        n = len(b.profile[O.LISTS[s]])
        live = n if g == 1 else max(1, n - 1) if g else 0
        return tuple([1] * live + [0] * (n - live))
    direction, scale = b.scales.get(s, ("higher", None))
    v = {1.0: 0.95, 0.7: 0.72, 0.0: 0.08}[g]
    if direction == "lower":
        v = round(1 - v, 2)
    if s in ("milestone_progress", "plan_limit_used") or scale == "share" and len(s) % 2:
        return v
    return round(100 * v, 1)


# ------------------------------------------------------------------ files

def files(o, b, part, facts, profile, stories):
    """The inputs as a customer success team would hold them: a wide monthly export, long signals, contacts, contracts, ARR, usage."""
    wide_cols = [s for s in WIDE if s in part]
    wide, long = [], []
    stamps = sorted({(a, d) for s in b.raw for a, days in b.raw[s].items() for d in days})
    for a, d in stamps:
        line = {"account": a, "date": cm.iso(d)}
        for s in wide_cols:
            v = b.raw[s].get(a, {}).get(d)
            for col, x in zip(WIDE[s], v if isinstance(v, tuple) else (v,) * len(WIDE[s])):
                line[col] = "" if x is None else x
        wide.append(line)
        for s in sorted(b.raw):
            if s in WIDE or d not in b.raw[s].get(a, {}):
                continue
            v = b.raw[s][a][d]
            names = b.profile.get(O.LISTS.get(s), []) if isinstance(v, tuple) else [s]
            long += [{"account": a, "date": cm.iso(d), "signal": n, "value": x} for n, x in zip(names, v if isinstance(v, tuple) else (v,))]
    contacts = []
    for i, (a, c) in enumerate(b.accounts.items()):
        if c["fate"] == "churn" or c["champion"] is None:
            continue
        ago = {"here": 9, "left": 40, "quiet": 95, "60": 60}[c["champion"]]
        contacts.append({"account": a, "contact": f"{cm.FIRST[i % len(cm.FIRST)]} {cm.FIRST[(i * 7 + 3) % len(cm.FIRST)]}son", "role": "Champion",
                         "last_activity": cm.iso(o.asof - ago), "left": "yes" if c["champion"] == "left" else "no"})
        b.champion[a] = {"here": 100.0, "left": 0.0, "quiet": 40.0, "60": 100.0}[c["champion"]]
        if c.get("user_left"):
            contacts.append({"account": a, "contact": "Corin Ashwell", "role": "End user", "last_activity": cm.iso(o.asof - 200), "left": "yes"})
    contracts, usage = [], []
    for i, (a, c) in enumerate(b.accounts.items()):
        end = cm.add_months(c["start"], c["months"])
        c["renewal"] = end
        contracts.append({"account": a, "contract_id": f"HO{i + 1:03d}", "start": cm.iso(c["start"]), "end_date": cm.iso(end - 1), "renewal_date": cm.iso(end),
                          "term_months": c["months"], "auto_renew": "no", "notice_days": 30, "notice_basis": "calendar", "annual_value": f"{c['value']:.2f}",
                          "commitment": c.get("commitment", ""), "pricing_model": PRICED[profile.get("pricing", "")], "currency": o.cur,
                          "owner": o.people[i % len(o.people)], "status": c["status"]})
        if c.get("commitment"):
            stop = next((e[0] for e in b.moves.get(a, {}).get("events", []) if e[1] == "churn"), o.asof + 1)
            for k in range(c["months"]):
                m = cm.add_months(c["start"], k)
                if m < stop and m <= o.asof:
                    usage.append({"account": a, "contract_id": f"HO{i + 1:03d}", "month": cm.month_key(m), "consumed": b.used(a, k)})
    moves = movements(o, b)
    few = fewer(b, facts)
    W = lambda name, rows, cols=None: o.write(SKILL, name, rows, cols)  # noqa: E731
    out = {"contracts": W("contracts.csv", contracts, CONTRACT), "arr-movements": W("arr_movements.csv", moves), "signals": W("health_signals.csv", wide),
           "signals-long": W("signals_long.csv", long), "contacts": W("contacts.csv", contacts)}
    if usage:
        out["usage"] = W("usage.csv", usage)
    return out, W("arr_movements_first_year.csv", [m for m in moves if m["account"] in few]), few


def movements(o, b):
    first, rows = cm.month_start(o.asof), []
    for a, m in b.moves.items():
        bal, events = b.accounts[a]["value"], {e[0]: e for e in m["events"]}
        started = m["joined"] > cm.add_months(first, -22)
        for k in range(23):
            day = cm.add_months(first, k - 22)
            if day < m["joined"]:
                continue
            x = {"account": a, "month": cm.month_key(day), "starting": 0.0 if started and day == m["joined"] else bal, "new": bal if started and day == m["joined"] else 0.0,
                 "expansion": 0.0, "contraction": 0.0, "churn": 0.0, "currency": o.cur, "churn_reason": ""}
            e = events.get(day)
            if e and e[1] == "churn":
                x.update(churn=bal, churn_reason="U2 acquired by a larger group" if e[3] else "A1 chose a competitor")
            elif e:
                x["contraction"] = round(bal * e[2], 2)
                bal = round(bal - x["contraction"], 2)
            rows.append({k2: f"{v:.2f}" if isinstance(v, float) else v for k2, v in x.items()})
            if e and e[1] == "churn":
                break
    return rows


def fewer(b, facts):
    """Six that left or shrank and eighteen that stayed: a year of history too short to fit anything."""
    gone = {a for a, _, kind, left in b.outcomes(facts["share"]) if kind and not left and b.accounts[a]["why"] != "young"}
    stay = [a for a in b.moves if b.accounts[a]["fate"] == "stay"]
    return sorted(gone)[:6] + sorted(stay)[:18]


# ------------------------------------------------------------------ expected values and checks

def calibrated(b, signals, weights, share, only=None):
    """Per reading: (history, counts, {signal: pairs}, whole-score pairs)."""
    out = []
    for rd in O.READINGS:
        h, counts = b.history(signals, rd, share, only)
        out.append((h, counts, {s: O.pairs(h, s) for s in signals if s != "champion"}, O.score_pairs(h, weights)))
    return out


def digits(x):
    """The places a band edge may be printed with."""
    return "^(" + "|".join(sorted({f"{x:.{p}f}".rstrip("0").replace(".", r"\.") for p in (2, 3, 4)})) + ")0*$"


def per_signal(o, run, b, present, cal, part, prof, facts, rows=True):
    """Calibration rows and the flags they lead to. -> {signal: (auc, verdict)} where both are beyond doubt."""
    known = {}
    kind = {"predicts": "hm_signal_predicts", "predicts nothing": "hm_signal_predicts_nothing", "points the wrong way": "hm_signal_wrong_way", "small sample": "hm_signal_small_sample"}
    for s in [x for x in present if x != "champion"]:
        v = O.agreed(O.verdict(c[2][s], 0.015) for c in cal)
        a = O.agreed((O.auc(c[2][s]) for c in cal), 2)
        raw = [O.auc(c[2][s]) for c in cal]
        known[s] = (raw[0] if len({round(x, 6) for x in raw if x is not None}) == 1 else None, v)
        if not v or not rows:
            continue
        at = {"signal": s}
        n, ev = len(cal[0][2][s]), sum(e for _, e in cal[0][2][s])
        why = f"{s} read {O.LEAD} days before each outcome: {ev} of {n} left or shrank" + (f", AUC {a:.2f}" if a is not None else "")
        o.yes(kind[v], f"verdict-{s}", run, MATRIX, find("/calibration/rows", {**at, "verdict": v}), why, LIFT,
              hard=part.get(s) in ("opinion", "few", "tickets") or s in ("support_by_tier", "seat_utilisation"))
        if a is not None and v != "small sample":
            o.num("hm_signal_auc", f"auc-{s}", run, MATRIX, find("/calibration/rows", at, "auc"), a, why + "; ties count half", LIFT)
        lift = O.agreed((O.third_lift(c[2][s]) for c in cal), 2)
        if lift:
            o.num("hm_signal_lift", f"lift-{s}", run, MATRIX, find("/calibration/rows", at, "lift_lowest_third"), lift, "event rate of the lowest-scoring third over the rate of all", LIFT)
        if part.get(s) == "flat":
            same = find("/calibration/rows", at)
            o.yes("hm_constant_signal_no_lift", f"flat-{s}", run, MATRIX,
                  {"kind": "any_of", "of": [find("/calibration/rows", {**at, "lift_lowest_third": x}) for x in (None, 1.0)]},
                  f"{s} is the same for every account, so no third scores lowest: a lift other than 1 would claim it finds leavers", LIFT, cls="robust", requires=same, hard=True)
        flag = {"predicts nothing": "predicts nothing", "points the wrong way": "wrong direction"}.get(v)
        if flag:
            o.yes(kind[v], f"flag-{s}", run, MATRIX, find("/flags", {"kind": flag, **at}), why, LIFT)
        else:
            o.no(kind[v] + "_not_flagged", f"noflag-{s}", run, MATRIX, find("/flags", at, regex={"kind": "nothing|wrong"}), ptr("/flags"), why, LIFT)
    return known


def scores(o, run, b, weights, stories, why, only=None):
    """Score, band and coverage of the probes, wherever every reading agrees."""
    for story, a in stories.items():
        if only and story not in only or story == "new":
            continue
        got = [O.weighted(b.now(a, weights, rd), weights) for rd in O.READINGS]
        cov = O.agreed((c for _, c in got), 2)
        vals = [s for s, _ in got]
        if cov is None or (None in vals and set(vals) != {None}):
            continue
        at, bands = {"account": a}, {O.band(s, c) for s, c in got}
        if len(bands) > 1 or abs(cov - O.MIN_COVERAGE) < 0.02:
            continue
        colour = bands.pop()
        if colour is None:
            o.no("hm_thin_coverage_no_band", f"band-{story}", run, MATRIX, find("/accounts", at, regex={"band": "Green|Yellow|Red"}), find("/accounts", at),
                 f"its signals carry {cov:.0%} of the weight, under half: not assessed ({why})", hard=True)
            continue
        lo, hi = min(vals), max(vals)
        if min(abs(lo - O.RED), abs(hi - O.RED), abs(lo - O.GREEN), abs(hi - O.GREEN)) > 0.6:
            o.yes("hm_account_band", f"band-{story}", run, MATRIX, find("/accounts", {**at, "band": colour}), f"{story}: weighted score {lo:.1f} ({why})")
        if hi - lo <= 0.002 * hi and lo >= 1:
            o.num("hm_account_score", f"score-{story}", run, MATRIX, find("/accounts", at, "score"), round((lo + hi) / 2, 1), f"{story}: the mean over its signals by weight ({why})")


def at_risk(o, run, b, weights, stories):
    """Who is on the list, in which tier, read off the bands under these weights."""
    any_row = {"kind": "text", "regex": "^account,"}
    for story, a in stories.items():
        got = {O.band(*O.weighted(b.now(a, weights, rd), weights)) for rd in O.READINGS}
        if len(got) > 1 or story == "new":
            continue
        colour, champion = got.pop(), b.accounts[a]["champion"]
        open_now = b.accounts[a]["status"] == "Active"
        tier = None if not open_now else "action" if colour == "Red" or champion == "left" else \
            "watch" if champion == "quiet" and colour in ("Green", None) else "action" if champion == "quiet" else None
        note = f"{story}: band {colour or 'not assessed'}, champion {champion or 'not known'}, contract {b.accounts[a]['status'].lower()}"
        if tier:
            o.yes("hm_at_risk_listed", f"risk-{story}", run, AT_RISK, row({"account": a, "tier": tier}), note, AREA, hard=story == "champion-left")
        else:
            o.no("hm_at_risk_quiet", f"risk-{story}", run, AT_RISK, row({"account": a}), any_row, note, AREA, hard=story in ("champion-60", "seats-empty", "thin"))


ROWS = {  # action rows the wiki's spec and segment pages ask for: what must show, and for whom
    "segment-smb": ("segment", "smb", r"(?i)pooled|automat"), "segment-enterprise": ("segment", "enterprise", r"(?i)relationship"),
    "usage": ("pricing", ("usage", "hybrid"), r"(?i)early.renewal"), "plg": ("motion", ("plg", "hybrid"), r"(?i)\b(?:rout|hand|pass|assign|bring)\w*\b.*\b(?:person|human)\b")}


def matrix_checks(o, run, b, prof, part, facts, present, weights):
    """The page itself: profile, what is in the score and at what weight, what doesn't fit, what is missing, what to do."""
    for dim in ("pricing", "motion", "segment", "product"):
        if prof.get(dim):
            o.yes("hm_profile_used", f"profile-{dim}", run, MATRIX, ptr(f"/profile/{dim}/value", equals=prof[dim]), "the company's stated profile")
        elif dim != "pricing":
            o.no("hm_profile_not_guessed", f"unstated-{dim}", run, MATRIX, ptr(f"/profile/{dim}/value", regex_value="smb|mid-market|enterprise|plg|sales|application|data|infrastructure"),
                 ptr(f"/profile/{dim}"), f"{dim} is not stated and nothing in the files settles it")
    o.yes("hm_mode", "mode-fitted", run, MATRIX, ptr("/mode", regex_value="(?i)fitted"), "a profile and long signals were given")
    o.yes("hm_mode", "report-section", run, "report.md", {"kind": "text", "regex": "^## Health matrix"}, "fitted: the report has the section")
    for s in present:
        at, w = {"signal": s}, weights[s]
        if w:
            o.num("hm_start_weight", f"weight-{s}", run, MATRIX, find("/inputs", at, "weight"), w, "start weight: the profile's own, else the catalogue's, else 10 for a signal of the company's own")
        elif O.fits(prof, s) is False:
            o.yes("hm_misfit_left_out", f"misfit-{s}", run, MATRIX, find("/inputs", {**at, "in_score": False, "fits_profile": False}),
                  f"{prof['pricing']} pricing: {s} doesn't measure what customers pay for, however well it lines up with churn", AREA, hard=True)
            o.yes("hm_misfit_left_out", f"misfit-flag-{s}", run, MATRIX, find("/flags", {"kind": "mismatch", **at}), "and the report says so", AREA)
    if "seat_utilisation" in present and O.fits(prof, "seat_utilisation") is not False:
        o.no("hm_fit_not_flagged", "fit-seats", run, MATRIX, find("/flags", {"kind": "mismatch", "signal": "seat_utilisation"}), ptr("/flags"), "seats are what this company sells, or pricing is not stated", AREA)
    if facts["missing"]:
        o.yes("hm_missing_named", "missing", run, MATRIX, find("/flags", {"kind": "missing", "signal": facts["missing"]}),
              f"the profile calls for {facts['missing']} and no file has it", AREA)
    ruled = next((s for s in ("active_users_trend", "transaction_volume", "commitment_burn", "api_keys_active") if O.fits(prof, s) is False and s not in present), None)
    if ruled:
        o.no("hm_missing_not_invented", "not-missing", run, MATRIX, find("/flags", {"kind": "missing", "signal": ruled}), ptr("/flags"), f"{ruled} doesn't fit this profile, so its absence is no gap", AREA)
    circular = find("/flags", {"signal": "csm_sentiment"}, regex={"text": "(?i)circular|already knew"})
    if "csm_sentiment" in part:
        o.yes("hm_sentiment_circular", "circular", run, MATRIX, circular, "the CSM's own view lines up with churn because the CSM already knew: test with and without it", LIFT, hard=True)
    else:
        o.no("hm_sentiment_circular", "no-circular", run, MATRIX, circular, ptr("/flags"), "no CSM opinion in this company's inputs", LIFT)
    if prof.get("segment") == "enterprise":
        o.yes("hm_few_renewals_note", "few-renewals", run, MATRIX, find("/flags", {"kind": "note"}, regex={"text": "(?i)few renewals"}), "enterprise: few renewals a year, so review each churn")
    for tag, (dim, want, regex) in ROWS.items():
        mine = prof.get(dim)
        loc = find("/bands", {}, regex={"action": regex})
        if mine and mine in (want if isinstance(want, tuple) else (want,)):
            o.yes("hm_action_row", f"row-{tag}", run, MATRIX, loc, f"{dim} {mine}: its own line of action", AREA)
        elif mine:
            o.no("hm_action_row", f"row-{tag}", run, MATRIX, loc, ptr("/bands"), f"{dim} {mine}: that line is for others", AREA)


def fitted(o, b, prof, part, facts, stories, data):
    """Start weights, then the recommended ones, then the same with too little history."""
    present = [s for s in part] + ["support_by_tier", "champion"]
    start, share = O.start_weights(prof, present), facts["share"]
    cal = calibrated(b, present, start, share)
    o.run(o, "fitted", data, {**prof, "weights": "start"})
    matrix_checks(o, "fitted", b, prof, part, facts, present, start)
    known = per_signal(o, "fitted", b, present, cal, part, prof, facts)
    J, left = MATRIX, cal[0][1]
    for k in ("churn", "contraction"):
        n = O.agreed(c[1][k] for c in cal)
        if n is not None:
            o.num("hm_outcomes_by_kind", f"events-{k}", "fitted", J, ptr(f"/calibration/events/{k}"), n, f"one outcome per account; a fall counts from {share:.0%} of ARR", LIFT)
    o.num("hm_outcomes_left_out", "unavoidable", "fitted", J, ptr("/calibration/excluded_unavoidable"), left["unavoidable"], "bought by a larger group: no score could have seen it", LIFT)
    o.add("recall", "hm_outcomes_left_out", "too-new", "fitted", J, ptr("/calibration/excluded_new"), {"at_least": min(c[1]["new"] for c in cal)},
          "left within six months of joining: under four months' tenure when the score would have been read", LIFT)
    n, ev = len(cal[0][0]), sum(e for e, _ in cal[0][0].values())
    if O.agreed(len(c[0]) for c in cal) and O.agreed(sum(e for e, _ in c[0].values()) for c in cal):
        o.num("hm_outcomes_counted", "accounts", "fitted", J, ptr("/calibration/score/accounts"), n, "accounts with a score at the fixed lead", LIFT)
        o.num("hm_outcomes_counted", "events", "fitted", J, ptr("/calibration/score/events"), ev, "of them left or shrank; those set aside are not among them", LIFT)
        lo, hi = O.coin_toss(ev, n - ev)
        for i, x in enumerate((lo, hi)):
            o.yes("hm_coin_toss_band", f"band-{i}", "fitted", J, find("/calibration/rows", {"signal": "nps"}, regex={f"/coin_toss_band/{i}": digits(x)}),
                  f"0.5 +/- 1.96 x sqrt((n+1) / (12 x {ev} x {n - ev})) = {lo:.3f} to {hi:.3f}", LIFT)
    v = O.agreed(O.verdict(c[3], 0.04) for c in cal)
    # The whole score's own AUC is not keyed: "percentile among accounts on the same date" can be counted more than one way, and
    # that moves it by up to 0.03. Its verdict is, and the simpler rule where one signal is clearly better or worse.
    aucs = [O.auc(c[3]) for c in cal]
    a = sum(aucs) / len(aucs) if max(aucs) - min(aucs) <= 0.015 else None
    if v:
        o.yes("hm_score_verdict", "score-verdict", "fitted", J, ptr("/calibration/score/verdict", equals=v), f"the start-weight score on {n} accounts, champion left out", LIFT)
    singles = [x for s, (x, y) in known.items() if x is not None and y == "predicts" and s in start and O.fits(prof, s) is not False]
    every = len(singles) == sum(y == "predicts" for s, (x, y) in known.items() if O.fits(prof, s) is not False)
    if a is not None and singles:
        loc = ptr("/calibration/recommendation_note", regex_value="(?i)simpler rule")
        if max(singles) >= a + 0.04:
            o.yes("hm_simpler_rule", "simpler", "fitted", J, loc, f"one signal alone ranks leavers better ({max(singles):.2f} against {a:.2f})", LIFT)
        elif every and max(x for x, _ in known.values() if x is not None) <= a - 0.05:
            o.no("hm_simpler_rule", "no-simpler", "fitted", J, loc, ptr("/calibration/recommendation_note"), f"no signal alone does as well ({max(singles):.2f} against {a:.2f})", LIFT)
    scores(o, "fitted", b, start, stories, "start weights")
    at_risk(o, "fitted", b, start, stories)
    new = {"account": stories["new"]}
    o.no("hm_new_account_not_scored", "new", "fitted", J, find("/accounts", new, regex={"band": "Green|Yellow|Red"}), ptr("/definition/not_scored", regex_value="4 months"),
         "a customer six weeks in, still setting up: accounts paying for under four months are not scored", LIFT, hard=True)

    # recommended weights: known only when each AUC is the same under every reading
    sure = all(x is not None and y for x, y in known.values())
    ruled = [s for s in present if O.fits(prof, s) is False]
    kept = [s for s in ruled if start[s]]  # ruled out by pricing, yet weighted by the company: the text does not say which rule wins here
    rec = O.recommended(known, start, ruled_out=ruled) if sure and not kept else None
    for s, (x, y) in known.items():
        if s in kept:
            continue
        loc = ptr(f"/calibration/recommended_weights/{s}")
        if y == "predicts" and s not in ruled:
            o.yes("hm_recommended_weight", f"rec-{s}", "fitted", J, {**loc, "regex_value": r"^[1-9]"}, f"{s} predicts, so it earns a weight", LIFT)
        elif y in ("predicts nothing", "points the wrong way") or y == "predicts":
            o.yes("hm_recommended_zero", f"rec-{s}", "fitted", J, ptr(loc["pointer"], equals=0),
                  f"{s}: {'ruled out by the stated profile' if s in ruled else y}, so no weight", LIFT, hard=s in ruled)
    o.run(o, "recommended", data, {**prof, "weights": "recommended"})
    if rec:
        for s, w in rec.items():
            if known.get(s, (0, ""))[1] == "predicts" and s not in ruled:
                o.num("hm_recommended_weight", f"rec-value-{s}", "fitted", J, ptr(f"/calibration/recommended_weights/{s}"), w, "AUC above 0.5, as a share of 100", LIFT)
            if w:
                o.num("hm_weight_in_use", f"use-{s}", "recommended", J, find("/inputs", {"signal": s}, "weight"), w,
                      "the profile asks for the recommended weights; a current-only or small-sample signal keeps its start weight", LIFT)
        scores(o, "recommended", b, {s: w for s, w in rec.items() if w}, stories, "recommended weights")
        at_risk(o, "recommended", b, {s: w for s, w in rec.items() if w}, stories)
    o.yes("hm_mode", "weights-used", "recommended", J, ptr("/weights_used", equals="recommended"), "the profile says so")
    o.yes("hm_in_sample_said", "in-use-row", "recommended", J, ptr("/calibration/score_in_use/signal", regex_value="(?i)in-sample"), "fitted and tested on the same history: said, not hidden", LIFT)
    o.no("hm_in_sample_said", "no-in-use-row", "fitted", J, ptr("/calibration/score_in_use/auc"), ptr("/calibration/score"), "start weights are not fitted to anything", LIFT)
    return present, start


def early(o, b, prof, facts, stories, data, short, few, present, start):
    """The same company a year in: six leavers. Nothing may be fitted, even though the profile asks for it."""
    run, cal = "early", calibrated(b, present, start, facts["share"], set(few))
    o.run(o, run, {**data, "arr-movements": short}, {**prof, "weights": "recommended"})
    if {O.verdict(c[3]) for c in cal} != {"small sample"}:
        raise ValueError(f"{o.slug}: the short history is not short")
    o.yes("hm_small_history_withheld", "verdict", run, MATRIX, ptr("/calibration/score/verdict", equals="small sample"), f"{len(few)} accounts with history", LIFT)
    o.no("hm_small_history_withheld", "no-weights", run, MATRIX, ptr("/calibration/recommended_weights", regex_value="[1-9]"), ptr("/calibration/score"), "too little history to recommend any weight", LIFT, hard=True)
    s = next(x for x in ("usage", "support") if x in start)
    o.num("hm_small_history_withheld", "start-weight-kept", run, MATRIX, find("/inputs", {"signal": s}, "weight"), start[s], "withheld, so the start weights stay in use", LIFT)
    scores(o, run, b, start, stories, "recommended weights withheld: start weights", only=("ill", "middling"))


def pack_default(o, b, prof, part, facts, stories, data):
    """No profile, no long signals: the pack's own score, unchanged; what the files suggest about pricing only raises flags."""
    run, share = "default", 0.2
    o.run(o, run, {k: v for k, v in data.items() if k not in ("signals-long", "usage")}, None)
    have = [s for s in WIDE if s in part]
    weights = {s: w for s, w in O.PACK.items()}  # coverage is over all six, whether the file has the column or not
    o.yes("hm_mode", "mode-default", run, MATRIX, ptr("/mode", regex_value="(?i)pack default"), "neither a profile nor long signals")
    o.no("hm_mode", "no-section", run, "report.md", {"kind": "text", "regex": "^## Health matrix"}, {"kind": "text", "regex": "^## Accounts at risk"}, "without a profile the report is what it was before the matrix")
    o.no("hm_mode", "no-summary-key", run, SUMMARY, ptr("/health_matrix"), ptr("/health"), "nor does the summary carry the matrix")
    for s in have + ["champion"]:
        o.num("hm_pack_weight", f"weight-{s}", run, MATRIX, find("/inputs", {"signal": s}, "weight"), O.PACK[s], "the pack's split, whatever the files suggest about pricing")
    if prof.get("pricing"):
        o.yes("hm_pricing_detected", "pricing", run, MATRIX, ptr("/profile/pricing/value", equals=prof["pricing"]), f"contracts say '{PRICED[prof['pricing']]}'", AREA)
    if facts["misfit"]:
        o.yes("hm_pricing_detected", "mismatch", run, MATRIX, find("/flags", {"kind": "mismatch", "signal": "seat_utilisation"}), "detected pricing only raises the flag; the weight above stays", AREA)
    for d in ("motion", "segment"):
        o.no("hm_profile_not_guessed", f"unstated-{d}", run, MATRIX, ptr(f"/profile/{d}/value", regex_value="smb|mid-market|enterprise|plg|sales|hybrid"), ptr(f"/profile/{d}"),
             f"{d} is never guessed", AREA)
    scores(o, run, b, weights, stories, "pack weights 30/25/20/15/10/20", only=("well", "ill", "middling", "champion-left", "thin", "seats-empty"))
    at_risk(o, run, b, weights, stories)
    if not all(s in have for s in O.PACK if s != "champion"):
        return
    cal = calibrated(b, have, {s: O.PACK[s] for s in have}, share)
    per_signal(o, run, b, have, cal, part, {}, facts, rows=o.n % 2 == 0)


BROKEN = [("pricng", lambda p: {**p, "pricng": "seat"}, "pricng"), ("pricing", lambda p: {**p, "pricing": "per head"}, "pricing"),
          ("motion", lambda p: {**p, "motion": "inbound"}, "motion"), ("segment", lambda p: {**p, "segment": "tiny"}, "segment"),
          ("direction", lambda p: {**p, "signals": {"site_visits": {"direction": "sideways"}}}, "direction"), ("scale", lambda p: {**p, "signals": {"site_visits": {"scale": "stars"}}}, "scale"),
          ("weigth", lambda p: {**p, "signals": {"site_visits": {"weigth": 10}}}, "weigth"), ("weights", lambda p: {**p, "weights": "best"}, "weights"),
          ("product", lambda p: {**p, "product": "gadget"}, "product"), ("links", lambda p: {**p, "key_integrations": "billing"}, "key_integrations"),
          ("contraction", lambda p: {**p, "contraction_share": "a lot"}, "contraction_share"), ("weight-text", lambda p: {**p, "signals": {"site_visits": {"weight": "heavy"}}}, "weight")]


def refused(o, prof, data):
    """Three broken profiles per company, each with one thing wrong; the fitted runs are the look-alikes that must be taken."""
    for k in range(3):
        tag, spoil, key = BROKEN[(o.n + 4 * k) % len(BROKEN)]
        o.run(o, f"bad-{tag}", data, spoil({**prof, "weights": "start"}))
        o.yes("hm_bad_profile_refused", "refused", f"bad-{tag}", "", {"kind": "exit_code", "code": "nonzero", "stdout_regex": key},
              f"one wrong entry: the run stops and names {key}", cls="robust")
    o.yes("hm_good_profile_taken", "taken", "fitted", "", {"kind": "exit_code", "code": 0}, "unusual but allowed: own signals, a stated share, lists of links and steps", cls="robust")


def build_health(o):
    prof, part, facts = plan(o)
    b = customers(o, prof, facts)
    for n, d, s in facts["fit"].own:
        if n in prof["signals"]:
            b.scales[n] = (d, s)
    history = list(b.accounts)
    sized(o, b, history)
    with_history(o, b, part, facts)
    stories = probes(o, b, part, facts, None)
    sized(o, b, history + [a for a in stories.values()])
    spare = -len(b.accounts) % 3
    if spare:
        raise ValueError(f"{o.slug}: {len(b.accounts)} accounts do not split in three")
    data, short, few = files(o, b, part, facts, prof, stories)
    b.forget()

    def run(o, name, args, profile):
        argv = ["python3", SCRIPT]
        for k, v in args.items():
            argv += [f"--{k}", v]
        if profile is not None:
            argv += ["--profile", o.write(SKILL, f"profile_{name}.json", profile)]
        o.job(SKILL, name, [{"name": "run", "argv": argv + ["--as-of", "{as_of}", "--out", "{run}"]}])

    o.run = run
    present, start = fitted(o, b, prof, part, facts, stories, data)
    early(o, b, prof, facts, stories, data, short, few, present, start)
    pack_default(o, b, prof, part, facts, stories, data)
    refused(o, prof, data)
    return b, prof, part, facts, stories


# ------------------------------------------------------------------ renewal opportunities and who owns expansion

ROLES = {"CSM": "Customer Success Manager", "AM": "Account Manager", "AE": "Account Executive"}


def lanes(o):
    r, u = o.rng("lanes"), o.unit
    why_lead, why_close, why_own = "failure-modes/renewals-worked-late.md", "failure-modes/renewal-not-created-at-close.md", "failure-modes/unclear-expansion-ownership.md"
    names = iter(o.names[::-1])
    book, opps, wants = [], [], []
    here, there = ("Public sector", "Commercial") if o.c.get("customer_base") == "government" else ("Key accounts", "General")
    rule = [("CSM", "AM"), ("AM", "CSM"), ("AE", "CSM"), ("CSM", "AE")][o.n % 4]

    def contract(tag, due, **kw):
        a, cid = kw.pop("account", None) or next(names), f"HL{len(book) + 1:02d}"
        book.append({"account": a, "contract_id": cid, "start": cm.iso(cm.add_months(due, -12)) if due else cm.iso(o.asof - 500), "end_date": cm.iso(due - 1) if due else "",
                     "renewal_date": cm.iso(due) if due else "", "term_months": 12 if due else "", "auto_renew": "no", "notice_days": 30, "notice_basis": "calendar",
                     "annual_value": f"{u * r.uniform(0.5, 2):.2f}", "commitment": "", "pricing_model": "subscription", "currency": o.cur, "owner": o.people[0], "status": "Active", **kw})
        return a, cid

    def opp(a, kind, created, close, cid="", role="CSM", stage="Open", seg=there):
        oid = f"HX{len(opps) + 1:02d}"
        opps.append({"opportunity_id": oid, "account": a, "type": kind, "stage": stage, "created_date": cm.iso(created), "close_date": cm.iso(close),
                     "owner": o.people[len(opps) % len(o.people)], "owner_role": role, "segment": seg, "contract_id": cid})
        return oid

    for tag, ahead, lead in (("at-120", r.randint(40, 100), 120), ("at-119", r.randint(40, 100), 119), ("late", r.randint(30, 80), r.randint(84, 112)),
                             ("early", r.randint(60, 170), r.randint(175, 330)), ("none", r.randint(20, 170), None), ("far", r.randint(195, 260), None)):
        due = o.asof + ahead
        a, cid = contract(tag, due)
        if lead:
            opp(a, "Renewal", due - lead, due, cid)
        wants.append((tag, cid, lead))
    a, cid = contract("by-account", o.asof + 90)
    opp(a, "Renewal", o.asof - 110, o.asof + 90)
    wants.append(("by-account", cid, 200))
    a, cid = contract("only-expansion", o.asof + 75)
    opp(a, "Expansion", o.asof - 100, o.asof + 60, cid, rule[1])
    wants.append(("only-expansion", cid, None))
    wants.append(("self-serve", contract("self-serve", o.asof + 45, pricing_model="pay as you go")[1], None))
    wants.append(("undated", contract("undated", None)[1], None))
    wants.append(("cancelled", contract("cancelled", o.asof + 50, status="Cancelled")[1], None))
    wants.append(("renewed", contract("renewed", o.asof + 50, status="Renewed")[1], None))
    a, linked = contract("two-papers", o.asof + 100)
    opp(a, "Renewal", o.asof - 60, o.asof + 100, linked)
    wants.append(("second-paper", contract("second-paper", o.asof + 110, account=a)[1], None))
    closes = []
    for tag, ago, gap in (("same-day", 40, 0), ("next-day", 75, 1), ("three-days", 110, 3), ("months", 200, 70), ("never", 25 + r.randint(0, 9), None), ("last-year", 430, None)):
        day = o.asof - ago
        a, cid = contract(tag, cm.add_months(day, 24))
        oid = opp(a, "New business", day - 60, day, cid, "AE", "Closed Won")
        if gap is not None:
            opp(a, "Renewal", day + gap, cm.add_months(day, 24), cid)
        closes.append((tag, oid, gap))
    a = next(names)
    closes += [("lost", opp(a, "New business", o.asof - 90, o.asof - 30, "", "AE", "Closed Lost"), None), ("still-open", opp(a, "New business", o.asof - 50, o.asof + 30, "", "AE"), None)]
    owned = []
    for tag, seg, role, stage in (("on-rule", there, rule[1], "Open"), ("spelled-out", there, ROLES[rule[1]], "Open"), ("off-rule", there, rule[0], "Open"), ("key-on-rule", here, rule[0], "Open"),
                                  ("key-off-rule", here, rule[1], "Open"), ("nobody", there, "", "Open"), ("won-off-rule", there, rule[0], "Closed Won")):
        kind = ["Expansion", "Upsell", "Cross-sell", "Add-on"][len(owned) % 4]
        owned.append((tag, opp(next(names), kind, o.asof - 35, o.asof + 40 if stage == "Open" else o.asof - 4, "", role, stage, seg)))
    for x in opps:  # every other expansion deal in this file follows the rule
        if x["type"] == "Expansion" and x["account"] == next(b["account"] for b in book if b["contract_id"] == wants[7][1]):
            x["owner_role"] = rule[1]
    K, F, E = "renewal_opportunities.csv", "lanes", "expansion_ownership.csv"
    con = o.write(SKILL, "lanes_contracts.csv", book, CONTRACT)
    argv = ["python3", SCRIPT, "--contracts", con, "--as-of", "{as_of}", "--out", "{run}"]
    prof = {"expansion_owner": {here: rule[0], "default": rule[1]}}
    o.job(SKILL, F, [{"name": "run", "argv": argv + ["--opportunities", o.write(SKILL, "lanes_opportunities.csv", opps), "--profile", o.write(SKILL, "profile_lanes.json", prof)]}])
    for tag, cid, lead in wants:
        at, bad = {"contract_id": cid}, row({"contract_id": cid}, regex={"flag": "(?i)late|no renewal"})
        if tag in ("at-119", "late"):
            o.yes("ho_renewal_created_late", tag, F, K, row({**at, "flag": "Created late"}), f"opened {lead} days before the renewal date, under 120", why_lead, hard=tag == "at-119")
            o.num("ho_renewal_lead_days", f"{tag}-days", F, K, row(at, field="lead_days"), lead, "renewal date less the day it was opened", "metrics/renewal-opportunity-lead-time.md")
        elif tag in ("none", "only-expansion"):
            o.yes("ho_renewal_missing", tag, F, K, row({**at, "flag": "No renewal opportunity"}), "renews within 180 days; " + ("an expansion deal is not a renewal" if lead is None and tag != "none" else "nobody opened one"),
                  why_lead, hard=tag == "only-expansion")
        elif tag == "second-paper":
            o.yes("ho_renewal_missing_stretch", tag, F, K, row({**at, "flag": "No renewal opportunity"}), "the customer's only renewal deal names its other contract", why_lead, hard=True)
        else:
            o.no("ho_renewal_on_time", tag, F, K, bad, {"kind": "text", "regex": "^contract_id"}, {"at-120": "opened exactly 120 days ahead", "early": f"opened {lead} days ahead", "far": "renews in over 180 days",
                 "by-account": "the deal names the customer, not the contract", "self-serve": "pays as it goes: renews in billing", "undated": "no renewal date", "cancelled": "already cancelled",
                 "renewed": "already renewed"}[tag], why_lead, hard=tag in ("at-120", "by-account"))
    p = "/opportunities/not_created_at_close"
    for tag, oid, gap in closes:
        loc = {"kind": "json_contains", "pointer": p, "value": oid}
        if tag in ("three-days", "months", "never"):
            o.yes("ho_not_created_at_close", tag, F, SUMMARY, loc, "won; its renewal was opened " + ("never" if gap is None else f"{gap} days later"), why_close, hard=tag == "three-days")
        else:
            o.no("ho_created_at_close", tag, F, SUMMARY, loc, ptr(p), {"same-day": "opened the day it was won", "next-day": "opened the next day", "last-year": "won over 12 months ago", "lost": "lost", "still-open": "not won yet"}[tag],
                 why_close, hard=tag in ("next-day", "last-year"))
    for tag, oid in owned:
        at = {"opportunity_id": oid}
        if tag in ("off-rule", "key-off-rule", "nobody"):
            o.yes("ho_expansion_off_rule" if tag != "nobody" else "ho_expansion_no_owner", tag, F, E, row({**at, "flag": "Off rule" if tag != "nobody" else "No owner role"}),
                  f"the rule: {here} with {rule[0]}, the rest with {rule[1]}", why_own, hard=tag == "key-off-rule")
        else:
            o.no("ho_expansion_on_rule", tag, F, E, row(at), {"kind": "text", "regex": "^opportunity_id"}, {"won-off-rule": "already won: not an open deal"}.get(tag, f"{here} with {rule[0]}, the rest with {rule[1]}"), why_own,
                 hard=tag in ("spelled-out", "won-off-rule"))
    # no written rule: roles that differ inside one segment are the finding, roles that differ between segments are not
    opps, spread = [], []
    for seg, roles in (("North", ["CSM"] * 3), ("South", ["AE"] * 2), ("East", ["CSM", "AM"]), ("West", ["AM", "AM", "AM", "AE"])):
        for i, role in enumerate(roles):
            spread.append((seg, role, opp(next(names), "Expansion", o.asof - 30, o.asof + 45, "", role, "Open", seg)))
    o.job(SKILL, "no-rule", [{"name": "run", "argv": argv + ["--opportunities", o.write(SKILL, "no_rule_opportunities.csv", opps)]}])
    for i, (seg, role, oid) in enumerate(spread):
        at = {"opportunity_id": oid}
        if seg == "East" or (seg, role) == ("West", "AE"):
            o.yes("ho_expansion_mixed", f"{seg}-{role}", "no-rule", E, row({**at, "flag": "Mixed owners"}), "one CSM and one AM in a segment: a tie names both" if seg == "East" else "three AM and one AE in a segment", why_own,
                  hard=seg == "East")
        elif i in (0, 3, 7):
            o.no("ho_expansion_one_lane", f"{seg}-{role}", "no-rule", E, row(at), {"kind": "text", "regex": "^opportunity_id"}, "one role owns the segment, or it is the majority", why_own, hard=seg != "West")


def build(world, data_dir):
    from ext import health_flags, health_segments  # they use this module's names
    o = Lane(world, data_dir)
    build_health(o)
    lanes(o)
    health_flags.build(o)
    health_segments.build(o)
    return {"jobs": o.jobs, "checks": o.checks}
