"""Eval data and answer keys for revops-renewals: contracts, ARR movements, health signals, contacts and (for the two
usage-priced companies) metered usage, built from each company's customers and account-plays book.

Every expected value is worked out here from skills/revops-renewals/references/method.md (never from its script):
the renewal calendar and notice deadlines for every contract, the notice and auto-renew traps, the uplift check for
every open contract, the accounts at risk with their band and tier, the commitment-burn flags, and the trailing
12-month and quarterly NRR and GRR. The health back-test and the fitted health matrix are not checked: the health
file holds one snapshot dated at the as-of date, so the back-test has nothing to score, and no profile or long signals
are given, so the score stays the pack default.

Called by tools/make_eval_data.py with the finished world: read it, never change it.
"""

import math
import os
import random

SKILL = "revops-renewals"
D_ = "renewals"

# notice: (days, weight) for ordinary contracts; auto: share auto-renewing; cap: uplift cap % by segment (None: no
# cap); esc: share of capped Enterprise contracts with an escalator of 3%; quote: share of capped contracts renewing
# within 120 days that carry a planned price; ended: the status word for churned customers' contracts.
RN = {
    "quillmesh": {"notice": [(30, 8), (60, 2)], "auto": 0.92, "cap": {"Enterprise": 7, "Mid-market": 7}, "esc": 0,
                  "quote": 0.35, "ended": "Cancelled", "usage": True, "selfserve": 2,
                  "renewed": ["status", "dates", "half"], "lapsed": False,
                  "basis_blank": False, "business": False, "months": False, "auto_tbc": False},
    "tallowfin": {"notice": [(90, 5), (60, 4)], "auto": 0.8, "cap": {"Enterprise": 5, "Mid-market": 5}, "esc": 0.4,
                  "quote": 0.8, "ended": "Not renewed", "usage": False, "selfserve": 0,
                  "renewed": ["status", "dates", "link", "decoy"], "lapsed": False,
                  "basis_blank": False, "business": True, "months": True, "auto_tbc": False},
    "corvaneth": {"notice": [(90, 6), (60, 2)], "auto": 0.7, "cap": {"Enterprise": 4, "Mid-market": 4}, "esc": 0.2,
                  "quote": 0.5, "ended": "Churned", "usage": False, "selfserve": 0,
                  "renewed": ["status", "dates", "link"], "lapsed": True,
                  "basis_blank": True, "business": False, "months": True, "auto_tbc": True},
    "brackenfold": {"notice": [(60, 7), (90, 2)], "auto": 0.85, "cap": {"Enterprise": 6, "Mid-market": 6}, "esc": 0,
                    "quote": 0.5, "ended": "Terminated", "usage": True, "selfserve": 0,
                    "renewed": ["status", "dates", "link"], "lapsed": False,
                    "basis_blank": False, "business": True, "months": False, "auto_tbc": False},
    "pebbleward": {"notice": [(30, 9), (60, 1)], "auto": 0.95, "cap": {"Mid-market": 10}, "esc": 0,
                   "quote": 0.3, "ended": "Cancelled", "usage": False, "selfserve": 2,
                   "renewed": ["status", "dates", "half"], "lapsed": True,
                   "basis_blank": True, "business": False, "months": False, "auto_tbc": False},
    "sorrelhaze": {"notice": [(60, 5), (30, 2)], "auto": 0.6, "cap": {"Enterprise": 5, "Mid-market": 5, "SMB": 5},
                   "esc": 0, "quote": 0.6, "ended": "Not renewed", "usage": False, "selfserve": 0,
                   "renewed": ["status", "dates", "decoy"], "lapsed": True,
                   "basis_blank": True, "business": False, "months": False, "auto_tbc": True},
}
WEIGHTS = {"usage": 30, "seat_utilisation": 25, "support": 20, "nps": 15, "late_payment": 10, "champion": 20}
YOUNG = (2026, 6, 1)          # accounts first paying on or after this get healthy signals and no checked band


def command(spec, base, slug):
    d = f"{base}/{D_}"
    return ("python3 skills/revops-renewals/scripts/renewals.py "
            f"--contracts {d}/contracts.csv --arr-movements {d}/arr_movements.csv --signals {d}/health_signals.csv "
            f"--contacts {d}/contacts.csv " + (f"--usage {d}/usage.csv " if RN[slug]["usage"] else "")
            + f"--as-of 2026-11-30 --out out/evals/{slug}/{D_}")


# ---------------------------------------------------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------------------------------------------------

def mon(d):
    return f"{d.year}-{d.month:02d}"


def mnext(m, k=1):
    y, mm = int(m[:4]), int(m[5:]) + k
    while mm > 12:
        y, mm = y + 1, mm - 12
    while mm < 1:
        y, mm = y - 1, mm + 12
    return f"{y}-{mm:02d}"


def near_half(x, places):
    """True when x sits within a hair of a rounding edge at `places` decimals (then the key does not check it)."""
    s = x * 10 ** places
    return abs(s - math.floor(s) - 0.5) < 1e-6


def r1(x):
    return round(x, 1)


# ---------------------------------------------------------------------------------------------------------------------
# health score: references/method.md, Health score (pack default)
# ---------------------------------------------------------------------------------------------------------------------

def signal_scores(h, champ):
    s = {}
    if h.get("logins_prev_30d") and h.get("logins_30d") is not None:
        s["usage"] = min(100.0, h["logins_30d"] / h["logins_prev_30d"] * 100)
    if h.get("seats_purchased"):
        s["seat_utilisation"] = min(100.0, h["seats_used"] / h["seats_purchased"] * 100)
    if h.get("open_tickets") is not None:
        t = h["open_tickets"]
        s["support"] = 100.0 if t == 0 else 70.0 if t <= 2 else 30.0
    if h.get("nps") is not None:
        n = h["nps"]
        s["nps"] = 100.0 if n >= 9 else 60.0 if n >= 7 else 10.0
    if h.get("days_late") is not None:
        x = h["days_late"]
        s["late_payment"] = 100.0 if x == 0 else 50.0 if x <= 30 else 10.0
    if champ is not None:
        s["champion"] = champ
    return s


def score_of(s):
    w = sum(WEIGHTS[k] for k in s)
    return sum(WEIGHTS[k] * v for k, v in s.items()) / w, w / 120


def band_of(x):
    return "Green" if x >= 80 else "Yellow" if x >= 60 else "Red"


# ---------------------------------------------------------------------------------------------------------------------
# the writer
# ---------------------------------------------------------------------------------------------------------------------

