"""Contract families for cohort 3: long order forms, master agreements, amendments and replacing orders, with truth.

The model comes first. `families(world)` decides, per company, 4 to 6 contract families as plain numbers and dates (no
wording): what each paper says, how it stands to earlier paper, and what that does to ARR, invoices and notice dates.
`compose` then puts a document's terms on paper (labelled lines, tables, clauses from bench/ext_wording/clauses.json)
and remembers where every fact landed; `document_checks`, `claims_for` and `family_checks` turn that
into the key. downstream.py reads the same model.

Truth rules (arithmetic here, definitions from the wiki):
- ARR is the annual rate of the recurring lines in force on a date; one-time fees and whole-term totals are never ARR
  (metrics/arr-bridge.md). A replacing order swaps it, a part replacement swaps the named line, a concurrent order adds.
- Contract value = recurring fees over the term + one-time fees. Invoices follow the paper's own schedule, month by month
  at the rate of the month (areas/billing-collections.md: schedules, ramps and arrears come from the booked deal).
- An entire-agreement clause or a negated replacement ends nothing (failure-modes/quote-order-mismatch.md: the signed
  order is the record).
What is gated and what is only tracked: see README.md. Wording sets: even cohort index "dev", odd "held".
All amounts are whole currency units and every yearly price is a multiple of 12, so months divide exactly.
"""
import json
import re
from pathlib import Path

import common
import content
import export_docs as ed
from common import add_months, day, iso, stream, ymd
from ext import _paper as P

SKILL = "doc-extract"
FOLDER = "doc-extract-x"
CX = "{skills}/revops-contract-extract/scripts"
SEED = "cohort3-contracts-v1"
NO_CENTS = ("JPY", "KRW")
EU_MONEY = ("EUR", "CHF", "PLN", "DKK", "SEK", "NOK")
WIKI = {"mismatch": "failure-modes/quote-order-mismatch.md", "paper": "failure-modes/booked-deal-differs-from-contract.md",
        "side": "failure-modes/side-terms-outside-deal-desk.md", "arr": "metrics/arr-bridge.md",
        "billing": "areas/billing-collections.md", "renewal": "areas/renewals-expansion.md"}


# =================================================================================================== context


def cohort_index(slug):
    """Place in cohort 3; for a company outside it (test worlds), a stable number from its name."""
    roster = json.loads((Path(__file__).resolve().parents[2] / "roster.json").read_text(encoding="utf-8"))["companies"]
    slugs = [c["slug"] for c in roster if c.get("cohort") == 3]
    return slugs.index(slug) if slug in slugs else int(common.sha(slug)[:6], 16)


UNITS = {"subscription": ("seat", "seats"), "usage": ("thousand events", "thousand events"), "hybrid": ("seat", "seats"),
         "services": ("site", "sites"), "transactional": ("store", "stores"), "hardware_service": ("machine", "machines")}


def context(world):
    c = world["company"]
    idx = cohort_index(c["slug"])
    rng = stream(SEED, f"{c['slug']}/contracts/model")
    names = [p["name"] for p in world["products"] if p.get("unit") in ("year", "unit", "user")
             and not re.search(r"legacy|export|usage units", p["name"], re.I)]
    names = [P.fold(n) for n in names] or ["Core platform"]
    while len(names) < 3:
        names.append(["Core platform", "Premium support", "Analytics module"][len(names)])
    accounts = {a["id"]: a for a in world["accounts"]}
    best = {}
    for k in world["contracts"]:
        if k["annual_value"] and k["annual_value"] > 0 and k["account_id"] in accounts:
            cur = best.get(k["account_id"])
            if cur is None or k["annual_value"] > cur["annual_value"]:
                best[k["account_id"]] = k
    pool = sorted(best.values(), key=lambda k: k["id"])
    if len(pool) < 8:  # a young or project-led company: won deals, then any account, at the company's own deal size
        seen = {k["account_id"] for k in pool}
        for o in sorted(world["opportunities"], key=lambda o: (o["status"] != "won", o["id"])):
            if o["account_id"] not in seen and o["amount"]:
                seen.add(o["account_id"])
                pool.append({"account_id": o["account_id"], "annual_value": o["amount"], "currency": o["currency"]})
            if len(pool) >= 12:
                break
    people = [e["name"] for e in world["employees"]]
    return {"slug": c["slug"], "idx": idx, "set": ("dev", "held")[idx % 2], "rng": rng, "vendor": P.fold(c["name"]),
            "model": c["model"], "home": c["home_currency"], "size": c["size_band"], "products": names[:4],
            "unit": UNITS.get(c["model"], ("seat", "seats")), "accounts": accounts, "pool": pool,
            "as_of": day(c["as_of"]), "people": [P.fold(p) for p in people] or ["Dana Roe"], "world": world}


# =================================================================================================== model

LIST_PRICES = [240, 480, 720, 960, 1200, 1440, 2400, 4800, 9600, 24000, 48000, 96000]
SHAPES = {  # months per period, quantity growth per period
    "flat12": ([12], [1]), "flat24": ([24], [1]), "flat36": ([36], [1]), "ramp2": ([12, 12], [1, 1.5]),
    "first2": ([12, 12], [1, 1]), "ramp3": ([12, 12, 12], [1, 1.6, 2.5]), "price3": ([12, 12, 12], [1, 1, 1]),
    "odd": ([6, 12, 12, 6], [1, 1.5, 2, 2.4]), "mid": ([6, 6, 12], [1, 1.4, 2]), "long": ([12] * 5, [1, 1.25, 1.5, 1.8, 2.2])}
for _m in range(3, 61):  # an added order that ends with the first one; a rolling order up to the model's horizon
    SHAPES[f"co{_m}"] = ([_m], [1])
FREQ = {"monthly": 1, "quarterly": 3, "semiannual": 6, "annual": 12}


def base_price(ctx, value, cur, rng, steps=1):
    """(quantity, list price a unit a year, net price, discount %) near a first-year value."""
    k = 100 if cur in NO_CENTS else 1
    disc = rng.choice([0, 0, 5, 10, 15, 20, 25, 30])
    target = min(max(value / steps, 6000 * k), 4_000_000 * k)
    fits = [p * k for p in LIST_PRICES if 12 <= target / (p * k) <= 900] or [LIST_PRICES[0] * k]
    lst = rng.choice(fits)
    net = lst * (100 - disc) // 100
    qty = max(10, int(round(target / net / 5)) * 5)
    return qty, lst, net, disc