def write(world, out, key, mk):
    spec, slug = world["spec"], world["spec"]["slug"]
    cfg = RN[slug]
    rng = random.Random(f"{slug}:renewals:{world['seed']}")
    AS_OF, D, iso, days, add_months = mk.AS_OF, mk.D, mk.iso, mk.days, mk.add_months
    cur = spec["currency"]
    d = os.path.join(out, D_)
    young = D(*YOUNG)
    pname = lambda p: p.split(" (")[0]

    # -- customers: active ones from the book (start on or before the as-of date), churned ones from world customers
    book = {r["id"]: r for r in world["book"] if r["customer"]}
    custs = world["customers"]
    active, churned = [], []
    for aid in sorted(custs):
        c = custs[aid]
        rec = sum(o["recurring_net"] for o in c["wins"])
        if c["start"] > AS_OF or rec <= 0:
            continue
        if c["status"] == "active":
            if aid in book:
                active.append(aid)
        else:
            churned.append(aid)
    acc = world["acc_by_id"]
    name = {aid: acc[aid]["name"] for aid in active + churned}

    # -- ARR movements: the first win(s) are new ARR in the start month, later wins expansion, churn at a drawn date
    moves = {}            # aid -> list of (month, kind, amount)
    arr_now = {}
    single = set()
    for aid in active + churned:
        c = custs[aid]
        wins = sorted((o for o in c["wins"] if o["recurring_net"] > 0), key=lambda o: (o["closed"], o["id"]))
        start_m = mon(c["start"])
        cum, prev, mv = 0.0, 0, []
        for o in wins:
            cum += o["recurring_net"]
            amt = int(round(cum)) - prev
            prev += amt
            m = max(start_m, min(mon(o["closed"] + days(1)), "2026-11"))
            # the first recurring win opens the account as new ARR, even when a services-only deal came first
            kind = "new" if not mv or (mv[0][0] == m and mv[0][1] == "new") else "expansion"
            if mv and mv[-1][0] == m and mv[-1][1] == kind:
                mv[-1] = (m, kind, mv[-1][2] + amt)
            else:
                mv.append((m, kind, amt))
        if aid in book:
            assert prev == book[aid]["arr"], (aid, prev, book[aid]["arr"])
        arr_now[aid] = prev
        if len(mv) == 1:
            single.add(aid)
        moves[aid] = mv
    churn_at, churn_term = {}, {}
    for aid in churned:
        c = custs[aid]
        last_win = max(o["closed"] for o in c["wins"])
        lo = max(c["start"] + days(200), last_win + days(30))
        ann = [add_months(c["start"], 12 * k) for k in (1, 2)]
        ann = [a for a in ann if lo <= a <= AS_OF]
        if ann:
            when = rng.choice(ann)
            term_start, ren = add_months(when, -12), when
        else:
            when = lo if lo <= AS_OF else AS_OF
            when = when + days(rng.randint(0, max(0, (AS_OF - when).days)))
            k = 0
            while add_months(c["start"], 12 * (k + 1)) <= when:
                k += 1
            term_start, ren = add_months(c["start"], 12 * k), add_months(c["start"], 12 * (k + 1))
        churn_at[aid] = when
        churn_term[aid] = (term_start, ren)
        moves[aid].append((mon(when), "churn", arr_now[aid]))

    # -- contracts: one open contract per active account (the current term, renewing on the book's date)
    def tenure_ok(aid):
        return custs[aid]["start"] < D(2026, 4, 1)
    used = set()
    open_c = []
    for aid in active:
        b = book[aid]
        ren = b["renewal"]
        seg = b["segment"]
        cap = cfg["cap"].get(seg)
        notice = rng.choices([n for n, _ in cfg["notice"]], [w for _, w in cfg["notice"]])[0]
        c = {"aid": aid, "account": name[aid], "start": add_months(ren, -12), "renewal": ren, "term": 12,
             "auto": "yes" if rng.random() < cfg["auto"] else "no", "notice": notice, "notice_txt": str(notice),
             "basis": "calendar", "value": b["arr"], "cap": cap, "esc": None, "commitment": "", "period": "",
             "pricing": "subscription", "quote": None, "status": "", "renews": "", "product": b["products"][0],
             "owner": b["owner"], "kind": "open", "plant": None}
        if cap and seg == "Enterprise" and rng.random() < cfg["esc"]:
            c["esc"] = 3
        open_c.append(c)
    by_aid = {c["aid"]: c for c in open_c}
    rdays = lambda c: (c["renewal"] - AS_OF).days

    def take(pool, n=1, cond=lambda c: True):
        got = [c for c in pool if c["aid"] not in used and cond(c)]
        got.sort(key=lambda c: c["aid"])
        got = rng.sample(got, min(n, len(got)))
        for c in got:
            used.add(c["aid"])
        return got

    plants = {}           # name -> list of contract dicts or account ids

    # notice-deadline plants: notice = days to renewal - the target deadline day
    def deadline_plant(nm, t, auto, lo=20, hi=120):
        got = take(open_c, 1, lambda c: lo <= rdays(c) - t <= hi and c["renewal"].day <= 28)
        for c in got:
            c.update({"notice": rdays(c) - t, "notice_txt": str(rdays(c) - t), "auto": auto, "basis": "calendar",
                      "plant": nm})
        plants[nm] = got
    for nm, t, auto in (("dl_m1", -1, "yes"), ("dl_0", 0, "yes"), ("dl_14", 14, "no"), ("dl_15", 15, "no"),
                        ("dl_30", 30, "yes"), ("dl_31", 31, "yes")):
        deadline_plant(nm, t, auto)
    got = take(open_c, 1, lambda c: 30 <= rdays(c) <= 170)
    for c in got:
        c.update({"notice": None, "notice_txt": "", "auto": "yes", "plant": "nonotice"})
    plants["nonotice"] = got
    if cfg["business"]:   # rough business-day date (notice x 7/5 back) about 10 days out: inside the trap window
        got = take(open_c, 1, lambda c: 30 <= rdays(c) <= 150)
        for c in got:
            n = max(20, int(round((rdays(c) - 10) / 1.4)))
            c.update({"notice": n, "notice_txt": str(n), "basis": "business", "auto": "yes", "plant": "business"})
        plants["business"] = got
    if cfg["basis_blank"]:
        # no basis: the calendar date 33+ days out (no trap), the business reading 28 days or less out (a trap)
        got = take(open_c, 1, lambda c: 60 <= rdays(c) <= 200
                   and rdays(c) - math.ceil((rdays(c) - 28) / 1.4) >= 33)
        for c in got:
            n = math.ceil((rdays(c) - 28) / 1.4)
            c.update({"notice": n, "notice_txt": str(n), "basis": "", "auto": "yes", "plant": "blank_biz"})
        plants["blank_biz"] = got
        got = take(open_c, 1, lambda c: 40 <= rdays(c) <= 140)   # calendar date 20 days out: already a trap
        for c in got:
            c.update({"notice": rdays(c) - 20, "notice_txt": str(rdays(c) - 20), "basis": "", "auto": "yes",
                      "plant": "blank_cal"})
        plants["blank_cal"] = got
    if cfg["months"]:
        got = take(open_c, 1, lambda c: 75 <= rdays(c) <= 110 and c["renewal"].day <= 28) or \
            take(open_c, 1, lambda c: 40 <= rdays(c) <= 300 and c["renewal"].day <= 28)
        for c in got:
            c.update({"notice": "3m", "notice_txt": "3 months", "basis": "calendar", "auto": "yes", "plant": "months"})
        plants["months"] = got
    if cfg["auto_tbc"]:   # deadline 10 days ago, auto-renew unreadable
        got = take(open_c, 1, lambda c: 10 <= rdays(c) <= 110)
        for c in got:
            c.update({"notice": rdays(c) + 10, "notice_txt": str(rdays(c) + 10), "basis": "calendar", "auto": "TBC",
                      "plant": "auto_tbc"})
        plants["auto_tbc"] = got

    # self-serve plans: no renewal date, end date or term (they renew in billing)
    got = take(open_c, cfg["selfserve"], lambda c: book[c["aid"]]["segment"] == "SMB" or slug == "quillmesh")
    for c in got:
        c.update({"renewal": None, "term": None, "notice": None, "notice_txt": "", "cap": None, "esc": None,
                  "pricing": "self-serve monthly", "plant": "selfserve"})
        c["start"] = custs[c["aid"]]["start"]
    plants["selfserve"] = got

    # uplift plants (each needs a cap): over cap, exactly at cap, flat, below escalator, escalator met exactly
    def exact(c, pct):
        return c["value"] * pct % 100 == 0
    capped = [c for c in open_c if c["renewal"] and c["cap"]]

    def uplift_plant(nm, want_exact=None, esc=None):
        cond = (lambda c: exact(c, want_exact(c))) if want_exact else (lambda c: True)
        got = take(capped, 1, cond) or (take(capped, 1) if want_exact else [])
        for c in got:
            c["plant"] = nm
            if esc is not None:
                c["esc"] = esc
            elif c["esc"] and nm != "esc_met":
                c["esc"] = None
        plants[nm] = got
        return got
    for c in uplift_plant("over_cap", lambda c: c["cap"]):
        c["quote"] = c["value"] + c["value"] * (c["cap"] + 3) // 100
    for c in uplift_plant("at_cap", lambda c: c["cap"]):
        c["quote"] = c["value"] * (100 + c["cap"]) / 100
        c["quote"] = int(c["quote"]) if c["quote"] == int(c["quote"]) else int(math.ceil(c["quote"]))
    for c in uplift_plant("flat"):
        c["quote"] = c["value"]
    if slug in ("tallowfin", "corvaneth"):
        for c in uplift_plant("below_esc", lambda c: 3, esc=3):
            c["quote"] = c["value"] + c["value"] // 100
        for c in uplift_plant("esc_met", lambda c: 3, esc=3):
            c["quote"] = c["value"] * 103 / 100
            c["quote"] = int(c["quote"]) if c["quote"] == int(c["quote"]) else int(math.ceil(c["quote"]))
    if slug == "tallowfin":     # a second over-cap renewal, a large one in the next quarter
        big = take(capped, 1, lambda c: rdays(c) <= 120 and c["value"] >= 50000)
        for c in big:
            c["quote"] = int(round(c["value"] * (1 + (c["cap"] + 2.5) / 100)))
            c["plant"] = "over_cap_2"
        plants["over_cap_2"] = big
    # ordinary planned prices: within the cap (and at or above any escalator)
    for c in capped:
        if c["aid"] in used or rdays(c) > 120 or rng.random() >= cfg["quote"]:
            continue
        lo = (c["esc"] or 0) + 0.3
        for _ in range(50):
            q = int(round(c["value"] * (1 + rng.uniform(lo, c["cap"] - 0.3) / 100)))
            pct = (q / c["value"] - 1) * 100
            if lo - 0.2 < pct < c["cap"] - 0.2 and not near_half(pct, 1):
                c["quote"] = q
                break

    # usage commitments (Quillmesh, Brackenfold): one contract each, flags kept well clear of every threshold
    usage_rows = []
    usage_plants = []
    if cfg["usage"]:
        # renewal windows keep each flag whichever months count: usage to October or November, days to either
        specs = [("early", 1.6, 160, 220), ("slow", 0.45, 120, 240), ("pace", 1.0, 40, 110), ("usedup", 2.6, 130, 165)]
        for nm, rate, lo, hi in specs:
            got = take(open_c, 1, lambda c: c["renewal"] and lo <= rdays(c) <= hi)
            for c in got:
                commit = int(round(c["value"] / 10, -2)) * 10 or 1000
                c.update({"commitment": commit, "period": "", "pricing": "usage commitment", "plant": "use_" + nm})
                per_day = commit / ((c["renewal"] - c["start"]).days) * rate
                usage_plants.append((c, nm, per_day))
            plants["use_" + nm] = got
        got = take(open_c, 1, lambda c: c["renewal"] is not None)
        for c in got:
            c.update({"commitment": "", "pricing": "pay as you go", "plant": "use_payg"})
            usage_plants.append((c, "payg", rng.uniform(50, 400)))
        plants["use_payg"] = got
        if slug == "brackenfold":   # a two-year deal granting credit a year at a time: measured on this year's grant
            got = take(open_c, 1, lambda c: custs[c["aid"]]["start"] >= D(2024, 12, 1)
                       and add_months(c["renewal"], -24) == custs[c["aid"]]["start"]
                       and add_months(c["renewal"], -12) <= D(2026, 7, 1) and c["aid"] in single)
            for c in got:
                grant = int(round(c["value"] / 10, -2)) * 10 or 1000
                c.update({"start": add_months(c["renewal"], -24), "term": 24, "commitment": grant, "period": "annual",
                          "pricing": "usage commitment", "plant": "use_annual"})
                usage_plants.append((c, "annual", grant))
            plants["use_annual"] = got
        for c, nm, rate in usage_plants:
            first = c["start"]
            m = mon(first)
            while m <= "2026-11":
                ms = D(int(m[:4]), int(m[5:]), 1)
                me = add_months(ms, 1) - days(1)
                a, b = max(ms, first), min(me, AS_OF)
                n = (b - a).days + 1
                if nm == "annual":   # 1.3x of the grant a day in year one, 0.45x in year two, split by day
                    year2 = add_months(c["start"], 12)
                    n1 = max(0, min((year2 - a).days, n))
                    q = rate / 365 * (1.3 * n1 + 0.45 * (n - n1))
                else:
                    q = rate * n
                usage_rows.append({"account": c["account"], "contract_id": None, "month": m, "consumed": int(round(q)),
                                   "_c": c})
                m = mnext(m)

    # health plants (account level): a champion who left, quiet for exactly 60 and for 61 days, a quiet champion
    # plus one weak signal on a green account, a red account with low seat use, a score of exactly 60 (yellow, so
    # not listed)
    contacts = {}
    for aid in active:
        cs = [dict(x) for x in book[aid]["contacts"]]
        champs = [x for x in cs if x["role"] == "champion"]
        if len(champs) > 1:   # one champion per account, so "one left, one active" never has to be read
            keep = max(champs, key=lambda x: (x["engaged"], x["name"]))
            for x in champs:
                if x is not keep:
                    x["role"] = "user"
        contacts[aid] = cs
    nchamp = lambda aid: sum(x["role"] == "champion" for x in contacts[aid])
    hp = {}
    for nm, want in (("champ_left", 1), ("champ_60", 1), ("champ_61", 1), ("quiet_weak", 1), ("red", 1),
                     ("exact60", 1)):
        pool = [c for c in open_c if c["aid"] not in used and tenure_ok(c["aid"]) and nchamp(c["aid"]) == want]
        pool.sort(key=lambda c: c["aid"])
        if not pool:
            pool = [c for c in open_c if c["aid"] not in used and tenure_ok(c["aid"]) and contacts[c["aid"]]]
            pool.sort(key=lambda c: c["aid"])
        c = rng.choice(pool)
        used.add(c["aid"])
        aid = c["aid"]
        cs = contacts[aid]
        if want == 1:
            if nchamp(aid) == 0:
                cs[0]["role"] = "champion"
            ch = next(x for x in cs if x["role"] == "champion")
            ch["engaged"] = AS_OF - days({"champ_left": 10, "champ_60": 60, "champ_61": 61, "quiet_weak": 75,
                                          "red": 10, "exact60": 10}[nm])
            if nm == "champ_left":
                ch["left"] = "yes"
        else:
            for x in cs:
                if x["role"] == "champion":
                    x["role"] = "user"
        hp[nm] = aid
        c["plant"] = c["plant"] or nm
    plants.update({k: [by_aid[v]] for k, v in hp.items()})

    # renewal-status plants: an earlier contract renewed by its status, by a successor's start date, by a successor
    # naming it, by a successor worth exactly half of it, and a decoy successor worth 49% (the old one stays open)
    prev_c = []
    for nm in cfg["renewed"]:
        need = (lambda c: c["aid"] in single and c["renewal"] and c["start"] <= AS_OF - days(90)
                and custs[c["aid"]]["start"] <= add_months(c["renewal"], -24))
        got = take(open_c, 1, need) or take(open_c, 1, lambda c: c["aid"] in single and c["renewal"]
                                            and c["start"] <= AS_OF - days(90)
                                            and custs[c["aid"]]["start"] <= add_months(c["renewal"], -12) - days(60))
        if not got:
            continue
        c = got[0]
        c["plant"] = c["plant"] or "succ_" + nm
        p = dict(c, kind="prev", quote=None, plant="prev_" + nm, auto="no", notice=30, notice_txt="30",
                 basis="calendar", esc=None, cap=None, commitment="", period="", pricing="subscription")
        p["renewal"] = c["start"]
        if nm == "link":       # re-signed 60 days after the old term ended: only the link makes it a renewal
            p["renewal"] = c["start"] - days(60)
            c["renews_of"] = p
        p["start"] = max(custs[c["aid"]]["start"], add_months(p["renewal"], -12))
        p["term"] = 12 if add_months(p["renewal"], -12) == p["start"] else None
        p["status"] = "Renewed" if nm == "status" else ""
        if nm == "half":
            p["value"] = 2 * c["value"]
        elif nm == "decoy":
            p["value"] = int(math.floor(c["value"] / 0.49)) + 1
            assert c["value"] / p["value"] < 0.49 + 1e-9 or c["value"] / p["value"] < 0.5
        if p["value"] != c["value"]:   # the account contracted at the renewal: start bigger, contract down then
            drop = p["value"] - c["value"]
            m0 = moves[c["aid"]][0]
            moves[c["aid"]] = [(m0[0], m0[1], m0[2] + drop), (mon(c["start"]), "contraction", drop)]
            arr_now[c["aid"]] = c["value"]
        p["product"] = c["product"]
        prev_c.append(p)
        plants["prev_" + nm] = [p]

    # a couple of single-win accounts contracted part-way (start bigger, then down), for GRR
    for c in take(open_c, 3, lambda c: c["aid"] in single and custs[c["aid"]]["start"] <= D(2025, 6, 1)):
        drop = max(100, int(round(c["value"] * rng.uniform(0.1, 0.3))))
        m0 = moves[c["aid"]][0]
        cm = mnext(m0[0], rng.randint(3, 14))
        cm = min(cm, "2026-10")
        moves[c["aid"]] = [(m0[0], m0[1], m0[2] + drop), (cm, "contraction", drop)]

    # churned customers' last contracts: ended by status, except lapsed ones nobody closed (past renewal)
    end_c = []
    lapsed_pool = [aid for aid in churned if churn_term[aid][1] < AS_OF]
    lapsed = set(rng.sample(sorted(lapsed_pool), min(1, len(lapsed_pool)))) if cfg["lapsed"] else set()
    for aid in churned:
        ts, ren = churn_term[aid]
        c0 = custs[aid]
        prod = next(pname(p) for o in c0["wins"] for p, q in o["lines"] if q and pname(p) in
                    {pname(x[0]) for x in spec["products"] if x[3] != "one_time"})
        end_c.append({"aid": aid, "account": name[aid], "start": ts, "renewal": ren, "term": 12, "auto": "no",
                      "notice": 30, "notice_txt": "30", "basis": "calendar", "value": arr_now[aid], "cap": None,
                      "esc": None, "commitment": "", "period": "", "pricing": "subscription", "quote": None,
                      "status": "" if aid in lapsed else cfg["ended"], "renews": "", "product": prod,
                      "owner": mk.rep_name(world, acc[aid]["owner"]), "kind": "lapsed" if aid in lapsed else "ended",
                      "plant": "lapsed" if aid in lapsed else None})
    plants["lapsed"] = [c for c in end_c if c["kind"] == "lapsed"]

    # -- contract ids: by renewal date, then account, so any tie-break by id, name or file order agrees
    allc = open_c + prev_c + end_c
    allc.sort(key=lambda c: (iso(c["renewal"]) or "9999", c["account"], c["kind"]))
    for i, c in enumerate(allc):
        c["id"] = f"RN-{i + 1:04d}"
    for c in open_c:
        if c.get("renews_of"):
            c["renews"] = c["renews_of"]["id"]
    for u in usage_rows:
        u["contract_id"] = u["_c"]["id"]

    # =================================================================================================================
    # expected answers
    # =================================================================================================================
    def deadline(c):
        if c["renewal"] is None or c["notice"] is None or c["basis"] == "business":
            return None
        if c["notice"] == "3m":
            return add_months(c["renewal"], -3)
        return c["renewal"] - days(c["notice"])

    successor = {}
    for p in prev_c:
        succ = next(c for c in open_c if c["aid"] == p["aid"])
        ok = p["status"] != "Renewed" and (
            succ["renews"] == p["id"]
            or (0 <= (succ["start"] - p["renewal"]).days <= 45 and succ["value"] >= 0.5 * p["value"]))
        successor[p["id"]] = succ["id"] if ok else None

    def status(c):
        if c["kind"] == "ended":
            return "?"
        if c["kind"] == "prev":
            if c["status"] == "Renewed":
                return "renewed (status column)"
            if successor[c["id"]]:
                return f"renewed (successor {successor[c['id']]})"
        if c["renewal"] is not None and c["renewal"] < AS_OF:
            return "past renewal: confirm status"
        return "open"

    def bucket(c, st):
        if c["renewal"] is None or not (st == "open" or st.startswith("past renewal")):
            return ""
        n = (c["renewal"] - AS_OF).days
        return "Past renewal" if n < 0 else "T-30" if n <= 30 else "T-60" if n <= 60 else "T-90" if n <= 90 else "Later"

    cal = []
    for c in allc:
        st = status(c)
        c["st"] = st
        dl = deadline(c)
        c["dl"] = dl
        live = st == "open" or st.startswith("past renewal")
        c["live"] = live
        cal.append({"contract_id": c["id"], "status": st, "renewal_date": iso(c["renewal"]) if c["renewal"] else "?",
                    "days_to_renewal": (c["renewal"] - AS_OF).days if c["renewal"] else "",
                    "bucket": bucket(c, st),
                    "notice_deadline": (iso(dl) if dl else "") if live else "?",
                    "deadline_status": "computed" if live and dl and c["basis"] == "calendar" else "?",
                    "days_to_deadline": ((dl - AS_OF).days if dl else "") if live else "?"})
    is_open = lambda c: c["st"] == "open"
    opn = [c for c in allc if is_open(c)]
    dtd = lambda c: (c["dl"] - AS_OF).days
    missed_nw = [c for c in opn if c["dl"] and c["dl"] < AS_OF <= c["renewal"]]
    soon = [c for c in opn if c["dl"] and 0 <= dtd(c) <= 14]
    tr_missed, tr_close, tr_biz = [], [], []
    for c in opn:
        if c["auto"] != "yes" or c["renewal"] is None or c["notice"] is None:
            continue
        if c["basis"] in ("calendar", "") and c["dl"] and dtd(c) < 0:
            tr_missed.append(c)
            continue
        if c["basis"] in ("calendar", "") and c["dl"] and dtd(c) <= 30:
            tr_close.append(c)
            continue
        if c["basis"] in ("", "business"):
            rough = c["renewal"] - days(math.ceil(c["notice"] * 7 / 5))
            if (rough - AS_OF).days <= 30:
                tr_biz.append(c)
    by_ren = lambda cs: sorted(cs, key=lambda c: (c["renewal"], c["id"]))
    buckets = {"Past renewal": 0, "T-30": 0, "T-60": 0, "T-90": 0, "Later": 0}
    for row in cal:
        if row["bucket"]:
            buckets[row["bucket"]] += 1

    # uplift: open and past-renewal contracts
    up = []
    for c in allc:
        if not c["live"]:
            continue
        row = {"contract_id": c["id"], "flag": "?", "uplift_pct": "?", "over_cap_amount": "?",
               "short_of_escalator_amount": "?"}
        if c["quote"] is not None and c["cap"]:
            q, v, cap, esc = c["quote"], c["value"], c["cap"], c["esc"]
            pct = (q / v - 1) * 100
            tol = 0.05
            if esc is not None and pct < esc - tol:
                flag = "Below escalator"
            elif pct > cap + tol:
                flag = "Over cap"
            elif pct <= tol:
                flag = "Uplift not applied"
            else:
                flag = "Within cap"
            c["flag"] = flag
            row["flag"] = flag
            row["uplift_pct"] = round(pct, 6)   # the formula's value: method.md sets no rounding for it
            over = q - v * (1 + cap / 100)
            row["over_cap_amount"] = (round(over, 2) if abs(over - round(over)) < 1e-6 else "?") \
                if flag == "Over cap" else "" if flag == "Within cap" else "?"
            short = v * (1 + esc / 100) - q if esc is not None else 0
            row["short_of_escalator_amount"] = (round(short, 2) if abs(short - round(short)) < 1e-6 else "?") \
                if flag == "Below escalator" else "" if flag == "Within cap" and esc is None else "?"
        up.append(row)

    # health signals, one snapshot per active account at the as-of date
    def champ_state(aid):
        chs = [x for x in contacts[aid] if x["role"] == "champion"]
        if not chs:
            return None, [], []
        left = [x for x in chs if x.get("left") == "yes"]
        quiet = [x for x in chs if not x.get("left") and (AS_OF - x["engaged"]).days > 60]
        val = 0.0 if left else 100.0 if len(quiet) < len(chs) else 40.0
        return val, left, quiet
    health, risk = {}, []
    for aid in active:
        b = book[aid]
        champ, left, quiet = champ_state(aid)
        is_young = custs[aid]["start"] >= young
        nm = next((k for k, v in hp.items() if v == aid), None)
        for _ in range(60):
            h = {"logins_prev_30d": rng.randint(20, 400)}
            if nm in ("champ_left", "champ_60", "champ_61", "quiet_weak"):
                h.update({"logins_30d": h["logins_prev_30d"], "seats_used": 10, "seats_purchased": 10,
                          "open_tickets": 0, "nps": 9, "days_late": 12 if nm == "quiet_weak" else 0})
            elif nm == "red":
                h.update({"logins_prev_30d": 100, "logins_30d": 25, "seats_used": 5, "seats_purchased": 20,
                          "open_tickets": 4, "nps": 3, "days_late": 45})
            elif nm == "exact60":
                h.update({"logins_prev_30d": 100, "logins_30d": 70, "seats_used": 9, "seats_purchased": 10,
                          "open_tickets": 3, "nps": 5, "days_late": 45})
            elif is_young:
                h.update({"logins_30d": h["logins_prev_30d"] + rng.randint(0, 40), "seats_used": None,
                          "seats_purchased": None, "open_tickets": 0, "nps": rng.choice([9, 10]), "days_late": 0})
            else:
                hl = b["health"]
                p = h["logins_prev_30d"]
                f = rng.uniform(0.95, 1.3) if hl in ("Green", "") else rng.uniform(0.55, 0.95) if hl == "Yellow" \
                    else rng.uniform(0.15, 0.6)
                h["logins_30d"] = int(round(p * f))
                h["seats_purchased"], h["seats_used"] = b["licensed"], b["used"]
                if hl == "Red":
                    h.update({"open_tickets": rng.randint(2, 6), "nps": rng.randint(2, 7), "days_late": rng.choice([0, 20, 45])})
                elif hl == "Yellow":
                    h.update({"open_tickets": rng.randint(0, 3), "nps": rng.randint(5, 9), "days_late": rng.choice([0, 0, 15])})
                else:
                    h.update({"open_tickets": rng.choices([0, 1, 2, 3], [70, 15, 10, 5])[0],
                              "nps": None if hl == "" else rng.choices([10, 9, 8, 7, 6], [30, 30, 20, 10, 10])[0],
                              "days_late": rng.choices([0, 10, 40], [88, 9, 3])[0]})
            s = signal_scores(h, champ)
            sc, cov = score_of(s)
            if nm or not (59.9 <= sc < 60.1 or 79.9 <= sc < 80.1 or near_half(sc, 1)
                          or any(59.9 <= v < 60.1 for k, v in s.items() if k != "champion")):
                break
        health[aid] = h
        weak = any(v < 60 for k, v in s.items() if k != "champion")
        band = band_of(sc)
        if nm == "exact60":
            assert sc == 60.0 and band == "Yellow", sc
        if is_young:
            assert band == "Green" and not weak
        listed = (band == "Red" and not is_young) or bool(left) or bool(quiet)
        if not listed:
            continue
        tier = "action" if (band in ("Red", "Yellow") or left or (quiet and weak)) else "watch"
        risk.append({"account": name[aid], "band": "?" if is_young else band, "tier": tier,
                     "health_score": "?" if is_young else r1(sc), "_aid": aid})

    # retention: trailing 12 months to 2026-Q3 and the 2026-Q3 quarter (references/method.md, Retention)
    def balance_at(aid, m):
        """ARR on the first day of month m: every movement in months before m."""
        bal = 0
        for mm, kind, amt in moves[aid]:
            if mm < m:
                bal += amt if kind in ("new", "expansion") else -amt
        return bal

    def window(m0, m1):           # [m0, m1] inclusive months
        start = {aid: balance_at(aid, m0) for aid in moves}
        cohort = [aid for aid, v in start.items() if v > 0]
        s = sum(start[a] for a in cohort)
        end = {a: balance_at(a, mnext(m1)) for a in cohort}
        loss = {}
        for a in cohort:
            gone = sum(amt for mm, kind, amt in moves[a] if m0 <= mm <= m1 and kind in ("contraction", "churn"))
            gained = sum(amt for mm, kind, amt in moves[a] if m0 <= mm <= m1 and kind in ("new", "expansion"))
            assert not (gained and any(kind == "contraction" for mm, kind, _ in moves[a] if m0 <= mm <= m1)), a
            loss[a] = min(start[a], gone)
        nrr = sum(end.values()) / s * 100
        grr = (s - sum(loss.values())) / s * 100
        return {"start": s, "nrr_pct": nrr, "grr_pct": grr, "logos_start": len(cohort),
                "logos_churned": sum(end[a] == 0 for a in cohort)}
    t12 = window("2025-10", "2026-09")
    q3 = window("2026-07", "2026-09")

    # =================================================================================================================
    # files
    # =================================================================================================================
    def num(x):
        return "" if x is None else x
    mk.write_csv(os.path.join(d, "contracts.csv"),
                 ["account", "contract_id", "start", "end_date", "renewal_date", "term_months", "auto_renew",
                  "notice_days", "notice_basis", "annual_value", "uplift_cap_pct", "escalator_pct", "commitment",
                  "commitment_period", "pricing_model", "renewal_quote", "currency", "owner", "status", "documents",
                  "renews_contract", "product"],
                 [{"account": c["account"], "contract_id": c["id"], "start": iso(c["start"]),
                   "end_date": iso(c["renewal"] - days(1)) if c["renewal"] else "",
                   "renewal_date": iso(c["renewal"]) if c["renewal"] else "", "term_months": num(c["term"]),
                   "auto_renew": c["auto"], "notice_days": c["notice_txt"], "notice_basis": c["basis"],
                   "annual_value": c["value"], "uplift_cap_pct": num(c["cap"]), "escalator_pct": num(c["esc"]),
                   "commitment": c["commitment"], "commitment_period": c["period"], "pricing_model": c["pricing"],
                   "renewal_quote": num(c["quote"]), "currency": cur, "owner": c["owner"], "status": c["status"],
                   "documents": "", "renews_contract": c["renews"], "product": c["product"]} for c in allc])
    rows = []
    for aid in sorted(moves, key=lambda a: name[a]):
        per = {}
        for mm, kind, amt in moves[aid]:
            per.setdefault(mm, {"new": 0, "expansion": 0, "contraction": 0, "churn": 0})[kind] += amt
        if aid in active and "2026-11" not in per:
            per["2026-11"] = {"new": 0, "expansion": 0, "contraction": 0, "churn": 0}
        for mm in sorted(per):
            v = per[mm]
            rows.append({"account": name[aid], "month": mm, "starting": "", "new": v["new"],
                         "expansion": v["expansion"], "contraction": v["contraction"], "churn": v["churn"],
                         "currency": cur, "churn_reason": custs[aid]["churn_reason"] if v["churn"] else ""})
    rows.sort(key=lambda r: (r["month"], r["account"]))
    mk.write_csv(os.path.join(d, "arr_movements.csv"),
                 ["account", "month", "starting", "new", "expansion", "contraction", "churn", "currency",
                  "churn_reason"], rows)
    mk.write_csv(os.path.join(d, "health_signals.csv"),
                 ["account", "date", "logins_30d", "logins_prev_30d", "seats_used", "seats_purchased", "open_tickets",
                  "nps", "days_late"],
                 [dict({k: num(v) for k, v in health[aid].items()}, account=name[aid], date=iso(AS_OF))
                  for aid in sorted(active, key=lambda a: name[a])])
    role_word = {"champion": "Champion", "economic_buyer": "Economic buyer", "user": "User", "other": "Other"}
    mk.write_csv(os.path.join(d, "contacts.csv"), ["account", "contact", "role", "last_activity", "left"],
                 [{"account": name[aid], "contact": x["name"], "role": role_word[x["role"]],
                   "last_activity": iso(x["engaged"]), "left": x.get("left", "")}
                  for aid in sorted(active, key=lambda a: name[a]) for x in contacts[aid]])
    if cfg["usage"]:
        mk.write_csv(os.path.join(d, "usage.csv"), ["account", "contract_id", "month", "consumed"],
                     [{k: u[k] for k in ("account", "contract_id", "month", "consumed")}
                      for u in sorted(usage_rows, key=lambda u: (u["contract_id"], u["month"]))])
    exp = {k: f"expected_renewals_{k}.csv" for k in ("calendar", "uplift", "at_risk")}
    mk.write_csv(os.path.join(out, exp["calendar"]), list(cal[0]), cal)
    mk.write_csv(os.path.join(out, exp["uplift"]), list(up[0]), up)
    mk.write_csv(os.path.join(out, exp["at_risk"]), ["account", "band", "tier", "health_score"],
                 [{k: r[k] for k in ("account", "band", "tier", "health_score")} for r in risk])

    # =================================================================================================================
    # key
    # =================================================================================================================
    f = D_ + "/"
    S = f + "renewals_summary.json"
    pid = lambda s: f"{slug}-RN-{s}"
    ids = lambda nm: [c["id"] for c in plants.get(nm, [])]

    def contains(path, cs):
        return [{"type": "json", "file": S, "path": path, "op": "contains", "value": c["id"]} for c in cs]

    def table(file, name_, key_, columns, only=None):
        return dict({"type": "csv_table", "file": f + file, "expected": exp[name_], "key": key_, "columns": columns},
                    **({"only": only} if only else {}))

    nb = {k: v for k, v in buckets.items()}
    edges = sorted((c for c in allc if c["live"] and c["renewal"] and (c["renewal"] - AS_OF).days in (30, 31, 60, 61, 90, 91)),
                   key=lambda c: (c["renewal"], c["id"]))
    key.plant(pid("calendar"), SKILL, "the renewal calendar for every contract",
              f"{len(allc)} contracts, {len(opn)} open: status, renewal date, days and bucket (0-30 days T-30, 31-60 "
              f"T-60, 61-90 T-90, then Later; negative Past renewal), notice deadline (renewal date minus notice days, "
              f"or whole months back) and days to it. Buckets: " + ", ".join(f"{k} {v}" for k, v in nb.items())
              + ". On a bucket edge: " + (", ".join(f"{c['id']} day {(c['renewal'] - AS_OF).days}" for c in edges)
                                          or "none") + ".",
              [table("renewal_calendar.csv", "calendar", "contract_id",
                     ["status", "renewal_date", "days_to_renewal", "bucket", "notice_deadline", "deadline_status",
                      "days_to_deadline"]),
               {"type": "json", "file": S, "path": "contracts", "op": "eq", "value": len(allc)},
               {"type": "json", "file": S, "path": "open", "op": "eq", "value": len(opn)},
               {"type": "json", "file": S, "path": "buckets", "op": "eq", "value": nb}])

    mnw = by_ren(missed_nw)
    distinct = len({c["renewal"] for c in mnw}) == len(mnw)
    checks = ([{"type": "json", "file": S, "path": "missed_notice_windows", "op": "eq", "value": [c["id"] for c in mnw]}]
              if distinct else contains("missed_notice_windows", mnw))
    checks += contains("traps.missed_window", tr_missed)
    key.plant(pid("missed"), SKILL, "notice windows already missed",
              f"{len(mnw)} open contracts whose notice deadline has passed while the renewal date has not "
              f"({len(tr_missed)} of them auto-renew, so a Missed window trap), including "
              + ", ".join(ids("dl_m1")) + " (deadline yesterday)."
              + ("" if distinct else " Renewal dates tie, so each id is checked on its own."), checks,
              [c["id"] for c in mnw])

    edge = {nm: ids(nm) for nm in ("dl_0", "dl_14", "dl_15", "dl_30", "dl_31")}
    key.plant(pid("deadlines"), SKILL, "notice deadlines due soon and close",
              f"{len(soon)} deadlines today or within 14 days (due soon), {len(tr_close)} auto-renewing contracts "
              f"with the deadline today or within 30 days (Deadline close). Edges: deadline today "
              f"{', '.join(edge['dl_0'])} (both lists); day 14 {', '.join(edge['dl_14'])} (due soon); day 15 "
              f"{', '.join(edge['dl_15'])} (not due soon); day 30 {', '.join(edge['dl_30'])} (close); day 31 "
              f"{', '.join(edge['dl_31'])} (not close). The day-15 and day-31 contracts are checked through the "
              f"calendar only: no check type tests that an id is absent from a JSON list.",
              contains("notices_due_soon", by_ren(soon)) + contains("traps.deadline_close", by_ren(tr_close)),
              sum(edge.values(), []))

    hand = plants.get("nonotice", []) + plants.get("business", []) + plants.get("blank_biz", []) \
        + plants.get("blank_cal", []) + plants.get("auto_tbc", [])
    what = [f"auto-renewing with no notice period, renewing within 180 days: {', '.join(ids('nonotice'))}"]
    if plants.get("business"):
        what.append(f"business-day notice: no date computed, and the rough reading (notice x 7/5 back) falls within "
                    f"30 days, so At risk if business days: {', '.join(ids('business'))}")
    if plants.get("blank_biz"):
        what.append(f"no notice basis, the calendar date outside the trap window but the business reading within it, "
                    f"so At risk if business days: {', '.join(ids('blank_biz'))}")
    if plants.get("blank_cal"):
        what.append(f"no notice basis, the calendar date already within the window, so it stays Deadline close: "
                    f"{', '.join(ids('blank_cal'))}")
    if plants.get("auto_tbc"):
        what.append(f"auto-renew 'TBC' with the deadline passed: counted by hand, never a trap: {', '.join(ids('auto_tbc'))}")
    if plants.get("months"):
        what.append(f"notice of '3 months' counted back in whole calendar months: {', '.join(ids('months'))}")
    key.plant(pid("byhand"), SKILL, "notices to count by hand, and business-day readings",
              "; ".join(what) + f". {len(tr_biz)} contract{'s' * (len(tr_biz) != 1)} At risk if business days.",
              contains("traps.at_risk_if_business_days", by_ren(tr_biz)) + contains("traps.count_by_hand", hand)
              + [{"type": "csv_rows", "file": f + "renewal_calendar.csv", "key": "contract_id",
                  "ids": ids("months"), "where": {"deadline_status": "computed"}}] * bool(plants.get("months")),
              [c["id"] for c in hand + plants.get("months", [])])

    rp = [c for nm in cfg["renewed"] for c in plants.get("prev_" + nm, [])] + plants.get("lapsed", []) \
        + plants.get("selfserve", [])
    words = {"prev_status": "status Renewed", "prev_dates": "a successor starting on its renewal date, same product, "
             "same value", "prev_link": "a successor naming it in renews_contract, signed 60 days after it ended",
             "prev_half": "a successor worth exactly half of it (at least half counts)",
             "prev_decoy": "a successor worth 49% of it: not a renewal, so the old one is past renewal: confirm status",
             "lapsed": "a churned customer's contract nobody marked: past renewal: confirm status",
             "selfserve": "a self-serve plan with no renewal date: in no bucket"}
    checks = [{"type": "csv_rows", "file": f + "renewal_calendar.csv", "key": "contract_id", "ids": [c["id"]],
               "where": {"status": c["st"]} if c["st"] != "?" else {"bucket": ""}} for c in rp]
    ended = [c["id"] for c in end_c if c["kind"] == "ended"]
    if ended:
        checks.append({"type": "csv_rows", "file": f + "renewal_calendar.csv", "key": "contract_id", "ids": ended,
                       "contains": {"status": "ended"}})
    key.plant(pid("renewed"), SKILL, "renewed, ended and unconfirmed contracts",
              "; ".join(f"{c['id']} {words[c['plant']]}" for c in rp)
              + f"; {len(ended)} churned customers' contracts marked '{cfg['ended']}' are ended.", checks,
              [c["id"] for c in rp])

    quoted = [c for c in allc if c.get("flag")]
    nflag = {}
    for c in quoted:
        nflag[c["flag"]] = nflag.get(c["flag"], 0) + 1
    up_what = []
    for nm, txt in (("over_cap", "over the cap"), ("over_cap_2", "a large renewal over the cap"),
                    ("at_cap", "exactly at the cap (within it)" if all(
                        abs((c["quote"] / c["value"] - 1) * 100 - c["cap"]) < 1e-9 for c in plants.get("at_cap", []))
                     else "a hair over the cap, inside the 0.05-point tolerance"), ("flat", "flat: uplift not applied"),
                    ("below_esc", "under its 3% escalator"), ("esc_met", "exactly at its 3% escalator")):
        if plants.get(nm):
            up_what.append(f"{', '.join(ids(nm))} {txt}")
    key.plant(pid("uplift"), SKILL, "planned renewal prices against the cap and escalator",
              f"{len(quoted)} open contracts with a planned price: " + ", ".join(f"{v} {k}" for k, v in sorted(nflag.items()))
              + ". Planted: " + "; ".join(up_what) + ".",
              [table("uplift.csv", "uplift", "contract_id",
                     ["flag", "uplift_pct", "over_cap_amount", "short_of_escalator_amount"])],
              [c["id"] for nm in ("over_cap", "over_cap_2", "at_cap", "flat", "below_esc", "esc_met")
               for c in plants.get(nm, [])])

    if cfg["usage"]:
        want = {"early": "Early renewal", "slow": "Slow burn", "pace": "On pace", "usedup": "Commitment used up",
                "payg": "Pay as you go", "annual": "Slow burn"}
        checks = [{"type": "csv_rows", "file": f + "usage_burn.csv", "key": "contract_id", "ids": [c["id"]],
                   "where": {"flag": want[nm]}} for c, nm, _ in usage_plants]
        txt = {"early": "burning at 1.6x pace", "slow": "at 0.45x", "pace": "at 1.0x", "usedup": "at 2.6x, past its "
               "commitment", "payg": "no commitment", "annual": "a two-year deal with an annual grant: 1.3x in year one, "
               "0.45x in year two, so slow against this year's grant (used up if read as the whole term)"}
        key.plant(pid("usage"), SKILL, "usage commitments burning fast, slow and on pace",
                  "; ".join(f"{c['id']} {txt[nm]}: {want[nm]}" for c, nm, _ in usage_plants)
                  + ". Ratios sit far from 0.8 and 1.2, so they hold whether or not November counts as a full month.",
                  checks, [c["id"] for c, _, _ in usage_plants])

    hw = {"champ_left": "champion left, green score: action", "champ_60": "champion quiet exactly 60 days: not "
          "flagged, not listed", "champ_61": "champion quiet 61 days, green: watch", "quiet_weak": "quiet champion "
          "plus late payment (a weak signal) on a green account: action", "red": "red, low seat use and usage, "
          "champion active: action", "exact60": "score exactly 60 with an active champion: yellow, not listed"}
    nt = {t: sum(r["tier"] == t for r in risk) for t in ("action", "watch")}
    key.plant(pid("atrisk"), SKILL, "accounts at risk, their band and tier",
              f"{len(risk)} accounts listed ({nt['action']} action, {nt['watch']} watch): red, or a champion who left "
              f"or has been quiet over 60 days. Planted: " + "; ".join(f"{name[v]} {hw[k]}" for k, v in hp.items())
              + ". Accounts first paying from June 2026 are not band-checked (new-account rule).",
              [table("at_risk.csv", "at_risk", "account", ["band", "tier", "health_score"])],
              [name[v] for v in hp.values()])

    for k in ("nrr_pct", "grr_pct"):
        for w in (t12, q3):
            assert not near_half(w[k], 1), (slug, k, w[k])
    rv = lambda w: {"start": w["start"], "nrr_pct": r1(w["nrr_pct"]), "grr_pct": r1(w["grr_pct"]),
                    "logos_start": w["logos_start"], "logos_churned": w["logos_churned"]}
    key.plant(pid("retention"), SKILL, "trailing 12-month and quarterly NRR and GRR",
              f"Accounts paying on 2025-10-01, followed to 2026-09-30: NRR {r1(t12['nrr_pct'])}%, GRR "
              f"{r1(t12['grr_pct'])}% on {t12['start']:,} {cur} from {t12['logos_start']} accounts, "
              f"{t12['logos_churned']} churned. 2026-Q3 alone: NRR {r1(q3['nrr_pct'])}%, GRR {r1(q3['grr_pct'])}%.",
              [{"type": "csv_values", "file": f + "retention.csv", "where": {"grain": "trailing_12m", "period": "2026-Q3"},
                "expect": rv(t12), "tol": 0.01},
               {"type": "csv_values", "file": f + "retention.csv", "where": {"grain": "quarter", "period": "2026-Q3"},
                "expect": rv(q3), "tol": 0.01},
               {"type": "json", "file": S, "path": "retention.headline.period", "op": "eq", "value": "2026-Q3"}])