def periods_of(shape, start, qty, price, prices=None):
    months, growth = SHAPES[shape]
    out, at = [], start
    for i, (m, g) in enumerate(zip(months, growth)):
        end = add_months(at, m) - 1
        q = int(round(qty * g / 5)) * 5 if g != 1 else qty
        p = prices[i] if prices else price
        out.append({"label": f"Year {i + 1}" if all(x == 12 for x in months) else f"Period {i + 1}", "start": at, "end": end,
                    "months": m, "qty": q, "price": p, "annual": q * p, "fee": q * p * m // 12})
        at = end + 1
    return out


def new_order(ctx, fam, key, start, shape, value, **kw):
    """An order's commercial terms. `kw` overrides any key after the defaults are drawn."""
    rng, cur = ctx["rng"], fam["currency"]
    steps = sum(g for g in SHAPES[shape][1]) / len(SHAPES[shape][1])
    qty, lst, net, disc = base_price(ctx, value, cur, rng, steps)
    prices = None
    if shape == "price3":  # the discount shrinks every year
        ds = rng.choice([(30, 20, 10), (25, 15, 5), (40, 25, 10)])
        prices, disc = [lst * (100 - d) // 100 for d in ds], 0
    if shape == "first2":  # the discount holds for the first year only
        disc = disc or 20
        prices = [lst * (100 - disc) // 100, lst]
    periods = periods_of(shape, start, qty, net, prices)
    term = sum(p["months"] for p in periods)
    notice = rng.choice([(30, "days"), (60, "days"), (60, "days"), (90, "days"), (90, "days"), (3, "months"), (45, "business_days")])
    n = len(fam["docs"]) + 1
    o = {"key": key, "kind": "order", "number": f"OF-{ymd(start)[0]}-{100 * fam['n'] + 10 * n + ctx['idx'] % 10:04d}",
         "date": start - rng.choice([6, 9, 12, 17, 23]), "start": start, "end": periods[-1]["end"], "term": term,
         "shape": shape, "product": kw.pop("product", ctx["products"][0]), "lines": [], "periods": periods,
         "list_price": lst, "discount": disc, "one_time": 0, "one_time_name": None, "free_months": 0,
         "billing": rng.choice([("annual", "advance"), ("annual", "advance"), ("quarterly", "advance"), ("quarterly", "advance"),
                                ("semiannual", "advance"), ("monthly", "arrears"), ("upfront", "advance")]),
         "net_days": rng.choice([30, 30, 30, 45, 45, 60, 90, 90, 120]),
         "renewal": {"auto": rng.random() < 0.72, "months": 12, "notice": notice[0], "unit": notice[1]},
         "cap": None, "escalator": None, "cpi": None, "start_event": None, "usage": None, "relation": None, "changes": [], "specials": [], "distractors": []}
    pick = rng.random()
    if pick < 0.4:
        o["cap"] = rng.choice([3, 4, 5, 7, 8])
    elif pick < 0.65:
        o["escalator"] = rng.choice([3, 4, 5, 6, 7])
    elif pick < 0.75:
        o["cpi"] = rng.choice([4, 6])
    flat = len(periods) == 1 and term >= 12
    if flat and rng.random() < 0.2:
        o["free_months"] = rng.choice([2, 3])
    if flat and rng.random() < 0.12:
        o["start_event"] = rng.choice(["acceptance of the pilot results", "completion of data migration", "the go-live of the first site"])
    if ctx["model"] in ("usage", "hybrid"):
        o["usage"] = {"commitment": periods[0]["annual"], "rollover": rng.choice([None, 0, 10, 25]),
                      "overage": rng.choice([140, 175, 210, 260]) if cur in NO_CENTS else rng.choice([1.4, 1.75, 2.1, 2.6, 3.2]), "kind": rng.choice(["commitment", "drawdown"])}
    if ctx["model"] in ("services", "hardware_service") or rng.random() < 0.25:
        o["one_time"] = int(round(periods[0]["annual"] * rng.choice([0.1, 0.15, 0.25]) / 100)) * 100
        o["one_time_name"] = rng.choice(["Implementation Fee", "Installation Fee", "Onboarding Fee"])
    if fam["public"]:
        o["billing"], o["net_days"] = ("monthly", "arrears"), 45
    o.update(kw)
    return settle(o)


def settle(o):
    """Fill the sums that follow from the parts."""
    o["recurring"] = sum(p["fee"] for p in o["periods"])
    if o["free_months"]:
        o["recurring"] -= o["periods"][0]["annual"] // 12 * o["free_months"]
    o["tcv"] = o["recurring"] + o["one_time"]
    o["annuals"] = [p["annual"] for p in o["periods"]]
    return o


def split_lines(o, name, share, rng):
    """Two product lines on a flat order, the second worth about `share` of the year."""
    p = o["periods"][0]
    second_qty = max(5, int(p["qty"] * share / 5) * 5)
    o["lines"] = [{"name": o["product"], "qty": p["qty"] - second_qty, "price": p["price"]},
                  {"name": name, "qty": second_qty, "price": p["price"]}]
    for line in o["lines"]:
        line["annual"] = line["qty"] * line["price"]
    return o


def month_start(ctx, months_from_as_of):
    """First day of a month, counted from the month after the as-of date."""
    return add_months(common.month_start(ctx["as_of"]), 1 + months_from_as_of)


def pick_end(ctx, fam):
    """The first day after the family's governing term: soon, near the notice deadline, or well ahead."""
    return month_start(ctx, [1, 2, 3, 4, 6, 8, 11][(ctx["idx"] + 2 * fam["n"]) % 7])


# stories: each fills fam["docs"] in signing order


def story_amend(ctx, fam, value):
    """A master agreement, its order, and one or two amendments filed as separate papers."""
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    shape = rng.choice(["ramp3", "flat24", "odd", "flat36", "price3"])
    start = add_months(stop, -sum(SHAPES[shape][0]))
    fam["docs"].append(msa(ctx, fam, start))
    o = new_order(ctx, fam, "order", start, shape, value, net_days=rng.choice([30, 45]))
    o["renewal"] = {"auto": True, "months": 12, "notice": 60, "unit": "days"}
    o["start_event"] = None
    fam["docs"].append(o)
    menu = [("net_days", rng.choice([90, 120])), ("notice", (rng.choice([90, 30]), "days")), ("cap", rng.choice([2, 6, 9])),
            ("auto", False), ("add", None), ("extend", 12)]
    rng.shuffle(menu)
    take = [m for m in menu if not (m[0] == "cap" and o["cap"] == m[1])][:rng.choice([2, 3, 3])]
    if len({"auto", "notice"} & {m[0] for m in take}) == 2:  # a notice to stop a renewal that no longer happens
        take = [m for m in take if m[0] != "notice"]
    turn = ctx["idx"] // 2 % 3  # both wording sets meet each variation
    field = {"net_days": "payment_terms", "notice": "notice_period", "cap": "price_uplift_cap", "auto": "auto_renewal"}
    main = next((m for m in take if m[0] in field), None)
    if not main:
        main = take[0] = ("net_days", rng.choice([90, 120]))
    if main[0] == "cap" and not o["cap"]:  # a change needs an old value
        o["cap"], o["escalator"], o["cpi"] = (5 if main[1] != 5 else 4), None, None
    fam["plain"] = [field[main[0]]]  # this change is stated plainly in both papers, so it can be graded strictly
    take.sort(key=lambda m: m is not main)
    n_amd = 2 if turn == 2 or len(take) == 3 and rng.random() < 0.6 else 1
    for i in range(n_amd):
        changes = take if n_amd == 1 else (take[:2] if i == 0 else take[2:])
        if i and turn == 2 and main[0] in ("net_days", "cap", "notice"):  # the same term changes again: the later paper counts
            again = {"net_days": 60, "cap": (main[1] or 0) + 1 if main[0] == "cap" else None, "notice": (45, "days")}[main[0]]
            changes = [(main[0], again), *(m for m in changes if m[0] != "extend")]
        if i and not changes:
            changes = [("net_days", 60)]
        eff = add_months(start, 7 + 6 * i)
        a = {"key": f"amd{i + 1}", "kind": "amendment", "number": f"Amendment No. {i + 1}", "date": eff - rng.choice([5, 8, 14]),
             "start": eff, "relation": {"slot": "amends", "prev": "order"}, "changes": [], "specials": [], "distractors": []}
        for what, val in changes:
            if what == "add":
                last = next(p for p in o["periods"] if p["start"] <= eff <= p["end"])
                qty = max(5, int(last["qty"] * rng.choice([0.2, 0.35]) / 5) * 5)
                end = o["end"]
                months = months_between(eff, end)
                a["add"] = {"qty": qty, "price": last["price"], "annual": qty * last["price"], "start": eff, "end": end,
                            "fee": qty * last["price"] * months // 12, "months": months}
                val = a["add"]["annual"]
            elif what == "extend":
                val = {"months": o["term"] + val, "end": add_months(o["end"] + 1, val) - 1}
            a["changes"].append({"what": what, "value": val})
        fam["docs"].append(a)
    if turn < 2:  # a paper in the same folder that changes nothing: one the customer never signed, or another customer's
        touched = {m[0] for m in take}
        what, val = next(x for x in (("net_days", 75), ("cap", 10), ("notice", (120, "days")), ("auto", False)) if x[0] not in touched)
        eff = add_months(start, 20)
        x = {"key": "draft" if turn == 0 else "other", "kind": "amendment", "number": f"Amendment No. {n_amd + 1}", "date": eff - 9, "start": eff,
             "relation": {"slot": "amends", "prev": "order"}, "changes": [{"what": what, "value": val}], "specials": [], "distractors": []}
        x.update({"void": "unsigned"} if turn == 0 else {"void": "other customer", "customer": fam["other"],
                                                         "prev_number": f"OF-{ymd(start)[0]}-{9000 + 10 * fam['n'] + ctx['idx'] % 10}"})
        fam["docs"].append(x)


def story_replace(ctx, fam, value):
    """Early upgrade: the second order ends the first one part way and takes its place."""
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    shape = rng.choice(["flat24", "ramp2", "first2", "mid", "ramp3"])
    start = add_months(stop, -sum(SHAPES[shape][0]))
    if start > ctx["as_of"] - 60:
        start = add_months(start, -12)
    gone = rng.choice([9, 12, 15, 18])
    first = bill_up_to(new_order(ctx, fam, "order1", add_months(start, -gone), rng.choice(["flat36", "ramp3"]), value * 0.7), gone)
    fam["docs"].append(first)
    fam["docs"].append(new_order(ctx, fam, "order2", start, shape, value * 1.2, product=first["product"],
                                 relation={"slot": "replaces_whole", "prev": "order1"}))


def story_partial(ctx, fam, value):
    """One line of a two-line order moves to a new order; the other line runs on."""
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    start = add_months(stop, -24)
    first = bill_up_to(new_order(ctx, fam, "order1", add_months(start, -6), "flat36", value), 6)
    first["free_months"] = 0
    split_lines(settle(first), ctx["products"][1], rng.choice([0.3, 0.4]), rng)
    fam["docs"].append(first)
    second = new_order(ctx, fam, "order2", start, rng.choice(["flat24", "ramp2"]), value * 0.5, product=ctx["products"][1],
                       relation={"slot": "replaces_part", "prev": "order1", "items": ctx["products"][1]})
    fam["docs"].append(second)


def story_concurrent(ctx, fam, value):
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    start = add_months(stop, -24)
    if rng.random() < 0.5:
        fam["docs"].append(msa(ctx, fam, start))
    fam["docs"].append(new_order(ctx, fam, "order1", start, rng.choice(["flat24", "ramp2", "mid"]), value))
    later = add_months(start, rng.choice([6, 9, 12]))
    shape = rng.choice([f"co{months_between(later, stop - 1)}", "flat12", "flat24", "ramp2"])
    fam["docs"].append(new_order(ctx, fam, "order2", later, shape, value * 0.4,
                                 product=ctx["products"][2], relation={"slot": "concurrent", "prev": "order1"}))


def story_renew(ctx, fam, value):
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    start = add_months(stop, -12)
    first = new_order(ctx, fam, "order1", add_months(start, -24), rng.choice(["flat24", "ramp2"]), value)
    last = first["periods"][-1]
    pct = first["escalator"] or rng.choice([3, 5, 6])
    price = int(round(last["price"] * (1 + pct / 100) / 12)) * 12
    fam["docs"].append(first)
    r = new_order(ctx, fam, "renewal", start, "flat12", value, product=first["product"],
                  relation={"slot": "renews_prior", "prev": "order1"})
    r.update(kind="renewal", list_price=first["list_price"], discount=0, one_time=0, one_time_name=None,
             periods=periods_of("flat12", start, last["qty"], price), free_months=0, start_event=None, usage=r["usage"] and {**r["usage"], "commitment": last["qty"] * price})
    fam["docs"].append(settle(r))


def story_lookalike(ctx, fam, value):
    """The second order talks about the first one, and changes nothing in it."""
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    start = add_months(stop, -24)
    fam["docs"].append(new_order(ctx, fam, "order1", start, rng.choice(["flat24", "ramp2"]), value))
    slot = ["negated_replacement", "entire_agreement", "precedence_order"][(ctx["idx"] // 2) % 3]
    fam["docs"].append(new_order(ctx, fam, "order2", add_months(start, rng.choice([5, 8, 14])), rng.choice(["flat12", "flat24"]),
                                 value * 0.5, product=ctx["products"][2],
                                 relation={"slot": slot, "prev": "order1"}))


def story_sow(ctx, fam, value):
    """A recurring service order and a fixed-price statement of work billed on milestones."""
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    start = add_months(stop, -24)
    fam["docs"].append(new_order(ctx, fam, "order1", start, "flat24", value * 0.5))
    fee = int(round(min(max(value, 12000), 3_000_000 * (100 if fam["currency"] in NO_CENTS else 1)) / 1000)) * 1000
    shares = rng.choice([(30, 40, 30), (40, 40, 20), (25, 50, 25)])
    at = add_months(start, 2)
    fam["docs"].append({"key": "sow", "kind": "sow", "number": f"SOW-{ymd(at)[0]}-{100 * fam['n'] + ctx['idx'] % 10:03d}", "date": at - 10,
                        "start": at, "end": add_months(at, 9) - 1, "term": None, "product": ctx["products"][0], "fee": fee,
                        "tcv": fee, "recurring": 0, "one_time": fee, "annuals": [], "periods": [], "milestones": [
                            {"name": n, "pct": s, "amount": fee * s // 100, "due": add_months(at, m) - 1}
                            for n, s, m in zip(("Signature of this order", "Delivery", "Final acceptance"), shares, (1, 6, 9))],
                        "split": rng.choice([None, None, (40, 60), (50, 50)]), "net_days": rng.choice([30, 45, 90]), "relation": {"slot": "concurrent", "prev": "order1"},
                        "changes": [], "specials": [], "distractors": []})


def msa(ctx, fam, start):
    signed = start - ctx["rng"].choice([20, 33])
    return {"key": "msa", "kind": "msa", "number": f"MSA-{ymd(start)[0]}-{fam['n']:02d}{ctx['idx'] % 10}", "date": signed, "start": signed, "net_days": None, "relation": None, "changes": [], "specials": [], "distractors": []}


def calm(**kw):
    """Overrides for an order with one plain recurring fee and nothing else that moves it."""
    return {"free_months": 0, "start_event": None, "usage": None, "one_time": 0, "one_time_name": None, **kw}


def change_paper(fam, key, number, eff, slot, changes, rng):
    return {"key": key, "kind": "amendment", "number": number, "date": eff - rng.choice([5, 8, 14]), "start": eff,
            "relation": {"slot": slot, "prev": "order"}, "changes": changes, "specials": [], "distractors": []}


def story_evergreen(ctx, fam, value):
    """Month to month: a monthly fee, no end date and no total. The model runs it to a horizon past the as-of date."""
    rng = ctx["rng"]
    months = rng.choice([7, 11, 16, 20])
    o = new_order(ctx, fam, "order1", month_start(ctx, -months), f"co{months + 24}", value * 0.4,
                  **calm(billing=("monthly", "arrears"), discount=0, cap=None, escalator=None, cpi=None, evergreen=True))
    o["tcv"] = o["recurring"] = o["annuals"][0]  # what a quote for it shows: one year of the monthly fee
    fam["docs"].append(o)


def story_commission(ctx, fam, value):
    """A fixed platform fee and a rate that falls as monthly volume grows: a commission, or a price per unit."""
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    o = new_order(ctx, fam, "order1", add_months(stop, -24), "flat24", value * 0.5, **calm(billing=("quarterly", "advance")))
    k = 100 if fam["currency"] in NO_CENTS else 1
    first = rng.choice([20000, 50000, 100000])
    share = ctx["model"] == "transactional"
    o["tiers"] = {"kind": "share" if share else "unit", "tops": [first, first * rng.choice([3, 4])],
                  "rates": rng.choice([(9, 7, 5.5), (12, 9, 6.5), (8.5, 6, 4)]) if share else
                  [x * k for x in rng.choice([(0.24, 0.19, 0.13), (0.36, 0.28, 0.21)])],
                  "monthly": [int(o["annuals"][0] * rng.uniform(0.02, 0.06)) for _ in range(24)]}
    if share:
        o["tiers"]["tops"] = [t * k for t in o["tiers"]["tops"]]
    fam["docs"].append(o)


def story_novation(ctx, fam, value):
    """The order passes to a new customer part way: same terms and fees, another name on the invoices."""
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    start = add_months(stop, -36)
    fam["docs"].append(new_order(ctx, fam, "order", start, rng.choice(["flat36", "ramp3"]), value, **calm(billing=rng.choice([("annual", "advance"), ("quarterly", "advance")]))))
    taken = add_months(start, rng.choice([12, 24]))
    fam["new_party"], fam["moved_on"] = fam.pop("other"), taken
    fam["docs"].append(change_paper(fam, "novation", "Novation Agreement", taken, "assignment_novation", [{"what": "party", "value": fam["new_party"]}], rng))


def story_reprice(ctx, fam, value):
    """New prices for the same order: products, quantity and end date stay, so ARR moves and no order is swapped."""
    rng = ctx["rng"]
    stop = pick_end(ctx, fam)
    start = add_months(stop, -36)
    o = new_order(ctx, fam, "order", start, "flat36", value, **calm(billing=rng.choice([("annual", "advance"), ("quarterly", "advance"), ("semiannual", "advance")])))
    fam["docs"].append(o)
    fam["plain"] = ["arr"]
    p = o["periods"][0]
    lower = ctx["idx"] // 2 % 4 > 0  # most new prices are cuts: an old price billed on is then too much
    price = int(round(p["price"] * rng.choice([0.8, 0.88] if lower else [1.1, 1.18]) / 12)) * 12
    fam["docs"].append(change_paper(fam, "reprice", f"{o['number']}-P1", add_months(start, 12 if lower else rng.choice([12, 24])), "partial_supersede_pricing_only",
                                    [{"what": "price", "value": {"qty": p["qty"], "price": price, "annual": p["qty"] * price}}], rng))


STORIES = {"evergreen": story_evergreen, "commission": story_commission, "novation": story_novation, "reprice": story_reprice,
           "amend": story_amend, "replace": story_replace, "partial": story_partial, "concurrent": story_concurrent,
           "renew": story_renew, "lookalike": story_lookalike, "sow": story_sow}


def stories_for(ctx):
    """Amendments and a replacing order for every company; the rest rotate, so each story has many companies."""
    old = ["partial", "concurrent", "renew", "lookalike"]
    new = ["evergreen", "novation", "reprice"]
    k = {"micro": 2, "small": 2, "mid": 3, "large": 3, "mega": 4}.get(ctx["size"], 3)
    half = ctx["idx"] // 2  # both wording sets meet every story
    old = old[half % 4:] + old[:half % 4]
    new = new[half % 3:] + new[:half % 3]
    if ctx["model"] in ("transactional", "usage", "hybrid") and half % 5 < 3:  # rate tiers belong to these companies
        new.insert(0, "commission")
    n_new = k // 2 if k % 2 == 0 else k // 2 + half % 2
    chosen = new[:n_new] + old[:k - n_new]
    if ctx["model"] in ("services", "hardware_service"):
        chosen = [*chosen[:k - 1], "sow"] if k > 2 else [*chosen, "sow"]
    return ["amend", "replace", *chosen][:6]


def families(world):
    """The company's contract families as numbers and dates, special terms included."""
    ctx = context(world)
    rng = ctx["rng"]
    stories = stories_for(ctx)
    if len(ctx["pool"]) < len(stories):
        raise ValueError(f"{ctx['slug']}: {len(ctx['pool'])} accounts for {len(stories)} families")
    picks = rng.sample(ctx["pool"], len(stories))
    out = []
    for n, (story, k) in enumerate(zip(stories, picks), start=1):
        a = ctx["accounts"][k["account_id"]]
        fam = {"id": f"FAM{n:02d}", "n": n, "story": story, "account_id": a["id"], "account": P.fold(a["name"]), "currency": k["currency"],
               "country": a.get("country"), "public": bool(re.search(r"public|government|municipal", a.get("industry") or "", re.I)),
               "docs": [], "plain": []}
        others = sorted(P.fold(x["name"]) for x in ctx["accounts"].values() if x["id"] not in {p["account_id"] for p in picks})
        fam["other"] = others[(7 * ctx["idx"] + 3 * n) % len(others)] if others else f"{fam['account']} Services"
        STORIES[story](ctx, fam, k["annual_value"])
        for d in fam["docs"]:
            d["signers"] = (rng.choice(ctx["people"]), " ".join(common.person(rng)))
        add_specials(ctx, fam)
        fam["segments"] = segments(fam)
        fam["arr"] = arr_timeline(fam)
        fam["effective"] = effective_terms(fam)
        out.append(fam)
    return ctx, out


# ------------------------------------------------------------------------------------- what the family adds up to


def bill_up_to(order, months):
    """An order that a later paper cuts short bills in periods that end on that day: no invoice runs past it unknowingly."""
    if order["billing"][0] == "upfront" or months % FREQ[order["billing"][0]]:
        order["billing"] = ("quarterly", "advance")
    return order


def months_between(start, end):
    y1, m1, _ = ymd(start)
    y2, m2, _ = ymd(end + 1)
    return (y2 - y1) * 12 + m2 - m1


def live(fam):
    """The papers that count: not the unsigned one, and not the one that belongs to another customer."""
    return [d for d in fam["docs"] if not d.get("void")]


def order_docs(fam):
    return [d for d in fam["docs"] if d["kind"] in ("order", "renewal")]


def segments(fam):
    """Stretches of one recurring line at one yearly rate, after replacements and amendments."""
    out = []
    for d in order_docs(fam):
        if d["lines"]:
            out += [{"doc": d["key"], "line": ln["name"], "start": d["start"], "end": d["end"], "annual": ln["annual"]} for ln in d["lines"]]
        else:
            out += [{"doc": d["key"], "line": d["product"], "start": p["start"], "end": p["end"], "annual": p["annual"]} for p in d["periods"]]
    for d in live(fam):
        rel = d.get("relation") or {}
        if rel.get("slot") in ("replaces_whole", "replaces_part"):
            keep = []
            for s in out:
                hit = s["doc"] == rel["prev"] and (rel["slot"] == "replaces_whole" or s["line"] == rel["items"])
                if hit and s["end"] >= d["start"]:
                    if s["start"] >= d["start"]:
                        continue
                    s = {**s, "end": d["start"] - 1}
                keep.append(s)
            out = keep
        for ch in d["changes"]:
            if ch["what"] == "extend":
                last = max(s["end"] for s in out if s["doc"] == rel["prev"])
                out = [{**s, "end": ch["value"]["end"]} if s["doc"] == rel["prev"] and s["end"] == last else s for s in out]
            elif ch["what"] == "price":  # the same line at a new rate from that day
                out = [x for s in out for x in ([{**s, "end": d["start"] - 1}, {**s, "start": d["start"], "annual": ch["value"]["annual"]}]
                                                if s["doc"] == rel["prev"] and s["start"] < d["start"] <= s["end"] else [s])]
        if d.get("add"):
            a = d["add"]
            end = max(s["end"] for s in out if s["doc"] == rel["prev"])  # added seats end with the order they join
            out.append({"doc": d["key"], "line": "added", "start": a["start"], "end": end, "annual": a["annual"]})
    last = max([s["end"] for s in out if s["doc"] == "order"], default=None)
    return [{**s, "end": last} if s["line"] == "added" else s for s in out]


def arr_at(segs, dn):
    return sum(s["annual"] for s in segs if s["start"] <= dn <= s["end"])


def arr_timeline(fam):
    """[(date, ARR from that day)], one entry per change; the last one is the day after everything ends."""
    segs = fam["segments"]
    out = []
    for dn in sorted({s["start"] for s in segs} | {s["end"] + 1 for s in segs}):
        arr = arr_at(segs, dn)
        if not out or out[-1][1] != arr:
            out.append((dn, arr))
    if out and any(d.get("evergreen") for d in fam.get("docs", ())):
        out.pop()  # a rolling order has no end in sight: the model's horizon is not one
    return out


def effective_terms(fam):
    """Terms per order after its amendments: {order key: {net_days, renewal, cap, escalator, end, term}}."""
    out = {}
    for d in order_docs(fam):
        t = {k: d[k] for k in ("net_days", "cap", "escalator", "start", "end", "term", "billing")}
        t["renewal"] = dict(d["renewal"])
        t["replaced_on"] = None
        t["evergreen"] = bool(d.get("evergreen"))
        out[d["key"]] = t
    for d in live(fam):
        rel = d.get("relation") or {}
        if rel.get("slot") == "replaces_whole":
            out[rel["prev"]]["replaced_on"] = d["start"]
        for ch in d["changes"]:
            t, v = out[rel["prev"]], ch["value"]
            if ch["what"] == "net_days":
                t["net_days"] = v
            elif ch["what"] == "notice":
                t["renewal"].update(notice=v[0], unit=v[1])
            elif ch["what"] == "cap":
                t["cap"], t["escalator"] = v, None
            elif ch["what"] == "auto":
                t["renewal"]["auto"] = v
            elif ch["what"] == "extend":
                t["end"], t["term"] = v["end"], v["months"]
    for t in out.values():
        t["notice_deadline"] = notice_deadline(t)
    return out


def notice_deadline(t):
    """Last day to stop the renewal: the renewal date (day after the end) less the notice; none for business days."""
    r = t["renewal"]
    if not r["auto"] or t["replaced_on"] or t.get("evergreen") or r["unit"] == "business_days":
        return None
    return add_months(t["end"] + 1, -r["notice"]) if r["unit"] == "months" else t["end"] + 1 - r["notice"]


def invoice_schedule(order, segs, upto=None):
    """Invoices for one order's recurring fees: [{"start","end","date","due","amount"}], at each month's own rate."""
    freq, timing = order["billing"]
    mine = [s for s in segs if s["doc"] == order["key"]]
    if not mine:
        return []
    stop = max(s["end"] for s in mine)
    step = order["term"] if freq == "upfront" else FREQ[freq]
    out, at, free = [], order["start"], order["free_months"]
    n = 0
    while at <= stop:
        end = min(add_months(order["start"], (n + 1) * step) - 1, stop)
        amount, m = 0, at
        while m <= end:
            if free:
                free -= 1
            else:
                amount += arr_at(mine, m) // 12
            m = add_months(m, 1)
        date = at if timing == "advance" else end + 1
        if amount and (upto is None or date <= upto):
            out.append({"start": at, "end": end, "date": date, "due": date + order["net_days"], "amount": amount})
        at, n = end + 1, n + 1
    return out


def order_invoices(fam, d, segs=None, upto=None):
    """Every invoice for an order: its own schedule, and one for each lot of seats an amendment adds (billed from its start)."""
    segs = fam["segments"] if segs is None else segs
    net = fam["effective"][d["key"]]["net_days"]
    out = invoice_schedule({**d, "net_days": net}, segs, upto)
    for a in fam["docs"]:
        if a.get("add") and a["relation"]["prev"] == d["key"]:
            for s in (s for s in segs if s["doc"] == a["key"]):
                out += invoice_schedule({**d, "key": a["key"], "start": s["start"], "term": months_between(s["start"], s["end"]), "free_months": 0,
                                         "net_days": net}, [s], upto)
    return sorted(out, key=lambda v: (v["date"], v["start"], -v["amount"]))


# ------------------------------------------------------------------------------------------------- special terms

REGIONS = ["the European Union", "Germany", "Australia", "Canada", "the United Kingdom", "Japan"]
FEATURES = ["single sign-on for field teams", "the offline mode", "the audit log export", "the carbon report", "the supplier portal"]
METRICS = ["an average handling time below six minutes", "a net promoter score above 45", "a fall in invoice disputes by one third"]


def special_values(ctx, fam, d):
    """slot -> values, for the slots that can sit on this paper. Numbers differ from the paper's real terms."""
    rng = ctx["rng"]
    annual = (d.get("annuals") or [0])[0] or d.get("fee") or 60000
    k = 100 if fam["currency"] in NO_CENTS else 1
    unit = 100 * k

    def part(*shares):
        return max(unit, int(round(annual * rng.choice(shares) / unit)) * unit) + 50 * k

    start = d["start"]
    later = add_months(start, rng.choice([4, 5, 7, 8, 10])) + 14
    real = {d.get("cap"), d.get("escalator"), d.get("discount")}
    pct = [p for p in (2, 8, 10, 12, 15, 18, 20, 25) if p not in real]
    out = {"termination_convenience": {"days": rng.choice([75, 120, 180])},
           "termination_convenience_with_fee": {"days": rng.choice([75, 120]), "pct": rng.choice([35, 50])},
           "non_appropriation": {}, "opt_out_window": {"date": later}, "pilot_then_convert": {"days": rng.choice([21, 75])},
           "acceptance": {"days": rng.choice([10, 15, 20])}, "go_live_fees": {}, "refund_prorata": {},
           "service_credits": {"pct": rng.choice([11, 13]), "uptime": rng.choice(["99.9", "99.5", "99.95"])},
           "liquidated_damages": {"amount": part(0.005, 0.01)},
           "delivery_promise": {"feature": rng.choice(FEATURES), "date": later}, "future_functionality": {},
           "swap_rights": {"pct": rng.choice(pct)}, "reduction_right": {"pct": rng.choice(pct)}, "affiliates_use": {},
           "change_of_control": {}, "exclusivity": {"region": rng.choice(REGIONS)}, "escrow": {},
           "data_residency": {"region": rng.choice(REGIONS)}, "side_letter_reference": {}, "holdback": {"pct": rng.choice(pct)},
           "success_fee": {"amount": part(0.05, 0.08), "metric": rng.choice(METRICS)}, "customer_paper_precedence": {},
           "divestiture_transition": {"months": rng.choice([9, 15])}, "benchmarking": {"pct": rng.choice(pct)},
           "credit_concession": {"amount": part(0.02, 0.04)}, "most_favoured_customer": {},
           "price_lock": {"months": rng.choice([18, 30, 42])}, "reference_customer_discount": {"pct": rng.choice(pct)},
           "rebate": {"pct": rng.choice(pct), "threshold": part(1.5, 2)}, "early_renewal_option": {"pct": rng.choice(pct)},
           "holdover": {"pct": rng.choice([115, 125, 150])}, "late_fee": {"pct": "1.5"}, "po_required": {}, "e_invoicing_portal": {},
           "withhold_disputed": {"days": rng.choice([14, 20])}, "consolidated_invoicing": {},
           "early_payment_discount": {"pct": 2, "days": 10}, "foreign_currency_fx": {"ccy": "GBP" if fam["currency"] != "GBP" else "USD"}}
    if d.get("usage"):
        out.update({"true_up_quarterly": {"unit": ctx["unit"][1]}, "true_forward": {},
                    "auto_tier_upgrade": {"pct": 120, "next_tier": "Premier"},
                    "minimum_shortfall": {"amount": part(0.5, 0.6)}})
    if d.get("periods") and d["shape"].startswith("flat") and not d["discount"]:
        q = d["periods"][0]["qty"]
        out["volume_discount_tiers"] = {"t1_qty": f"{q * 2:,}", "t1_pct": 6, "t2_qty": f"{q * 4:,}", "t2_pct": 14}
    if d.get("evergreen"):
        for s in ("termination_convenience", "termination_convenience_with_fee", "opt_out_window", "pilot_then_convert", "early_renewal_option", "holdover",
                  "price_lock", "credit_concession"):
            out.pop(s)
    if d.get("tiers"):
        for s in ("volume_discount_tiers", "auto_tier_upgrade"):
            out.pop(s, None)
    if len(d.get("periods") or []) > 1:
        out["ramp_waiver"] = {"condition": "the customer closes more than a quarter of its sites"}
    return out


BY_MODEL = {
    "subscription": ["price_lock", "termination_convenience_with_fee", "swap_rights", "service_credits", "delivery_promise"],
    "usage": ["true_up_quarterly", "auto_tier_upgrade", "minimum_shortfall", "true_forward", "credit_concession"],
    "hybrid": ["true_up_quarterly", "swap_rights", "auto_tier_upgrade", "reduction_right"],
    "services": ["holdback", "success_fee", "acceptance", "refund_prorata", "liquidated_damages"],
    "transactional": ["rebate", "exclusivity", "benchmarking", "most_favoured_customer"],
    "hardware_service": ["acceptance", "liquidated_damages", "go_live_fees", "holdback", "service_credits"]}
CLASH = [{"termination_convenience", "termination_convenience_with_fee", "non_appropriation", "opt_out_window"},
         {"pilot_then_convert", "go_live_fees"}, {"delivery_promise", "future_functionality"},
         {"true_up_quarterly", "true_forward"}, {"swap_rights", "reduction_right"}]


def add_specials(ctx, fam):
    """4 to 12 special terms on an order or statement of work, up to 2 on an amendment, 3 on a master agreement."""
    rng = ctx["rng"]
    for d in fam["docs"]:
        values = special_values(ctx, fam, d)
        n = {"amendment": rng.choice([0, 1, 2]), "msa": 3}.get(d["kind"]) if d["kind"] in ("amendment", "msa") else rng.randint(4, 12)
        if d["kind"] == "msa":
            values = {s: values[s] for s in ("escrow", "affiliates_use", "change_of_control", "late_fee", "withhold_disputed", "e_invoicing_portal",
                                             "data_residency", "benchmarking", "customer_paper_precedence", "divestiture_transition")}
        values = {k: v for k, v in values.items() if not set(TOUCHES.get(k, ())) & set(fam["plain"])}  # these fields must stay gradable
        first = [s for s in BY_MODEL.get(ctx["model"], []) if s in values]
        if fam["public"] and d["kind"] != "msa":
            first = ["non_appropriation", "e_invoicing_portal", "po_required"]
        rest = [s for s in sorted(values) if s not in first]
        rng.shuffle(rest)
        chosen = []
        for s in (*first[:3], *rest):
            if len(chosen) == n:
                break
            if not any(s in c and c & set(chosen) for c in CLASH):
                chosen.append(s)
        d["specials"] = [{"slot": s, "vals": values[s]} for s in chosen]


# =================================================================================================== paper


def money(amount, cur, european=False, paper="pdf"):
    if cur in NO_CENTS:
        return f"{cur} {amount:,}"
    whole = f"{amount:,.2f}"
    if european and cur in EU_MONEY:
        swap = {",": "'" if cur == "CHF" else ".", ".": "." if cur == "CHF" else ","}
        return f"{cur} " + "".join(swap.get(ch, ch) for ch in whole)
    return f"{content.SYMBOL[cur]}{whole}" if cur in content.SYMBOL else f"{cur} {whole}"


def numeric_date(dn, style):
    y, m, d = ymd(dn)
    return f"{d:02d}/{m:02d}/{y}" if style == "dmy" else f"{m:02d}/{d:02d}/{y}"


BILLING_VALUE = {"monthly": r"^month", "quarterly": r"^quarter", "semiannual": r"^(semi|twice|half|every six)", "annual": r"^(annual|year)",
                 "upfront": r"^(up.?front|in full)", "milestones": r"milestone"}
BILLING_LABEL = {("annual", "advance"): "Annually in advance", ("quarterly", "advance"): "Quarterly in advance",
                 ("monthly", "arrears"): "Monthly in arrears", ("semiannual", "advance"): "Semi-annually in advance",
                 ("upfront", "advance"): "Upfront for the full term"}
BILLING_SLOT = {("annual", "advance"): "bill_annual_advance", ("quarterly", "advance"): "bill_quarterly_advance",
                ("monthly", "arrears"): "bill_monthly_arrears", ("semiannual", "advance"): "bill_semiannual", ("upfront", "advance"): "bill_upfront_full"}
RELATION_KIND = {"replaces_whole": ["replaces_earlier_paper"], "replaces_part": ["replaces_part"], "concurrent": ["runs_alongside"],
                 "amends": ["amends_earlier_paper"], "negated_replacement": ["runs_alongside"],
                 "partial_supersede_pricing_only": ["replaces_part"],  # the price list is swapped out, the rest stands (SKILL.md step 6, owner's ruling)
                 "entire_agreement": ["entire_agreement"], "precedence_order": ["order_of_precedence"]}
FIELDS = ["customer_name", "order_date", "start_date", "end_date", "renewal_date", "term_length", "list_price", "net_price", "discount", "arr",
          "monthly_fee", "total_contract_value", "payment_terms", "billing_frequency", "auto_renewal", "notice_period", "price_uplift_cap",
          "price_escalator", "usage_commitment", "overage_rate", "unused_commitment_rollover", "free_months"]
# a special term that could fairly be read as this field: the field is then not graded on that paper
TOUCHES = {"volume_discount_tiers": ["discount"], "reference_customer_discount": ["discount"], "rebate": ["discount"], "early_renewal_option": ["discount", "price_uplift_cap"],
           "price_lock": ["price_uplift_cap"], "holdover": ["price_uplift_cap"], "minimum_shortfall": ["usage_commitment"],
           "credit_concession": ["free_months"], "pilot_then_convert": ["start_date", "free_months"], "go_live_fees": ["start_date"],
           "cpi_increase": ["price_uplift_cap", "price_escalator"], "true_forward": ["billing_frequency"],
           "true_up_quarterly": ["billing_frequency"], "early_payment_discount": [], "consolidated_invoicing": ["billing_frequency"],
           "divestiture_transition": [], "co_termination": ["end_date"], "success_fee": [], "non_appropriation": [],
           "bill_split_signature": ["billing_frequency"], "bill_usage_arrears": []}


# The wording file names the parties in many ways; every paper says once who each name means.
VENDOR_NAMES = ["Vendor", "Provider", "Supplier", "Licensor", "Lessor", "Contractor", "Consultant", "Manufacturer", "Operator", "Integrator",
                "Publisher", "Agency", "we"]
CUSTOMER_NAMES = ["Customer", "Client", "Buyer", "Purchaser", "Licensee", "Subscriber", "Hirer", "Authority", "Merchant", "Reseller", "Distributor",
                  "Developer", "Seller", "Brand", "Trust", "District", "Commissioner", "you"]


def party_names(blocks, clauses, vendor, customer):
    """One paragraph that defines every party name the paper uses."""
    text = " ".join(b["text"] for b in blocks)
    sides = [VENDOR_NAMES, CUSTOMER_NAMES]
    if any("Agency" in c["text"] for c in clauses if c["slot"] == "non_appropriation"):  # there it is the public body that buys
        sides = [[n for n in VENDOR_NAMES if n != "Agency"], CUSTOMER_NAMES + ["Agency"]]
    said = []
    for names, party in zip(sides, (vendor, customer)):
        used = [f'"{n}"' for n in names if re.search(rf"\b{n}\b", text)]
        if len(used) > 1:
            said.append(f"{', '.join(used[:-1])} and {used[-1]} all mean {party}")
    return f"In this document, {'; '.join(said)}." if said else None


class Paper:
    """One document being written: blocks by section, and every fact with the block it sits in."""

    def __init__(self, ctx, fam, d, wording, seq):
        self.ctx, self.fam, self.d, self.w = ctx, fam, d, wording
        self.id = f"{fam['id']}-{d['key']}"
        self.rng = stream(SEED, f"{ctx['slug']}/contracts/paper/{self.id}")
        rng = self.rng
        self.customer = d.get("customer", fam["account"])
        self.cur = fam["currency"]
        self.european = self.cur in EU_MONEY and rng.random() < 0.45
        home_us = ctx["home"] in ("USD", "CAD", "MXN")
        self.long = "long_us" if home_us else "long_eu"
        self.numeric = None if rng.random() < 0.7 else ("mdy" if home_us else "dmy")
        self.fmt = self.pick_format(seq)
        self.style_n = rng.randrange(2)
        self.facts, self.clauses, self.relations, self.neutral = [], [], [], set()
        self.allowed, self.distract, self.redlines, self.sections, self.n = {}, [], [], {}, 0

    def pick_format(self, seq):
        kind = self.d["kind"]
        if kind == "msa":
            return ("pdf", "pdf", "docx")[(self.ctx["idx"] + self.fam["n"]) % 3]
        return ("pdf", "docx", "pdf", "html", "pdf", "md", "docx", "pdf", "txt")[(seq + self.ctx["idx"]) % 9]

    def style(self):
        """Alternating, so that both styles meet every kind of term over the companies."""
        self.style_n += 1
        return ("plain", "unusual")[self.style_n % 2]

    def set_style(self, field):
        """Plain for a term the family's key grades strictly in both papers, else the next style in turn."""
        return "plain" if field in self.fam["plain"] else None

    def m(self, amount):
        return money(amount, self.cur, self.european)

    def date(self, dn, long=False):
        return content.long_date(dn, self.long) if long or not self.numeric else numeric_date(dn, self.numeric)

    def bid(self):
        self.n += 1
        return f"b{self.n}"

    def put(self, place, block):
        self.sections.setdefault(place, []).append(block)
        return block["id"]

    def says(self, field, value):
        self.allowed.setdefault(field, []).append(value)

    def label(self, place, name, shown, field=None, value=None, known=True):
        """A labelled line. known=False: a label the skill's schema does not list (read as unusual wording)."""
        block = P.label(name, shown, self.bid())
        self.put(place, block)
        if field:
            self.says(field, value)
            self.facts.append({"field": field, "value": value, "mode": "label", "style": "plain" if known else "unusual",
                               "block": block["id"], "quote": ed.pdf_text(block["text"], name) if self.fmt == "pdf" else block["text"], "slot": None})

    def clause(self, place, slot, vals, facts=(), style=None, special=False, redline="none", nth=None):
        """A clause from the wording file; facts = [(field, value)] it states."""
        shown = {k: (self.date(v, long=True) if k in ("date", "start", "end", "expiry") and isinstance(v, int) else
                     self.m(v) if k in ("amount", "y1", "y2", "y3", "threshold") and isinstance(v, int) else v) for k, v in vals.items()}
        c = self.w.fill(slot, self.ctx["set"], style or self.style(), self.rng, shown)
        if self.fmt == "pdf":
            c["sentences"] = [ed.pdf_text(s, slot) for s in c["sentences"]]
        block = P.para(c["text"], self.bid(), redline=redline)
        self.put(place, block)
        entry = {**c, "block": block["id"], "special": special, "place": place, "vals": vals, "facts": [f for f, _ in facts]}
        self.clauses.append(entry)
        for field, value in facts:
            self.says(field, value)
            self.facts.append({"field": field, "value": value, "mode": "clause", "style": c["style"], "block": block["id"], "quote": self.quote_for(field, c, shown),
                               "slot": slot, "sentences": c["sentences"]})
        self.neutral |= set(TOUCHES.get(slot, ()))
        return entry

    def quote_for(self, field, c, shown):
        """The sentence (or line) of a clause that states this field."""
        carrying = [c["sentences"][i] for i in c["carrying"]] or c["sentences"]
        if field == "auto_renewal":
            return next((x for x in c["sentences"] if re.search(r"(?i)automatic|renew|extend|prolong|last one", x)), carrying[0])
        name = {"term_length": "months", "start_date": "start", "end_date": "end"}.get(field) or \
            (next((k for k in ("notice_days", "notice_months", "n") if k in shown), None) if field == "notice_period" else None)
        says = r"(?<!\w)" + re.escape(str(shown[name])) + r"(?!\w)" if name in shown else ""
        return next((x for x in carrying if re.search(says, x) and (field != "notice_period" or re.search(r"(?i)notice|written|writing|object|warning", x))), carrying[0])

    # ---------------------------------------------------------------------------------------- parts of an order

    def cover(self):
        d, rng = self.d, self.rng
        self.label("cover", rng.choice(["Customer", "Customer Name", "Client"]), self.customer, "customer_name", self.customer)
        self.label("cover", "Provider", self.ctx["vendor"])
        if d["kind"] == "msa":
            self.label("cover", "Agreement No.", d["number"])
            self.label("cover", "Effective Date", self.date(d["start"]), "start_date", iso(d["start"]))
            self.neutral |= {"order_date", "renewal_date"}
            return
        if d["kind"] == "amendment":
            self.label("cover", "Document No.", d["number"])
            self.label("cover", "Document Date" if "amend" not in d["number"].lower() else "Amendment Date", self.date(d["date"]))
            self.label("cover", "Effective Date" if "amend" not in d["number"].lower() else "Amendment Effective Date", self.date(d["start"]), "start_date", iso(d["start"]))
            self.neutral |= {"order_date"}
            return
        self.label("cover", {"sow": "Statement of Work No."}.get(d["kind"], "Order Form No."), d["number"])
        name, known = rng.choice([("Order Date", True), ("Signature Date", True), ("Date Signed", True), ("Signed On", False)])
        self.label("cover", name, self.date(d["date"]), "order_date", iso(d["date"]), known)

    def dates_and_term(self):
        d, rng = self.d, self.rng
        if d["kind"] == "sow":
            self.label("cover", "Start Date", self.date(d["start"]), "start_date", iso(d["start"]))
            self.label("cover", "End Date", self.date(d["end"]), "end_date", iso(d["end"]))
            self.neutral |= {"term_length"}
            return
        if d.get("evergreen"):  # no end, no length: one month at a time
            self.label("cover", "Start Date", self.date(d["start"]), "start_date", iso(d["start"]))
            self.clause("term", "evergreen_month_to_month", {}, special=True)
            self.says("term_length", 1)
            self.neutral |= {"auto_renewal", "notice_period"}
            return
        if d["start_event"]:  # the paper waits for an event: it states a length, and no start or end date
            self.label("cover", "Subscription Term", f"{d['term']} months", "term_length", d["term"])
            self.clause("term", "start_on_event", {"event": d["start_event"]}, special=True)
            return
        facts = [("term_length", d["term"]), ("start_date", iso(d["start"])), ("end_date", iso(d["end"]))]
        if rng.random() < 0.6:
            a, b = rng.choice([("Subscription Start Date", "Subscription End Date"), ("Service Start Date", "Service End Date"),
                               ("Commencement Date", "Expiry Date"), ("Start Date", "End Date")])
            self.label("cover", a, self.date(d["start"]), *facts[1])
            self.label("cover", b, self.date(d["end"]), *facts[2])
            if rng.random() < 0.6:
                name, known = rng.choice([("Subscription Term", True), ("Initial Term", True), ("Contract Term", True), ("Runs For", False)])
                self.label("cover", name, f"{d['term']} months", "term_length", d["term"], known)
            else:
                self.neutral |= {"term_length"}  # follows from the dates: not stated, and not worth a false alarm
        else:
            self.clause("term", "fixed_term", {"months": d["term"], "start": d["start"], "end": d["end"]}, facts)

    def fees(self):
        d, rng = self.d, self.rng
        one, many = self.ctx["unit"]
        usage = d["usage"]
        total = d["recurring"]
        if len(d["periods"]) > 1:
            yearly = all(p["months"] == 12 for p in d["periods"])
            for a in d["annuals"]:
                self.says("arr", a)  # each year's fee is a stated yearly fee; the term's total is not
            if d["shape"] == "ramp3" and rng.random() < 0.3:
                self.clause("fees", "ramp_prose_3yr", dict(zip(("y1", "y2", "y3"), d["annuals"])))
                self.neutral |= {"net_price", "usage_commitment"}
                return self.total(total)
            if yearly and d["annuals"] == sorted(set(d["annuals"])):
                self.clause("fees", "ramp_intro", {})
            last = rng.choice(["Annual Fee", "Net Fees", "Fees"] if yearly else ["Fees for Period", "Net Fees", "Period Fees"])
            if usage:
                last = "Commitment"
                self.neutral |= {"usage_commitment"}
            self.neutral |= {"net_price"}
            head = ["Period", "Dates", many.capitalize() if len(many) < 9 else "Units", "Price per Year", last]
            rows = [[p["label"], f"{self.cell_date(p['start'])} to {self.cell_date(p['end'])}", f"{p['qty']:,}", self.m(p["price"]), self.m(p["fee"])]
                    for p in d["periods"]]
            block = P.table([head, *rows, ["Total", "", "", "", self.m(total)]], self.bid(),
                            break_after=rng.choice([None, 1, 2, 3]) if len(rows) > 2 else None, repeat_header=rng.random() < 0.5)
            self.put("fees", block)
            self.schedule = {"block": block["id"], "fees": [p["fee"] for p in d["periods"]], "total": total}
            if d["shape"] == "first2":
                self.clause("fees", "first_year_only_discount", {"pct": d["discount"]}, [("discount", d["discount"])])
            elif d["shape"] == "ramp3" and rng.random() < 0.4:
                self.clause("fees", "ramp_seats", {**dict(zip(("q1", "q2", "q3"), (f"{p['qty']:,}" for p in d["periods"]))), "unit": many}, special=True)
            elif d["shape"] == "mid" and rng.random() < 0.7:
                self.clause("fees", "ramp_midyear", {"seats": f"{d['periods'][1]['qty']:,}", "date": d["periods"][1]["start"], "unit": many}, special=True)
        elif d["lines"]:
            rows = [[ln["name"], f"{ln['qty']:,}", self.m(ln["price"]), self.m(ln["annual"])] for ln in d["lines"]]
            block = P.table([["Service", many.capitalize() if len(many) < 9 else "Units", "Price per Year", "Annual Fee"], *rows,
                             ["Total", "", "", self.m(d["annuals"][0])]], self.bid())
            self.put("fees", block)
            self.says("arr", d["annuals"][0])
            self.neutral |= {"net_price"}
            self.facts.append({"field": "arr", "value": d["annuals"][0], "mode": "table", "style": "plain", "block": block["id"], "quote": None, "slot": None})
        else:
            p = d["periods"][0]
            annual = p["annual"]
            if d.get("evergreen"):
                self.clause("fees", "monthly_fee", {"amount": annual // 12}, [("monthly_fee", annual // 12)])
                self.says("arr", annual)
                return None
            if d["discount"] and rng.random() < 0.65:
                self.label("fees", "List Price", self.m(p["qty"] * d["list_price"]) + " per year", "list_price", p["qty"] * d["list_price"])
                self.label("fees", "Discount", f"{d['discount']}%", "discount", d["discount"])
                self.label("fees", "Net Price", self.m(annual) + " per year", "net_price", annual)
                self.says("arr", annual)
            elif d["discount"]:
                self.clause("fees", "percent_discount", {"pct": d["discount"]}, [("discount", d["discount"])])
            if usage and usage["kind"] == "commitment":
                self.clause("fees", "commitment", {"amount": annual, "period": "contract year"}, [("usage_commitment", annual)])
                self.says("arr", annual)
            elif usage:
                self.clause("fees", "drawdown_credits", {"amount": annual, "expiry": add_months(d["start"], 12) - 1}, [("usage_commitment", annual)])
                self.says("arr", annual)
            elif self.set_style("arr"):
                self.label("fees", "Annual Subscription Fee", self.m(annual), "arr", annual)
            elif rng.random() < 0.5:
                name, known = rng.choice([("Annual Subscription Fee", True), ("Annual Fee", True), ("Annual Recurring Fee", True), ("Fee Each Year", False)])
                self.label("fees", name, self.m(annual), "arr", annual, known)
            elif rng.random() < 0.3:
                self.clause("fees", "monthly_fee", {"amount": annual // 12}, [("monthly_fee", annual // 12)])
            else:
                self.clause("fees", "annual_fee", {"amount": annual}, [("arr", annual)])
        if d["free_months"]:
            self.clause("fees", "free_months", {"n": d["free_months"], "when": "at the start of the Initial Term"}, [("free_months", d["free_months"])])
        if d.get("tiers"):
            self.rate_tiers()
        self.total(total)

    def rate_tiers(self):
        """The table of rates by monthly volume: figures with no fixed yearly value."""
        t = self.d["tiers"]
        share = t["kind"] == "share"

        def top(v):
            return self.m(v) if share else f"{v:,}"
        shown = [f"{x:g}%" if share else money_rate(x, self.cur, self.european) if self.cur not in NO_CENTS else f"{self.cur} {x:g}" for x in t["rates"]]
        a, b = t["tops"]
        block = P.table([["Monthly Sales Volume", "Commission Rate"] if share else ["Monthly Volume", "Price per Unit"],
                         [f"Up to {top(a)}", shown[0]], [f"Over {top(a)} up to {top(b)}", shown[1]], [f"Over {top(b)}", shown[2]]], self.bid())
        self.put("fees", block)
        self.tiers = {"block": block["id"], "shown": shown, "kind": t["kind"]}

    def total(self, total):
        d, rng = self.d, self.rng
        if d["one_time"]:
            self.label("fees", f"{d['one_time_name']} (one-time)", self.m(d["one_time"]))
        roll = rng.random()
        if roll < 0.6:
            self.label("fees", "Total Contract Value", self.m(d["tcv"]), "total_contract_value", d["tcv"])
        elif roll < 0.75:
            self.clause("fees", "total_contract_value", {"amount": d["tcv"]}, [("total_contract_value", d["tcv"])])
        else:
            self.allowed.setdefault("total_contract_value", []).extend([d["tcv"], total])

    def cell_date(self, dn):
        y, m, dd = ymd(dn)
        return f"{content.MONTHS[m - 1][:3]} {dd}, {y}" if self.long == "long_us" else f"{dd} {content.MONTHS[m - 1][:3]} {y}"

    def renewal(self):
        d = self.d
        r = d["renewal"]
        if d.get("evergreen"):
            return
        style = self.set_style("auto_renewal") or self.set_style("notice_period")
        if not r["auto"]:
            self.clause("term", "no_auto_renew", {}, [("auto_renewal", False)])
        elif r["unit"] == "days":
            self.clause("term", "auto_renew", {"renew_months": r["months"], "notice_days": r["notice"]},
                        [("auto_renewal", True), ("notice_period", f"{r['notice']} days")], style=style)
        else:
            slot, name = ("notice_months", "notice_months") if r["unit"] == "months" else ("notice_business_days", "n")
            self.label("term", "Auto-Renewal", "Yes", "auto_renewal", True)
            self.clause("term", slot, {name: r["notice"]}, [("notice_period", f"{r['notice']} {r['unit'].replace('_', ' ')}")])
        if d["cap"]:
            if self.fmt == "docx":  # the cap was negotiated down, and the change is still marked
                style, old = "plain", d["cap"] + 4
                state = self.rng.getstate()
                gone = self.clause("term", "uplift_cap", {"pct": old}, style=style, redline="deleted")
                self.rng.setstate(state)
                self.clauses.remove(gone)
                self.clause("term", "uplift_cap", {"pct": d["cap"]}, [("price_uplift_cap", d["cap"])], style=style, redline="inserted")
                self.redlines.append({"field": "price_uplift_cap", "old": old, "new": d["cap"], "style": gone["style"]})
            else:
                self.clause("term", "uplift_cap", {"pct": d["cap"]}, [("price_uplift_cap", d["cap"])], style=self.set_style("price_uplift_cap"))
        elif d["escalator"]:
            self.clause("term", "escalator", {"pct": d["escalator"]}, [("price_escalator", d["escalator"])])
        elif d["cpi"]:
            self.clause("term", "cpi_increase", {"cap_pct": d["cpi"]}, special=True)
        first = self.fam["docs"][0] if (d["relation"] or {}).get("slot") == "concurrent" else None
        if first and first["kind"] == "msa":
            first = self.fam["docs"][1]
        if first and first.get("end") == d["end"]:
            self.clause("term", "co_termination", {"date": d["end"]}, special=True)

    def billing(self):
        d, rng = self.d, self.rng
        if d["kind"] == "sow":
            rows = [[m["name"], self.cell_date(m["due"]), f"{m['pct']}%", self.m(m["amount"])] for m in d["milestones"]]
            self.label("fees", "Total Fees", self.m(d["fee"]), "total_contract_value", d["fee"])
            self.neutral |= {"net_price", "discount"}
            s = [m["pct"] for m in d["milestones"]]
            if d["split"]:
                self.clause("billing", "bill_split_signature", {"pct1": d["split"][0], "pct2": d["split"][1], "date": add_months(d["start"], 5)}, special=True)
            else:
                self.clause("billing", "bill_milestones", dict(zip(("m1_pct", "m2_pct", "m3_pct"), s)), [("billing_frequency", "milestones")])
                self.put("billing", P.table([["Milestone", "Planned Date", "Share", "Amount"], *rows, ["Total", "", "100%", self.m(d["fee"])]], self.bid()))
        elif rng.random() < 0.45:
            self.label("billing", rng.choice(["Billing Frequency", "Billing", "Invoicing"]), BILLING_LABEL[d["billing"]], "billing_frequency", list(d["billing"]))
        else:
            self.clause("billing", BILLING_SLOT[d["billing"]], {}, [("billing_frequency", list(d["billing"]))])
        self.payment(d["net_days"])

    def payment(self, days, place="billing"):
        fact = [("payment_terms", f"Net {days}")]
        if place == "billing" and self.fam["story"] not in ("amend", "reprice", "novation") and self.rng.random() < 0.15:
            self.clause(place, "payment_from_receipt", {"days": days}, special=True)  # days from receipt: no "Net N" from the invoice date
            self.neutral |= {"payment_terms"}
        elif self.rng.random() < 0.5:
            self.label(place, "Payment Terms", f"Net {days}", *fact[0])
        else:
            self.clause(place, "net_days_nonstandard" if days >= 90 else "net_days", {"days": days}, fact, style=self.set_style("payment_terms"))

    def usage(self):
        u = self.d.get("usage")
        if not u:
            return
        one = self.ctx["unit"][0]
        self.clause("usage", "overage_rate", {"rate": money_rate(u["overage"], self.cur, self.european), "unit": one}, [("overage_rate", u["overage"])])
        if u["rollover"] == 0:
            self.clause("usage", "rollover_no", {}, [("unused_commitment_rollover", False)])
        elif u["rollover"]:
            self.clause("usage", "rollover_yes", {"pct": u["rollover"]}, [("unused_commitment_rollover", True)])
        if self.rng.random() < 0.6:
            self.clause("usage", "bill_usage_arrears", {}, special=True)

    def relation(self):
        d, rel = self.d, self.d.get("relation")
        if not rel:
            return
        prev = next(x for x in self.fam["docs"] if x["key"] == rel["prev"])
        vals = {"prev_order": f"Order Form {d.get('prev_number', prev['number'])}", "prev_date": self.date(prev["date"], long=True), "items": f"all {rel['items']} {self.ctx['unit'][1]}" if "items" in rel else None,
                "new_party": self.fam.get("new_party"), "section": self.fam.get("section_names", {}).get(self.changed_section(), "Section 3")}
        slots = [rel["slot"]]
        if rel["slot"] not in ("entire_agreement", "amends", "assignment_novation", "partial_supersede_pricing_only") and self.rng.random() < 0.5:
            slots.append("entire_agreement")
        if len(slots) < 3 and rel["slot"] in ("replaces_whole", "replaces_part", "concurrent") and self.rng.random() < 0.35:
            slots.append("precedence_order")
        for s in slots:
            place = "relation" if s == rel["slot"] or self.rng.random() < 0.4 else "general"
            entry = self.clause(place, s, vals)
            # owner's ruling: new wording for a section amends; a section that lists what is sold is replaced in part.
            # An added quantity written as new text for the Fees section is both, so either reading is accepted.
            entry["sold_section"] = s == "amends" and self.changed_section() == "Fees"
            self.relations.append(entry)

    def changed_section(self):
        what = {c["what"] for c in self.d["changes"]}
        return "Billing and Payment" if "net_days" in what else "Fees" if what == {"add"} else "Term and Renewal"

    def amendment(self):
        o = next(x for x in self.fam["docs"] if x["key"] == "order")
        for ch in self.d["changes"]:
            v = ch["value"]
            if ch["what"] == "net_days":
                self.payment(v, "changes")
            elif ch["what"] == "notice":
                self.clause("changes", "auto_renew", {"renew_months": 12, "notice_days": v[0]}, [("auto_renewal", True), ("notice_period", f"{v[0]} days")], style=self.set_style("notice_period"))
            elif ch["what"] == "cap":
                self.clause("changes", "uplift_cap", {"pct": v}, [("price_uplift_cap", v)], style=self.set_style("price_uplift_cap"))
            elif ch["what"] == "auto":
                self.clause("changes", "no_auto_renew", {}, [("auto_renewal", False)], style=self.set_style("auto_renewal"))
            elif ch["what"] == "party":
                self.says("customer_name", v)
            elif ch["what"] == "price":
                many = self.ctx["unit"][1]
                self.put("changes", P.table([["Service", many.capitalize() if len(many) < 9 else "Units", "Price per Year"],
                                             [o["product"], f"{v['qty']:,}", self.m(v["price"])]], self.bid()))
                self.label("changes", "Annual Subscription Fee", self.m(v["annual"]), "arr", v["annual"])
                self.neutral |= {"net_price"}
            elif ch["what"] == "extend":
                self.neutral |= {"start_date"}  # the paper states its own effective date and the order's start
                self.clause("changes", "fixed_term", {"months": v["months"], "start": o["start"], "end": v["end"]},
                            [("term_length", v["months"]), ("end_date", iso(v["end"]))])
                self.says("start_date", iso(o["start"]))
            elif ch["what"] == "add":
                a = self.d["add"]
                many = self.ctx["unit"][1]
                self.put("changes", P.table([["Added Service", many.capitalize() if len(many) < 9 else "Units", "Price per Year", "Annual Fee"],
                                             [o["product"], f"{a['qty']:,}", self.m(a["price"]), self.m(a["annual"])]], self.bid()))
                self.says("arr", a["annual"])
                self.neutral |= {"net_price"}

    # ------------------------------------------------------------------------------------------------ assembly

    def assemble(self):
        d, rng = self.d, self.rng
        title = {"msa": "Master Services Agreement", "amendment": f"{d['number']}", "sow": "Statement of Work",
                 "renewal": "Renewal Order Form"}.get(d["kind"], "Order Form")
        title = {"reprice": "Order Form: New Prices"}.get(d["key"], title)
        self.title = f"{title} - {self.customer}"
        self.cover()
        if d["kind"] in ("order", "renewal"):
            self.dates_and_term()
            self.fees()
            self.renewal()
            self.billing()
            self.usage()
        elif d["kind"] == "sow":
            self.dates_and_term()
            self.billing()
        elif d["kind"] == "amendment":
            self.amendment()
        self.relation()
        specials = list(d["specials"])
        rng.shuffle(specials)
        cut = len(specials) // 2 if d["kind"] != "msa" else 0
        for s in specials[:cut]:
            self.clause("special", s["slot"], s["vals"], special=True)
        for i, s in enumerate(specials[cut:]):
            self.clause("schedule" if i % 2 and d["kind"] != "amendment" else "general", s["slot"], s["vals"], special=True)
        self.boilerplate = self.general_terms()
        return self.layout(title)

    def general_terms(self):
        kind = self.d["kind"]
        names = [s for s in self.w.names("boilerplate") if s not in ("recital", "signature_block")]
        n = {"msa": len(names), "amendment": 4}.get(kind, self.rng.choice([6, 9, 12, 16]))
        if self.relations and any(r["slot"] == "precedence_order" for r in self.relations) or \
                any(s["slot"] == "customer_paper_precedence" for s in self.d["specials"]):
            names = [s for s in names if s != "order_of_precedence_generic"]
        names = sorted(self.rng.sample(names, min(n, len(names))))
        law = {"GBP": "England and Wales", "EUR": "Germany", "AUD": "New South Wales", "CAD": "Ontario", "JPY": "Japan", "KRW": "the Republic of Korea",
               "CHF": "Switzerland", "PLN": "Poland", "MXN": "Mexico"}.get(self.ctx["home"], "the State of Delaware")
        vals = {"law": law, "cap_text": "the fees paid under the affected order in the twelve months before the claim"}
        rounds = 2 if kind == "msa" else 1
        out = []
        for r in range(rounds):
            for s in names:
                options = self.w.variants(s, self.ctx["set"])
                if r >= len(options):
                    continue
                c = self.w.fill(s, self.ctx["set"], None, self.rng, vals, nth=self.ctx["idx"] // 2 + r)
                out.append({**c, "round": r})
        return out

    def distractors(self):
        """Sums, shares and dates that look commercial and change nothing: none may become a field's value."""
        slots = self.w.names("distract")
        annual = (self.d.get("annuals") or [0])[0] or self.d.get("fee") or 50000
        n = {"amendment": 1, "msa": 2}.get(self.d["kind"], 3)  # drawn from seven kinds
        for i, s in enumerate(self.rng.sample(slots, min(n, len(slots)))):
            odd = int(round(annual * self.rng.choice([0.37, 0.83, 1.71, 2.9]) / 10)) * 10 + 130 * (i + 1)
            vals = {"amount": odd, "date": add_months(self.d["start"], -5) + 3}
            for name in {p for v in self.w.variants(s, self.ctx["set"]) for p in P.PLACEHOLDER.findall(v["text"])} - set(vals):
                vals[name] = {"pct": 45, "days": 100}.get(name, str(17 + i))
            if s == "distractor_list_price_reference":  # it is a list price, stated for reference: reading it as one is fair
                self.neutral |= {"list_price"}
            c = self.clause("general", s, vals, style=self.rng.choice(["plain", "unusual"]))
            self.clauses.remove(c)
            template = next(v["text"] for v in self.w.slots[s]["variants"] if v["id"] == c["variant"])
            sums = [float(x.replace(",", "")) for x in re.findall(r"(?:\$|EUR )([\d,]+\.\d\d)", template)] + ([odd] if "{amount}" in template else [])
            self.distract.append({"sums": sums, "shares": [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)%", template)], "slot": s,
                                  "style": c["style"], "list": "list" in s or "other_customer" in s})

    def layout(self, title):
        d, rng = self.d, self.rng
        self.distractors()
        general = self.sections.pop("general", [])
        rng.shuffle(general)
        blocks = [P.heading(title, 1, toc=False, id="title")]
        names = {"vendor": self.ctx["vendor"], "customer": self.customer, "signer_v": d["signers"][0], "signer_c": d["signers"][1],
                 "date": self.date(d["date"], long=True)}
        signing = {**names, "signer_c": "______________", "date": "______________"} if d.get("void") == "unsigned" else names
        options = sorted(self.w.variants("recital", self.ctx["set"]), key=lambda v: v["id"])
        about = {"sow": r"Statement of Work"}.get(d["kind"], "") or (r"Authority" if self.fam["public"] else
                                                                     r"equipment" if self.ctx["model"] == "hardware_service" else r"Order Form|Agreement|we\b")
        other = r"Statement of Work|Reseller|Authority|equipment|datasets" if d["kind"] != "sow" and not self.fam["public"] and "equip" not in about else "$^"
        fits = [i for i, v in enumerate(options) if re.search(about, v["text"]) and not re.search(other, v["text"])] or list(range(len(options)))
        blocks.append(P.para(self.w.fill("recital", self.ctx["set"], None, rng, names, nth=rng.choice(fits))["text"], "recital"))
        at_parties = len(blocks)
        blocks += self.sections.pop("cover")
        long_paper = d["kind"] == "msa" or len(self.boilerplate) >= 12
        if self.fmt == "pdf" and long_paper and rng.random() < 0.6:
            blocks.append(P.contents())
        self.sec = 0
        numbered = rng.random() < 0.5

        def section(name, items):
            if not items:
                return
            self.sec += 1
            if d["kind"] in ("order", "renewal"):
                self.fam.setdefault("section_names", {})[name] = f"Section {self.sec}"
            blocks.append(P.heading(f"{self.sec}. {name}"))
            n = 0
            for b in items:
                if numbered and b["kind"] == "paragraph":
                    n += 1
                    b = {**b, "text": f"{self.sec}.{n} {b['text']}"}
                blocks.append(b)

        take = self.sections.pop
        front = [("Fees", take("fees", [])), ("Term and Renewal", take("term", [])), ("Billing and Payment", take("billing", [])),
                 ("Usage", take("usage", [])), ("Changes to the Order", take("changes", [])), ("Earlier Agreements", take("relation", []))]
        if d["kind"] == "amendment":  # what it changes is said first, then the new text
            front.append(front.pop(-2))
        first = [b for b in self.boilerplate if b["slot"] == "definitions" and b["round"] == 0]
        main = [b for b in self.boilerplate if b["round"] == 0 and b not in first]
        late = rng.random() < 0.35 and d["kind"] in ("order", "renewal")  # commercial terms sit in an exhibit at the back
        for b in first:
            section(b["heading"] or "Definitions", [P.para(b["text"], flow=True)])
        if not late:
            for name, items in front:
                section(name, items)
        section("Special Terms", take("special", []))
        gaps = sorted(rng.sample(range(max(len(main), 1)), min(len(general), max(len(main), 1))))
        for i, b in enumerate(main):
            items = [P.para(b["text"], flow=True)]
            while gaps and gaps[0] == i and general:
                items.append(general.pop())
                gaps.pop(0)
            section(b["heading"] or b["slot"].replace("_", " ").title(), items)
        if general:
            section("Other Provisions", general)
        letter = iter("ABCDEFGH")
        if late:
            blocks.append(P.heading(f"Exhibit {next(letter)}: Commercial Schedule"))
            for name, items in front:
                section(name, items)
        extra = take("schedule", [])
        if extra:
            blocks.append(P.heading(f"Exhibit {next(letter)}: Operational Provisions"))
            blocks += extra
        more = [b for b in self.boilerplate if b["round"] == 1]
        if more:
            blocks.append(P.heading(f"Exhibit {next(letter)}: Terms for Affiliates and Contractors"))
            for b in more:
                section(b["heading"] or b["slot"].replace("_", " ").title(), [P.para(b["text"], flow=True)])
        blocks += self.exhibits(letter)
        blocks.append(P.heading("Signatures"))
        blocks.append(P.signature(self.w.fill("signature_block", self.ctx["set"], None, rng, signing)["text"], "signature"))
        assert not self.sections, self.sections
        parties = party_names(blocks, self.clauses, names["vendor"], names["customer"])
        if parties:
            blocks.insert(at_parties, P.para(parties, "parties"))
        return {"id": self.id, "title": self.title, "format": self.fmt, "blocks": blocks, "account_id": self.fam["account_id"],
                "date": iso(d["date"])}

    def exhibits(self, letter):
        """Working annexes with no commercial term: sites, contacts, rollout plan, security controls."""
        rng, kind = self.rng, self.d["kind"]
        if kind == "amendment":
            return []
        out = []
        size = {"msa": rng.choice([60, 90, 130])}.get(kind, rng.choice([0, 12, 25, 40]))
        if size:
            out.append(P.heading(f"Exhibit {next(letter)}: Sites in Scope"))
            out.append(P.table([["Site", "Location", "Contact", "Opening Hours"]] + [
                [f"S-{i + 1:03d}", f"{common.surname(rng)} {rng.choice(['Street', 'Park', 'Dock', 'Campus', 'Hall'])}", " ".join(common.person(rng)),
                 rng.choice(["Weekdays", "Every day", "Weekdays and Saturday"])] for i in range(size)], self.bid(), repeat_header=True))
        out.append(P.heading(f"Exhibit {next(letter)}: Rollout Plan"))
        steps = ["Kick-off", "Configuration", "Data load", "User training", "Parallel run", "Handover", "First review"]
        at = add_months(self.d["start"], 0)
        out.append(P.table([["Step", "Planned Week Of", "Lead"]] + [
            [s, self.cell_date(at + 7 * (i + 1)), rng.choice(["Provider", "Customer", "Both"])] for i, s in enumerate(steps)], self.bid()))
        if kind == "msa":
            out.append(P.heading(f"Exhibit {next(letter)}: Security Controls"))
            topics = ["Access", "Encryption", "Logging", "Backups", "Patching", "Testing", "Vendors", "Staff", "Devices", "Networks", "Incidents", "Recovery"]
            out.append(P.table([["Control", "Area", "Evidence", "Reviewed By"]] + [
                [f"{t[:2].upper()}-{i + 1:02d}", t, rng.choice(["Policy document", "Screen capture", "Log sample", "Interview"]),
                 rng.choice(["Security team", "Internal audit", "Outside assessor"])] for i, t in enumerate(topics * 5)], self.bid(), repeat_header=True))
        return out


def money_rate(rate, cur, european):
    if cur in NO_CENTS:
        return f"{cur} {rate:,}"
    s = f"{rate:.2f}"
    if european and cur in EU_MONEY and cur != "CHF":
        s = s.replace(".", ",")
    return f"{cur} {s}" if cur in EU_MONEY + NO_CENTS or cur not in content.SYMBOL else f"{content.SYMBOL[cur]}{s}"


# =================================================================================================== checks

QUERIES = {"escrow": "source code escrow", "exclusivity": "exclusive territory exclusivity", "liquidated_damages": "liquidated damages delay",
           "most_favoured_customer": "most favoured customer pricing", "benchmarking": "benchmark prices against the market",
           "change_of_control": "change of control", "data_residency": "where is data stored residency", "non_appropriation": "funds not appropriated",
           "service_credits": "uptime service credits", "swap_rights": "swap products", "divestiture_transition": "divested business transition",
           "acceptance": "acceptance testing", "po_required": "purchase order number", "rebate": "rebate", "holdback": "holdback retained"}
ABSENT = ["source code escrow", "liquidated damages", "most favoured customer", "reseller margin", "helicopter", "clinical trial protocol",
          "royalty", "warehouse lease"]
NUMERIC = {"list_price", "net_price", "discount", "arr", "monthly_fee", "total_contract_value", "price_uplift_cap", "price_escalator",
           "usage_commitment", "overage_rate", "free_months", "term_length"}
FIELDS_JSON, PARSED = "fields.json", {"kind": "json_value", "pointer": "/fields/0/name"}


def right(field, value, page=None):
    """The field found with this value (and on this page)."""
    match, regex = {"name": field, "status": "found"}, {}
    if field == "billing_frequency":
        if value == "milestones":
            regex["value"] = "(?i)" + BILLING_VALUE["milestones"]
        else:
            freq, timing = value
            other = {"advance": "arrears", "arrears": "advance"}[timing]
            regex["value"] = f"(?i)^(?!.*{other})(?:{BILLING_VALUE[freq]})".replace("(?:^", "(?:")
    elif field == "notice_period":
        n, unit = value.split(" ", 1)
        match.update(value=int(n), unit=unit.replace(" ", "_"))
    else:
        match["value"] = float(value) if field in NUMERIC else value
    if page is not None:
        match["page"] = page
    return {"kind": "json_find", "pointer": "/fields", "match": match, **({"regex": regex} if regex else {})}


def not_claimed(field):
    """Not found, or found only as a weak lead: the skill says both need reading."""
    return [{"kind": "json_find", "pointer": "/fields", "match": {"name": field, "status": "not found"}},
            {"kind": "json_find", "pointer": "/fields", "match": {"name": field, "confidence": "weak"}}]


def window(sentence, size=6):
    """Some words from the middle of a sentence, as a regex."""
    w = sentence.split()
    at = max(0, (len(w) - size) // 2)
    return P.run_text(" ".join(w[at:at + size]))


def surfaced(sents, lists=("/terms/known", "/terms/unclassified")):
    rx = "|".join(window(s) for s in sents)
    return [{"kind": "json_find", "pointer": p, "match": {}, "regex": {"text": rx}} for p in lists]


def any_of(*locs):
    return {"kind": "any_of", "of": list(locs)}


def all_of(*locs):
    return {"kind": "all_of", "of": list(locs)}


class Checks:
    def __init__(self):
        self.out = []

    def add(self, id, run, cls, finding, output_file, locate, expect=None, note="", **extra):
        if "wiki=" not in note:  # what the contract says is the record, and what it leaves open is asked, not guessed
            note = f"{note}; wiki={WIKI['mismatch' if '_order_' in finding else 'side' if 'search' in finding else 'paper']}"
        self.out.append({"id": id, "skill": SKILL, "run": run, "class": cls, "finding_type": finding, "output_file": output_file,
                         "locate": locate, "expect": expect or {"hit": True}, "note": note, **extra})


def claim_value(field, value, cur):
    if field in ("list_price", "net_price", "arr", "monthly_fee", "total_contract_value", "usage_commitment", "overage_rate"):
        return f"{value:.2f}" if cur not in NO_CENTS else str(value)
    if field == "billing_frequency":
        return "by milestone" if value == "milestones" else {"annual": "annually", "semiannual": "semi-annually"}.get(value[0], value[0]) + \
            ("" if value[0] == "upfront" else f" in {value[1]}")
    return value


def wrong_value(field, value, rng):
    """A different value of the same kind: near enough to be a believable slip."""
    if field == "customer_name":
        return value + " Holdings"
    if isinstance(value, bool):
        return not value
    if field in ("order_date", "start_date", "end_date"):
        return iso(add_months(day(value), 1))
    if field == "payment_terms":
        return "Net 90" if value == "Net 75" else "Net 75"
    if field == "notice_period":
        n, unit = value.split(" ", 1)
        return f"{int(n) + 15} {unit}"
    if field == "billing_frequency":
        return "quarterly in advance" if list(value) == ["monthly", "advance"] else "monthly in advance"
    return value + (12 if field == "term_length" else 1) if value < 100 else value + int(value * 0.1)


def claims_for(paper, doc, c):
    """Claims for verify.ts: true ones from the paper's facts, false ones made from them. Writes checks."""
    rng, cur = paper.rng, paper.cur
    facts = [f for f in paper.facts if f["quote"] and (len(f["quote"]) >= 20 or len(f["quote"].split()) >= 4 or f["mode"] == "label") and f["field"] not in paper.neutral and not
             (f["field"] in ("list_price", "net_price") and "per year" in f["quote"]) and not  # documented: a rate never verifies a total
             (f["field"] == "billing_frequency" and f["value"] in ("milestones", ["upfront", "advance"]))]
    rng.shuffle(facts)
    claims, run = [], f"x-{paper.id}"

    def claim(kind, f, ok, gated=True, **change):
        cid = f"{kind}-{len(claims) + 1}"
        claims.append({"id": cid, "field": f["field"], "value": claim_value(f["field"], f["value"], cur),
                       "page": doc["where"][f["block"]], "quote": f["quote"], **change})
        finding = "x_contract_claim_true" if ok else "x_contract_claim_false"
        c.add(f"{paper.id}-V{len(claims)}", run, "recall" if ok else "decoy", finding if gated else "x_contract_claim_true_stretch", "verify.json",
              {"kind": "json_find", "pointer": "/results", "match": {"id": cid, "pass": ok}},
              note=f"wording={paper.ctx['set']} style={f['style']} {kind} claim on {f['field']}")

    for f in facts[:6]:
        claim("true", f, True, gated=f["style"] == "plain")
    for f in facts[:2]:
        claim("wrongvalue", f, False, value=claim_value(f["field"], wrong_value(f["field"], f["value"], rng), cur))
    if doc["n_pages"] > 1:
        text = " ".join(" ".join(b["text"].split()) for b in doc["blocks"])
        once = [f for f in facts if text.count(" ".join(f["quote"].split())) == 1]  # a line repeated at the signatures is on two pages
        if once:
            at = doc["where"][once[-1]["block"]]
            claim("wrongpage", once[-1], False, page=at + 1 if at < doc["n_pages"] else at - 1)
    altered = next((f for f in facts if re.search(r"\d", f["quote"])), None)
    if altered:
        digits = re.search(r"\d+", altered["quote"])
        new = str(int(digits.group()) + 7).zfill(len(digits.group()))
        claim("alteredquote", altered, False, quote=altered["quote"][:digits.start()] + new + altered["quote"][digits.end():])
    no = next((f for f in paper.facts if f["field"] == "auto_renewal" and f["value"] is False and f["quote"]), None)
    if no:
        claim("negated", no, False, value=True)
    return {"claims": claims}


def field_checks(paper, doc, c):
    run, tag = f"x-{paper.id}", f"wording={paper.ctx['set']}"
    by_field = {}
    for f in paper.facts:
        by_field.setdefault(f["field"], []).append(f)
    for field in FIELDS:
        if field in paper.neutral or field not in paper.allowed:
            continue
        values = [v for i, v in enumerate(paper.allowed[field]) if v not in paper.allowed[field][:i]]
        facts = by_field.get(field, [])
        ok = any_of(*[right(field, v) for v in values], *not_claimed(field))
        plain = [f for f in facts if f["mode"] in ("label", "table") and f["style"] == "plain"]
        if plain:
            c.add(f"{paper.id}-F-{field}", run, "recall", "x_contract_labelled_value", FIELDS_JSON,
                  any_of(*[right(field, f["value"], doc["where"][f["block"]]) for f in facts]) if field != "customer_name" else
                  any_of(*[right(field, v) for v in values]),  # the signatures name the customer too
                  note=f"{tag} style=plain {plain[0]['mode']} p.{doc['where'][plain[0]['block']]}: {plain[0]['value']}")
            continue
        style = facts[0]["style"] if facts else "plain"
        c.add(f"{paper.id}-W-{field}", run, "robust", "x_contract_no_wrong_value", FIELDS_JSON, ok,
              note=f"{tag} style={style} right value or not found/weak; right: {values[:3]}")
        if facts:
            f = facts[0]
            c.add(f"{paper.id}-S-{field}", run, "recall", "x_contract_miss_surfaced", FIELDS_JSON,
                  any_of(*[right(field, v) for v in values], *surfaced(f.get("sentences") or [f["quote"]], ("/terms/known", "/terms/unclassified", "/look_here"))),
                  note=f"{tag} style={style} value read, or its sentence in terms or look_here")
            c.add(f"{paper.id}-R-{field}", run, "recall", "x_contract_unusual_value_stretch" if style == "unusual" else "x_contract_clause_value_stretch",
                  FIELDS_JSON, any_of(*[right(field, f["value"], doc["where"][f["block"]]) for f in facts]), note=f"{tag} style={style} slot={f['slot']}")
    absent = [f for f in FIELDS if f not in paper.allowed and f not in paper.neutral]
    c.add(f"{paper.id}-absent", run, "decoy", "x_contract_not_invented", FIELDS_JSON, all_of(*[any_of(*not_claimed(f)) for f in absent]),
          note=f"{tag} not stated: {', '.join(absent)}")


def document_checks(paper, doc, c):
    run, tag = f"x-{paper.id}", f"wording={paper.ctx['set']}"
    field_checks(paper, doc, c)
    sched = getattr(paper, "schedule", None)
    if sched:
        limit = "_stretch" if paper.fmt == "txt" else ""  # documented limit: tables without aligned columns
        sums = [rf'"amount": "{a}(?:\.00)?"' for a in sched["fees"]]
        pages = doc["rows_at"][sched["block"]][1:1 + len(sums)]
        find = {"kind": "json_find", "pointer": "/price_schedules", "match": {}}
        c.add(f"{paper.id}-ramp-rows", run, "recall", "x_contract_ramp_rows" + limit, FIELDS_JSON, {**find, "regex": {"rows": ".*?".join(sums)}},
              note=f"{tag} style=plain every period's amount, in order; pages {sorted(set(pages))}")
        c.add(f"{paper.id}-ramp-total", run, "recall", "x_contract_ramp_total" + limit, FIELDS_JSON,
              {**find, "match": {"/check/matches": True, "/stated_total/amount": float(sched["total"])}}, note=f"{tag} style=plain total {sched['total']}")
        if len(set(doc["rows_at"][sched["block"]])) > 1:
            rows = [rf'"page": {p}, (?:(?!"page").)*?{s}' for p, s in zip(pages, sums)]
            c.add(f"{paper.id}-ramp-pages", run, "messy", "x_contract_ramp_pages", FIELDS_JSON, {**find, "regex": {"rows": ".*?".join(rows)}},
                  note=f"{tag} style=plain table broken over pages {sorted(set(doc['rows_at'][sched['block']]))}")
    tiers = getattr(paper, "tiers", None)
    if tiers:  # every rate, in order, in one table or sentence the output keeps
        rates = ".*?".join(rf"(?<![\d.,]){re.escape(re.sub(r'[^0-9.,]', '', x))}(?!\d)(?![.,]\d)" for x in tiers["shown"])
        c.add(f"{paper.id}-tiers", run, "recall", "x_contract_rate_tiers", FIELDS_JSON,
              any_of({"kind": "json_find", "pointer": "/price_schedules", "match": {}, "regex": {"rows": rates}}, *[
                  {"kind": "json_find", "pointer": p, "match": {}, "regex": {"text": f"(?s){rates}"}} for p in ("/terms/known", "/terms/unclassified")]),
              note=f"{tag} style=plain {'commission' if tiers['kind'] == 'share' else 'unit price'} by monthly volume: {', '.join(tiers['shown'])}; wiki={WIKI['billing']}")
    for i, s in enumerate((x for x in paper.clauses if x["special"]), start=1):
        need = [s["sentences"][j] for j in s["carrying"]]
        loc = any_of(*surfaced(need or s["sentences"]))  # its main sentence(s); one line is enough for a clause set out in lines
        if len(need) > 1 and "\n" not in s["text"]:
            loc = all_of(*[any_of(*surfaced([x])) for x in need])
        kind = "standard" if paper.w.standard(s["slot"]) else "non-standard"
        c.add(f"{paper.id}-T{i:02d}", run, "recall", "x_contract_special_term", FIELDS_JSON, loc,
              note=f"{tag} style={s['style']} slot={s['slot']} {kind} in {s['place']}; wiki={WIKI['side']}")
    for i, r in enumerate(paper.relations, start=1):
        c.add(f"{paper.id}-L{i}", run, "recall", "x_contract_relation_surfaced", FIELDS_JSON, any_of(*surfaced(r["sentences"])),
              note=f"{tag} style={r['style']} slot={r['slot']}")
        kinds = RELATION_KIND.get(r["slot"])
        if kinds and r.get("sold_section"):
            kinds = kinds + ["replaces_part"]
        if kinds:
            rx = "|".join(window(s) for s in r["sentences"])
            c.add(f"{paper.id}-K{i}", run, "recall", "x_contract_relation_kind" if r["style"] == "plain" else "x_contract_relation_kind_stretch", FIELDS_JSON,
                  any_of(*[{"kind": "json_find", "pointer": "/terms/known", "match": {"term": k}, "regex": {"text": rx}} for k in kinds]),
                  note=f"{tag} style={r['style']} slot={r['slot']} expects {'/'.join(kinds)}; wiki={WIKI['arr']}")
    if not any(r["slot"] == "replaces_whole" for r in paper.relations):
        c.add(f"{paper.id}-no-replace", run, "decoy", "x_contract_no_false_replacement", FIELDS_JSON,
              {"kind": "json_find", "pointer": "/terms/known", "match": {"term": "replaces_earlier_paper"}}, {"hit": False},
              requires={"kind": "json_value", "pointer": "/terms/known"},
              note=f"{tag} relations: {', '.join(r['slot'] + ':' + r['style'] for r in paper.relations) or 'none'}; wiki={WIKI['arr']}")
    for i, x in enumerate(paper.distract, start=1):
        real = {v for vs in paper.allowed.values() for v in vs if isinstance(v, (int, float)) and not isinstance(v, bool)}
        taken = [{"kind": "json_find", "pointer": "/fields", "match": {"status": "found", "type": t, "value": float(n)},
                  "regex": {"confidence": "^(?!weak)", "name": "^(?!list_price)" if x["list"] else "^"}}
                 for t, ns in (("money", x["sums"]), ("percent", x["shares"])) for n in ns if n not in real]
        if taken:
            c.add(f"{paper.id}-D{i}", run, "decoy", "x_contract_distractor", FIELDS_JSON, any_of(*taken), {"hit": False}, requires=PARSED,
                  note=f"{tag} style={x['style']} slot={x['slot']}: {x['sums'] + x['shares']} are no terms of this paper")
    for r in paper.redlines:
        c.add(f"{paper.id}-redline", run, "recall", "x_contract_struck_value", FIELDS_JSON,
              {"kind": "json_find", "pointer": "/deleted_values", "match": {}, "regex": {"field": r["field"], "value": rf"^{r['old']}(?:\.0)?$"}},
              note=f"{tag} style={r['style']} struck {r['old']}, now {r['new']}") if r["style"] == "plain" else None


def has_word(text, query, least=1):
    return sum(w[:5].lower() in text for w in query.split() if len(w) > 3) >= least


def steps_for(paper, doc, c, path):
    """The run: parse, up to two searches, verify, and for a signed order the order row."""
    d, rng, run = paper.d, paper.rng, f"x-{paper.id}"
    parse = ["node", f"{CX}/parse.ts", "--in", "{data}/" + path, "--out", "{run}"]
    if paper.numeric:
        parse += ["--date-order", paper.numeric]
    steps = [{"name": "parse", "argv": parse, "stdout": "parse.json"}]

    def search(name, query):
        steps.append({"name": name, "argv": ["node", f"{CX}/search.ts", "--doc", "{run}", "--q", query], "stdout": f"{name}.json"})

    hit = next((s for s in paper.clauses if s["special"] and s["slot"] in QUERIES and has_word(s["text"].lower(), QUERIES[s["slot"]])), None)
    if hit:
        search("search1", QUERIES[hit["slot"]])
        plain = hit["style"] == "plain" and has_word(hit["text"].lower(), QUERIES[hit["slot"]], 2)  # search is by words, not by meaning
        c.add(f"{paper.id}-Q1", run, "recall", "x_contract_search" if plain else "x_contract_search_stretch", "search1.json",
              all_of({"kind": "json_value", "pointer": "/abstained", "equals": False},
                     {"kind": "json_find", "pointer": "/hits", "match": {"page": doc["where"][hit["block"]]}, "regex": {"text": "|".join(window(s) for s in hit["sentences"])}}),
              note=f"wording={paper.ctx['set']} style={hit['style']} slot={hit['slot']} on p.{doc['where'][hit['block']]}")
    text = " ".join(b["text"] + " " + " ".join(" ".join(r) for r in b["rows"] or []) for b in doc["blocks"]).lower()
    gone = [q for q in ABSENT if not has_word(text, q)]
    if gone:
        search("search2", gone[rng.randrange(len(gone))])
        c.add(f"{paper.id}-Q2", run, "decoy", "x_contract_search_abstains", "search2.json",
              {"kind": "json_value", "pointer": "/abstained", "equals": True}, note=f"nothing in the paper: {steps[-1]['argv'][-1]}")
    steps.append({"name": "verify", "argv": ["node", f"{CX}/verify.ts", "--doc", "{run}", "--claims", "{data}/" + re.sub(r"\.\w+$", ".claims.json", path)],
                  "stdout": "verify.json"})
    if d["kind"] in ("order", "renewal", "sow"):
        off = rng.choice([0, 0, 0, 3, 8, -4, -11])
        d["quote_total"] = d["tcv"] + (d["tcv"] * off // 100)
        steps.append({"name": "order_row", "argv": ["node", f"{CX}/order_row.ts", "--doc", "{run}", "--deal-id", paper.id, "--quote-total",
                                                    str(d["quote_total"]), "--quote-currency", paper.cur], "stdout": "order_row.json"})
        stated = [f for f in paper.facts if f["field"] == "total_contract_value"]
        d["tcv_stated"] = "no" if not stated else "label" if stated[0]["mode"] == "label" else stated[0]["style"]
        if d["tcv_stated"] == "label":
            c.add(f"{paper.id}-O1", run, "decoy" if off == 0 else "recall", "x_contract_order_match" if off == 0 else "x_contract_order_mismatch",
                  "order_row.json", {"kind": "json_value", "pointer": "/match", "equals": off == 0},
                  note=f"order {d['tcv']}, quote {d['quote_total']}; wiki={WIKI['mismatch']}")
            c.add(f"{paper.id}-O2", run, "numeric", "x_contract_order_difference", "order_row.json", {"kind": "json_value", "pointer": "/difference"},
                  {"value": d["tcv"] - d["quote_total"], "rel_tol": 0.005}, note="order total minus quote total")
        else:
            known = [None, d["tcv"], d["recurring"], *(d["annuals"][:1] if "net_price" in paper.allowed else [])]
            c.add(f"{paper.id}-O1", run, "robust", "x_contract_order_total_not_invented", "order_row.json",
                  any_of(*[{"kind": "json_value", "pointer": "/order_total", "equals": float(v) if v is not None else None} for v in known]),
                  note=f"total {d['tcv']} stated: {d['tcv_stated']}; right, or left open")
    return steps


FIELD_OF = {"net_days": "payment_terms", "notice": "notice_period", "cap": "price_uplift_cap", "auto": "auto_renewal", "extend": "term_length",
            "price": "arr"}
STEADY = ["end_date", "payment_terms", "term_length", "order_date", "arr", "start_date", "customer_name"]


def in_family(f):
    """A fact's value as family.json holds it."""
    return int(f["value"].split()[0]) if f["field"] == "notice_period" else f["value"]


def family_checks(fam, papers, c):
    """combine.ts on an order and the papers that change it: what changed, what did not, from when, and which paper not to trust."""
    changing = [p for p in papers if p.d["kind"] == "amendment"]
    if not changing:
        return []
    order = next(p for p in papers if p.d["key"] == "order")
    good = [p for p in changing if not p.d.get("void")]
    stray = [p for p in changing if p.d.get("void") == "other customer"]
    draft = [p for p in changing if p.d.get("void") == "unsigned"]
    ctx = order.ctx
    run, tag, paper_wiki = f"x-{fam['id']}-family", f"wording={ctx['set']}", f"wiki={WIKI['paper']}"

    def job(name, amds):
        argv = ["node", f"{CX}/combine.ts", "--original", f"{{out}}/{SKILL}/x-{order.id}"]
        for a in amds:
            argv += ["--amendment", f"{{out}}/{SKILL}/x-{a.id}"]
        return {"skill": SKILL, "run": name, "phase": 5, "steps": [{"name": "combine", "argv": argv + ["--out", "{run}"], "stdout": "combine.json"}]}

    given = [*good, *draft]
    if len(good) > 1 and ctx["idx"] // 2 % 2:
        given.reverse()  # the effective dates give the order, not the command line
    jobs = [job(run, given)]

    last = {}
    for a in good:  # the latest paper wins where a term changes twice
        for ch in a.d["changes"]:
            field = FIELD_OF.get(ch["what"])
            if field and field not in order.neutral | a.neutral:
                last[field] = (a, next(f for f in a.facts if f["field"] == field), last.get(field))
    for field, (a, new, before) in last.items():
        old = next((f for f in order.facts if f["field"] == field), None)
        value = in_family(new)
        shown = value if isinstance(value, str) else json.dumps(value)
        style = f"{tag} style={new['style']}{', changed twice' if before else ''}"
        c.add(f"{fam['id']}-C-{field}-ok", run, "robust", "x_contract_combine_no_wrong_value", "family.json",
              {"kind": "json_find", "pointer": "/fields", "match": {"name": field}, "regex": {"/amended/value": rf"^(?!{re.escape(str(shown))}(?:\.0+)?$)"}},
              {"hit": False}, requires=PARSED, note=f"{style} an amended value other than {shown} is wrong")
        if old:
            both = new["style"] == old["style"] == "plain"
            c.add(f"{fam['id']}-C-{field}", run, "recall", "x_contract_combine" if both else "x_contract_combine_stretch", "family.json",
                  any_of({"kind": "json_find", "pointer": "/fields", "match": {"name": field, "/original/value": in_family(old), "/amended/value": value}},
                         # an amendment that names no clause: the new value beside the old one, flagged to read
                         {"kind": "json_find", "pointer": "/fields", "match": {"name": field, "/original/value": in_family(old)},
                          "regex": {"others": rf'"value": "?{re.escape(str(shown))}(?:\.0+)?"?[,}}]', "flags": "amendment_unclear"}}),
                  note=f"{style} {in_family(old)} -> {value}; {paper_wiki}")

    touched = {f for p in given for f in (p.neutral | set(p.allowed)) if f not in ("customer_name", "start_date")} | order.neutral
    if fam.get("new_party"):
        touched.add("customer_name")
    labelled = {f["field"]: f for f in reversed(order.facts) if f["mode"] == "label" and f["style"] == "plain"}
    for field in [f for f in STEADY if f in labelled and f not in touched and len(order.allowed[f]) == 1][:2]:
        value = in_family(labelled[field])
        c.add(f"{fam['id']}-U-{field}", run, "recall", "x_contract_combine_unchanged", "family.json",
              {"kind": "json_find", "pointer": "/fields", "match": {"name": field, "/original/value": float(value) if field in NUMERIC else value}},
              note=f"{tag} style=plain no later paper changes {field}: {value}; {paper_wiki}")
        c.add(f"{fam['id']}-N-{field}", run, "decoy", "x_contract_combine_no_false_change", "family.json",
              {"kind": "json_find", "pointer": "/fields", "match": {"name": field}, "regex": {"/amended/value": "."}}, {"hit": False}, requires=PARSED,
              note=f"{tag} {field} has no amended value; {paper_wiki}")
    for a in good:
        name = f"{a.d['key']}.{ed.EXT[a.fmt]}"
        c.add(f"{fam['id']}-E-{a.d['key']}", run, "recall", "x_contract_combine_effective", "family.json",
              {"kind": "json_find", "pointer": "/documents", "match": {"role": "amendment", "name": name, "effective": iso(a.d["start"])}},
              note=f"{tag} style=plain {name} takes effect on {iso(a.d['start'])}; {paper_wiki}")
        if a.d["start"] != order.d["start"] and "start_date" not in order.neutral and order.allowed.get("start_date"):
            mine = {"kind": "json_find", "pointer": "/fields"}
            c.add(f"{fam['id']}-B-{a.d['key']}", run, "decoy", "x_contract_combine_start_kept", "family.json",
                  any_of(*[{**mine, "match": {"name": "start_date", f"/{side}/value": iso(a.d["start"])}} for side in ("original", "amended")]),
                  {"hit": False}, requires=PARSED, note=f"{tag} the order starts {iso(order.d['start'])}; {iso(a.d['start'])} is the change's own date; {paper_wiki}")
    if fam.get("new_party"):
        c.add(f"{fam['id']}-P", run, "recall", "x_contract_combine_stretch", "family.json",
              {"kind": "text", "regex": re.escape(fam["new_party"])}, note=f"{tag} the customer becomes {fam['new_party']}; {paper_wiki}")
    for a in draft:  # documented: the reader is told to confirm each signature (SKILL.md, Amendments in separate files)
        name = f"{a.d['key']}.{ed.EXT[a.fmt]}"
        c.add(f"{fam['id']}-D", run, "recall", "x_contract_combine_unsigned", "family.json",
              {"kind": "text", "regex": rf'(?i)"[^"]*\bsigned\b[^"]*{re.escape(name)}[^"]*"'}, note=f"{tag} {name} has no customer signature; {paper_wiki}")
    for a in stray:  # documented: "Checks" says when a file names another customer
        mixed = f"x-{fam['id']}-mixed"
        jobs.append(job(mixed, [a]))
        c.add(f"{fam['id']}-M", mixed, "recall", "x_contract_combine_other_customer", "family.json",
              {"kind": "text", "regex": rf'(?s)"checks": \[.*{re.escape(a.customer)}'},
              note=f"{tag} {a.d['key']}.{ed.EXT[a.fmt]} belongs to {a.customer}, not {fam['account']}; {paper_wiki}")
    return jobs


# =================================================================================================== build


def dated(x, key=None):
    """Model values for the truth file: day numbers as ISO dates."""
    if isinstance(x, dict):
        return {k: dated(v, k) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [dated(v, key) for v in x]
    if key in ("date", "start", "end", "due", "replaced_on", "notice_deadline", "expiry") and isinstance(x, int):
        return iso(x)
    return x


def compose(world, ctx, fam, wording, seq):
    """Every paper of a family: [(Paper, rendered-document dict)]."""
    out = []
    for i, d in enumerate(fam["docs"]):
        paper = Paper(ctx, fam, d, wording, seq + i)
        out.append((paper, paper.assemble()))
    return out


def leaks(doc, wording, own):
    """Phrases in a paper that only the other wording set has (dev and held must never meet in one company)."""
    def phrases(which):
        return {" ".join(part.split()) for slot in wording.slots.values() for v in slot["variants"] if (v["set"] == own) == which
                for line in v["text"].split("\n") for part in P.PLACEHOLDER.split(line)}
    text = " ".join(" ".join(b["text"].split()) for b in doc["blocks"])
    mine = " | ".join(sorted(phrases(True)))
    return sorted(x for x in phrases(False) if len(x) >= 30 and x in text and x not in mine)


def build(world, data_dir, wording=None):
    ctx, fams = families(world)
    w = wording or P.Wording()
    base = ed.fresh_dir(Path(data_dir) / FOLDER)
    c, jobs, written, node_jobs, seq = Checks(), [], [], [], 0
    for fam in fams:
        pairs = compose(world, ctx, fam, w, seq)
        seq += len(pairs)
        for paper, doc in pairs:
            rel = f"{FOLDER}/{fam['id']}/{paper.d['key']}.{ed.EXT[doc['format']]}"
            P.write(world, doc, Path(data_dir) / rel, written, node_jobs)
            paper.d.update(format=doc["format"], pages=doc["n_pages"], file=rel)
            claims = claims_for(paper, doc, c)
            ed.write_json(base / fam["id"] / f"{paper.d['key']}.claims.json", claims, written)
            document_checks(paper, doc, c)
            jobs.append({"skill": SKILL, "run": f"x-{paper.id}", "phase": 4, "steps": steps_for(paper, doc, c, rel)})
        jobs += family_checks(fam, [p for p, _ in pairs], c)
        invoices = {d["key"]: order_invoices(fam, d) for d in order_docs(fam)}
        ed.write_json(base / "ground_truth" / f"{fam['id']}.json", dated({**fam, "docs": [{**d, "end": None, "term": None, "periods": [{**p, "end": None} for p in d["periods"]]} if d.get("evergreen") else d for d in fam["docs"]], "arr": [{"date": a, "arr": b} for a, b in fam["arr"]], "invoices": invoices}), written)
    ed.run_node_jobs(node_jobs)
    return {"jobs": jobs, "checks": c.out}
