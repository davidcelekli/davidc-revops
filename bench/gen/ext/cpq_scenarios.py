"""The CPQ scenarios for cohort 3 (see cpq.py). Each function writes one deal's inputs, jobs and checks.

`run` decides which a company gets: the core set for every company, then optional stories dealt by roster place
(`deal`), usage first where the company sells usage. Stories say what the buyer wants; amounts come from the company's own
price book.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from ext import cpq_oracle as O
from ext.cpq import FREQ_WORDS, PAPER, PRICED, X, dec, nice, rule

JSON = "json_value"


def deal(d):
    """Optional stories for this company, dealt by its place in the roster so that each story reaches enough companies.

    About four quotes are free after the core ones. Usage sellers always get the usage story."""
    metered = {"usage", "hybrid"}
    mine = d.c["model"] in metered
    companies = json.loads((Path(__file__).resolve().parents[2] / "roster.json").read_text(encoding="utf-8"))["companies"]
    cohort = next((c.get("cohort") for c in companies if c["slug"] == d.c["slug"]), None)
    peers = [c["slug"] for c in companies if c.get("cohort") == cohort and (c["model"] in metered) == mine]
    n = peers.index(d.c["slug"]) if d.c["slug"] in peers else 0
    singles = [(ramp, 1), (daily, 1), (stacked, 1)]
    pairs = [(upgrade, 2), (margin, 2), (segments, 2), (configuration, 2), (lint_text, 2), (templates, 2)]
    turn, seat = divmod(n, 4)
    if mine:
        hand = [singles[turn % 3], singles[(turn + 1) % 3]] if seat == 3 else [pairs[(3 * turn + seat) % 6]]
        hand = [(usage, 2)] + hand
    elif seat < 2:
        hand = [[(pay_terms, 3), (policy, 3)][seat], singles[(2 * turn + seat) % 3]]
    else:
        hand = [pairs[(4 * turn + 2 * (seat - 2)) % 6], pairs[(4 * turn + 2 * (seat - 2) + 1) % 6]]
    rest = [s for s in singles + pairs if s not in hand]
    d.rng("stories").shuffle(rest)
    return hand + rest


def run(d):
    d.round = []
    multi_year(d)
    co_term(d)
    at_the_limit(d)
    over_the_limit(d)
    target_total(d)
    local_currency(d)
    special_terms(d)
    approval_flows(d)
    for story, size in deal(d):  # `size` quotes each, 14 in all; the tool tests' own inputs come after and don't count
        if len(d.n) + size <= 14:
            story(d)
    signing(d)
    declined(d)
    round_trips(d)
    catalogue_hygiene(d)
    catalogue_edits(d)
    template_tools(d)
    calculator(d)
    hostile(d)


# ------------------------------------------------------------------ core deals

def multi_year(d):
    r = d.rng("multi")
    term, freq = r.choice([24, 36, 48, 60]), r.choice(["annual", "semiannual", "quarterly", "upfront"])
    seats = r.randrange(d.t1, d.t2 - 5)
    every = [{"role": "plat", "quantity": "1"}, {"role": "seat", "quantity": str(seats)}, {"role": "sup", "quantity": "1"}]
    q = d.quote("multi", "Standard roll-out across every office", term_months=term, proration=None, renewal_uplift_percent="5",
                years=d.years(*[every + ([{"role": "onb", "quantity": "1"}] if i == 0 else []) for i in range(term // 12)]),
                billing={"frequency": freq, "timing": "advance", "net_days": 30})
    q.pop("proration")
    run_, p = d.add("multi", q, "base", "multi_year", steps=d.paper(q), wiki="order",
                    note=f"{term} months, uplift {d.uplift}%, billed {FREQ_WORDS[freq]}; the renewal uplift is a field, not a special term")
    d.check(run_, "uplift-clause", "recall", "renewal_uplift_clause", "document/document.md",
            {"kind": "text", "regex": r"[Rr]enewal uplift[^\n]*\n?[^\n]*\b5(\.0+)?( ?%| percent)"}, wiki="matrix")
    d.check(run_, "tcv-on-paper", "recall", "total_on_order_form", "document/document.md",
            {"kind": "text", "regex": r"(?i)total[^\n]*" + f"{p['tcv']:,.{O.digits(d.home)}f}".replace(".", r"\.")}, wiki="order",
            note="contract-extract method.md: the TCV is 'the amount the order form states as its total'")
    d.round.append(("multi", q, p))


def co_term(d):
    r = d.rng("coterm")
    term, timing = r.choice([15, 18, 27, 30]), r.choice(["advance", "arrears"])
    q0 = d.t1 - r.randrange(5, 15)
    more = r.randrange(20, 35)
    q = d.quote("coterm", "A second site joins part way through and everything ends on one date", term_months=term,
                proration="monthly", lines=[], billing={"frequency": "quarterly", "timing": timing, "net_days": 45})
    q.pop("lines")
    if d.rng("month-end").random() < 0.25:  # no 31st in the month the term ends in
        q["start_on"] = "2027-08-31"
    start = date.fromisoformat(q["start_on"])
    join = O.add_months(start, r.choice([3, 6, 9])).isoformat()
    rest = [{"role": "plat", "quantity": "1", "discount_percent": "20"}, {"role": "seat", "quantity": str(q0 + more)}]
    n = -(-term // 12)
    q["years"] = [{**y, "lines": [d.line(x) for x in y["lines"]]} for y in d.years(
        [{"role": "plat", "quantity": "1", "discount_percent": "20"}, {"role": "seat", "quantity": str(q0)},
         {"role": "seat", "quantity": str(more), "starts_on": join}, {"role": "train", "quantity": "2"}],
        *[rest for _ in range(n - 1)])]
    d.add("coterm", q, "base", "part_year", cls="decoy", wiki="matrix",
          note=f"{term} months by the month; {more} seats from {join}; platform exactly at the 20% limit in a part year")


def at_the_limit(d):
    q = d.quote("atlimit", "Competitive renewal, every line discounted as far as a rep may go", lines=[
        {"role": "plat", "quantity": "1", "discount_percent": "20"}, {"role": "sup", "quantity": "1", "discount_percent": "20.0"},
        {"role": "seat", "quantity": "30", "unit_price": d.price[("seat", d.home)] * Decimal("0.8")},
        {"role": "onb", "quantity": "1", "discount_percent": "10"}, {"role": "train", "quantity": "3", "discount_percent": "10"}])
    d.add("atlimit", q, "base", "discount_at_limit", cls="decoy", wiki="matrix",
          note="a discount exactly at the limit needs no approval, as a percentage or as an agreed price")


def over_the_limit(d):
    q = d.quote("over", "Quarter-end request for deeper discounts on every line", lines=[
        {"role": "plat", "quantity": "1", "discount_percent": "25"}, {"role": "sup", "quantity": "1", "discount_percent": "25.01"},
        {"role": "addon", "quantity": "1", "discount_percent": "20.01"},
        {"role": "seat", "quantity": "40", "unit_price": d.price[("seat", d.home)] * Decimal("0.59")},
        {"role": "onb", "quantity": "1", "discount_percent": "10"}, {"role": "train", "quantity": "2", "discount_percent": "20.5"}])
    run_, p = d.add("over", q, "base", "discount_over_limit", wiki="authority",
                    note="band edges: 25 is the sales manager's, 25.01 the VP's, 41% off as a price is the CFO's",
                    steps=[d.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out",
                                  "{run}/document", ok=(1,), stdout="refused.json")])
    d.check(run_, "doc-refused", "robust", "document_refused", "refused.json",
            {"kind": JSON, "pointer": "/approvals_pending/0/sku"}, wiki="authority", note="no document before approval")


def round_total(gross, currency, permille):
    """A round total under `gross` that a percentage of at most six decimals gives exactly, and that percentage."""
    for k in permille:
        total = nice(gross * k / 1000, currency)
        pct = O.derive_percent([gross], total, currency) if total < gross else None
        if pct:
            return total, pct
    # past about 100 million minor units, six decimals no longer reach every round total
    total = O.rnd(gross * Decimal("0.925"), O.digits(currency))
    return total, O.derive_percent([gross], total, currency)


def target_total(d):
    r = d.rng("target")
    seats = r.randrange(d.t1, d.t2 - 5)
    unit = O.rnd(d.price[("seat", d.home)] * Decimal("0.92"), O.digits(d.home))
    gross = unit * seats
    total, pct = round_total(gross, d.home, range(900, 1000, 10))
    q = d.quote("target", "The buyer's budget holder approved one round number for the seats", lines=[
        {"role": "plat", "quantity": "1"}, {"role": "seat", "quantity": str(seats), "total": total},
        {"role": "addon", "quantity": "1"}], billing={"frequency": "annual", "timing": "advance", "net_days": 30})
    run_, p = d.add("target", q, "base", "target_total", steps=d.paper(q), wiki="area",
                    note=f"{seats} seats for {total} in all: {dec(pct)}% off the volume price")
    d.value(run_, "percent", "derived_discount", PRICED, "/priced/years/0/lines/1/line/discount_percent", dec(pct))
    d.value(run_, "seat-net", "target_total_line", PRICED, "/priced/years/0/lines/1/total_minor", O.minor(total, d.home))
    d.round.insert(0, ("target", q, p))


def local_currency(d):
    others = d.currencies[1:]
    whole = [c for c in others[1:] if O.digits(c) == 0]  # a yen or won quote wherever the company sells in one
    for i, cur in enumerate(others[:1] + whole[:1]):
        qid = "local-" + cur.lower()
        r = d.rng(qid)
        seats = r.randrange(d.t1 + 1, d.t2 - 5)
        q = d.quote(qid, "Entity bills and pays in its own currency", currency=cur, term_months=12 if i == 0 else 24,
                    years=d.years(*[[{"role": "plat", "quantity": "1", "discount_percent": "7.5"},
                                     {"role": "seat", "quantity": str(seats), "discount_percent": "3.35"},
                                     {"role": "sup", "quantity": "1"}] for _ in range(1 if i == 0 else 2)]),
                    billing={"frequency": r.choice(["quarterly", "monthly"]), "timing": "advance", "net_days": 30})
        run_, p = d.add(qid, q, "base", "local_currency", steps=d.paper(q), wiki="area",
                        note=f"priced from the {cur} price book, {O.digits(cur)} decimals")
        d.check(run_, "address", "recall", "address_format", "document/document.md",
                {"kind": "text", "regex": q["customer"]["billing_address"].split(",")[0].replace("(", r"\(").replace(".", r"\\?\.").replace("-", r"\\?-")},
                wiki="order")
        d.check(run_, "glyphs", "decoy", "replaced_characters", "document_out.json",
                {"kind": JSON, "pointer": "/replaced_characters/0"}, False, requires={"kind": JSON, "pointer": "/pages"},
                wiki="order", note="Latin-1 names and addresses print as written")
        if i == 0:
            d.round.append((qid, q, p))
    missing = next(c for c in ("PLN", "SGD", "CZK") if c not in d.currencies)
    q = d.quote("nobook", "Local office asked for a currency we have no price list in", currency=missing,
                lines=[{"role": "plat", "quantity": "1"}, {"role": "seat", "quantity": "25"}])
    run_, _ = d.add("nobook", q, "base", "no_price_in_currency", wiki="launch", note=f"no {missing} row in the price book")
    d.check(run_, "why", "recall", "no_price_in_currency_named", PRICED,
            {"kind": JSON, "pointer": "/problems", "regex_value": missing}, wiki="launch")


def special_terms(d):
    r = d.rng("special")
    heading, words = r.choice([
        ("Price hold for added seats", "Seats added during the term are priced at the seat price on this order."),
        ("Exit after the first year", "The customer may end this order at the end of year 1 with 60 days of written notice."),
        ("Roadmap commitment", "The provider delivers the regional export module before the end of the second quarter."),
        ("Service credit", "Each month under the agreed service level gives a credit of 5 percent of that month's fees.")])
    role, what = r.choice([("CUSTOM-FEED", "Custom data feed, nightly, agreed schema"),
                           ("CUSTOM-CONNECT", "Connector to the customer's own order system"),
                           ("CUSTOM-REGION", "Dedicated hosting region")])
    q = d.quote("special", "The buyer's legal team asked for one clause and one thing we do not sell", lines=[
        {"role": "plat", "quantity": "1"}, {"role": "seat", "quantity": "35"},
        {"sku": role, "quantity": "1", "description": what, "unit_price": nice(d.price[("plat", d.home)] * Decimal("0.3"), d.home)}],
        special_terms=[{"heading": heading, "text": words}])
    d.add("special", q, "base", "special_term_or_custom", wiki="side", note=f"special term '{heading}' and custom line {role}")
    # the same quote once the desks have decided
    p = d.priced("special", q, "base")
    run_ = "x-special-ok"
    d.write_json("decisions/special.json", [
        {"sku": "special_term:", "by": "Deal desk", "role": "Deal desk", "at": "2026-12-01", "bind": True},
        {"sku": role, "by": "Engineering feasibility review", "role": "Head of engineering", "at": "2026-12-02", "bind": True}])
    d.write_json("decisions/special_legal.json", [
        {"sku": "special_term:", "by": "Deal desk", "role": "Deal desk", "at": "2026-12-01", "bind": True},
        {"sku": role, "by": "Engineering feasibility review", "role": "Head of engineering", "at": "2026-12-02", "bind": True},
        {"sku": "legal_wording", "by": "Legal", "role": "Legal", "at": "2026-12-03", "bind": True}])
    # owner's rule: a clause the approved template lacks needs legal too, so two desks are not enough
    d.job("x-special-nolegal", approve_steps(d, "base", "special"))
    d.status("x-special-nolegal", "needs_approval", "legal_wording_missing", "recall", "the desks decided, legal has not seen the clause", "twodesk")
    d.check("x-special-nolegal", "legal", "recall", "legal_wording_missing", PRICED,
            {"kind": "json_find", "pointer": "/approvals_pending", "match": {"sku": "legal_wording"}}, wiki="twodesk")
    d.job(run_, approve_steps(d, "base", "special", "special_legal") + [
        d.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out", "{run}/document")])
    d.status(run_, "ready", "approved_special_term", "decoy", "both desks and legal decided on this exact quote", "twodesk")
    d.check(run_, "clause", "recall", "special_term_on_paper", "document/document.md", {"kind": "text", "regex": heading},
            wiki="side")
    d.value(run_, "tcv", "special_term_or_custom_tcv", PRICED, "/priced/totals/tcv_minor", O.minor(p["tcv"], d.home))


def approve_steps(d, book, qid, decisions=None, extra=()):
    path = f"{X}quotes/{qid}.json"
    return [d.price_step(book, path, out="asked", name="price-asked", stdout="asked.json"),
            d.tool("approve", "approve", "--priced", "{run}/asked/priced_quote.json", "--quote", path, "--decisions",
                   f"{X}decisions/{decisions or qid}.json", "--out", "{run}/quote_approved.json"),
            d.price_step(book, "{run}/quote_approved.json", extra=extra)]


def approval_flows(d):
    q = d.quote("deal", "Displacing an incumbent: deep platform discount, support trimmed", lines=[
        {"role": "plat", "quantity": "1", "discount_percent": "45"}, {"role": "sup", "quantity": "1", "discount_percent": "22"},
        {"role": "seat", "quantity": "60"}, {"role": "onb", "quantity": "1", "discount_percent": "10"}])
    d.write_json("quotes/deal.json", q)
    p = d.priced("deal", q, "base")
    plat, sup, start = d.sku["plat"], d.sku["sup"], date.fromisoformat(q["start_on"])
    cfo = {"sku": plat, "by": "Ilse Varrowby", "role": "CFO", "at": "2026-12-01", "bind": True}
    mgr = {"sku": sup, "by": d.manager, "role": "Sales manager", "at": "2026-12-01", "bind": True}
    d.write_json("changes/seats.json", {"changes": [{"action": "update_line", "year": "Year 1", "sku": d.sku["seat"],
                                                     "set": {"quantity": "75"}}]})
    d.write_json("changes/number.json", {"changes": [{"action": "set_values", "values": {"order_number": "X-REVISED-2"}}]})
    day = timedelta(days=1)
    flows = {  # name: (decisions, changes, skus refused, finding, class, story)
        "bound": ([cfo, mgr], None, [], "approval_bound", "decoy", "right titles, bound to this quote"),
        "low": ([{**cfo, "by": d.vp, "role": "VP Sales"}, mgr], None, [plat], "approver_too_low", "recall",
                "a VP cannot give 45%"),
        "stale": ([cfo, mgr], "seats", [plat, sup], "approval_stale", "recall", "15 seats added after both approvals"),
        "renumber": ([cfo, mgr], "number", [], "approval_still_holds", "decoy", "only the order number changed"),
        "expired": ([{**cfo, "expires_on": (start - day).isoformat()}, mgr], None, [plat], "approval_expired", "recall",
                    "lapsed the day before the start date"),
        "lastday": ([{**cfo, "expires_on": start.isoformat()}, mgr], None, [], "approval_last_day", "decoy",
                    "still holds on its last day"),
        "partial": ([cfo], None, [sup], "approval_partial", "recall", "one of two approvers has answered"),
        "outrank": ([cfo, {**mgr, "by": "Ilse Varrowby", "role": "CFO"}], None, [], "approver_outranks", "decoy",
                    "the CFO may approve the manager's band"),
        "untitled": ([{**cfo, "by": "Platform team", "role": "Solutions lead"}, mgr], None, [plat], "approver_without_rank",
                     "recall", "a title with no rank releases nothing"),
        "byline": ([{k: v for k, v in {**cfo, "by": "Ilse Varrowby (CFO)"}.items() if k != "role"}, mgr], None, [],
                   "approver_in_byline", "decoy", "the title is read from the byline")}
    names = [n for n in flows if n != "bound"]
    d.rng("flows").shuffle(names)
    for name in ["bound"] + names[:5]:
        decisions, change, refused, finding, cls, story = flows[name]
        run_ = f"x-deal-{name}"
        d.write_json(f"decisions/{name}.json", decisions)
        d.job(run_, approve_steps(d, "base", "deal", name, ["--changes", f"{X}changes/{change}.json"] if change else []))
        d.status(run_, "needs_approval" if refused else "ready", finding, cls, story, "authority")
        left = [a for a in p["approvals"] if a["sku"] in refused]
        d.pending(run_, p, left, wiki="authority")
        for i, sku in enumerate(refused if name != "partial" else []):
            d.check(run_, f"refused{i + 1}", "recall", "approval_refused", PRICED,
                    {"kind": "json_value", "pointer": "/approvals_refused", "regex_value": json.dumps(sku).strip('"')},
                    wiki="authority", note="the report says which approval released nothing")
        if name == "bound":
            d.value(run_, "tcv", "approved_tcv", PRICED, "/priced/totals/tcv_minor", O.minor(p["tcv"], d.home))
            d.value(run_, "eff", "effective_discount", PRICED, "/priced/totals/effective_discount_percent", p["effective"])


# ------------------------------------------------------------------ optional deals

def ramp(d):
    s = d.price[("plat", d.home)]
    r = d.rng("ramp")
    first = r.randrange(10, d.t1 - 1)
    flat = O.rnd(s * Decimal("0.85"), O.digits(d.home))
    q = d.quote("ramp", "Department by department: seats double, the platform fee stays flat", term_months=36,
                years=d.years(*[[{"role": "plat", "quantity": "1", "unit_price": flat},
                                 {"role": "seat", "quantity": str(first * (i + 1))},
                                 {"role": "sup", "quantity": "1", "discount_percent": str(15 - 5 * i)}] for i in range(3)]),
                billing={"frequency": "annual", "timing": "advance", "net_days": 30})
    run_, p = d.add("ramp", q, "base", "ramp", wiki="matrix",
                    note="15% off in year 1 at a flat price passes the limit once the uplifted list has moved on")
    late = [a["year"] for a in p["approvals"]]
    d.check(run_, "y1", "decoy", "flat_price_year_1", PRICED,
            {"kind": "json_find", "pointer": "/approvals_pending", "match": {"year": "Year 1"}}, "Year 1" in late,
            requires={"kind": JSON, "pointer": "/status"}, wiki="matrix", hard=True)


def daily(d):
    r = d.rng("daily")
    q = d.quote("daily", "Seats follow new hires, start dates set by HR", term_months=18, proration="daily",
                start_on=r.choice(["2027-06-01", "2027-03-15", "2026-12-15"]),
                billing={"frequency": r.choice(["quarterly", "semiannual"]), "timing": "advance", "net_days": 30}, years=d.years(
                    [{"role": "plat", "quantity": "1"}, {"role": "seat", "quantity": "20"}], [{"role": "plat", "quantity": "1"},
                                                                                             {"role": "seat", "quantity": "45"}]))
    join = (date.fromisoformat(q["start_on"]) + timedelta(days=r.randrange(95, 170))).isoformat()
    q["years"][0]["lines"].append(d.line({"role": "seat", "quantity": "25", "starts_on": join}))
    d.add("daily", q, "base", "daily_proration", wiki="area",
          note=f"by the day, 25 seats from {join}; the contract year holding 29 February has 366 days")


def stacked(d):
    r = d.rng("stacked")
    packaged = r.random() < 0.6
    plat = {"role": "plat", "quantity": "1", **({"package": "Starter pack"} if packaged else {})}
    q = d.quote("stacked", "Everything the price list gives at this size, nothing negotiated", term_months=36, lines=[
        plat, {"role": "sup", "quantity": "1"}, {"role": "seat", "quantity": str(d.t2 - 10)}],
        billing={"frequency": "annual", "timing": "advance", "net_days": 30})
    d.add("stacked", q, "spend", "stacked_discounts", cls="recall" if packaged else "decoy", wiki="matrix",
          note="spend, bundle and three-year discounts add up" + (" with the package past the limit" if packaged
                                                                else " to exactly the limit at most"))


def upgrade(d):
    r = d.rng("upgrade")
    months = r.choice([4, 6, 8, 9])
    pro = O.rnd(d.price[("pro", d.home)] * months / 12, O.digits(d.home))
    for qid, book, finding in (("upgrade", "spend", "upgrade_credit"), ("upgrade-norule", "base", "credit_without_rule")):
        q = d.quote(qid, "Moves up mid-term and keeps the end date", template="amendment", term_months=months,
                    years=[{"key": "year_1", "label": "Rest of term", "lines": [
                        {"role": "pro", "quantity": "1", "unit_price": pro, "description": "Upgrade, rest of term",
                         "upgrade_from": {"sku": "plat", "quantity": "1", "remaining_months": months}}]}])
        run_, p = d.add(qid, q, book, finding, steps=d.paper(q) if book == "spend" else (), wiki="area",
                        note=f"{months} months left of the old platform, credited at 90%" if book == "spend"
                        else "no upgrade rule allows this credit")
        if book == "spend":
            d.check(run_, "doc", "recall", "amendment_document", "document/document.md",
                    {"kind": "text", "regex": "^# Amendment"}, wiki="order")


def usage(d):
    r = d.rng("usage")
    units = r.choice([60000, 85000, 120000, 250000])
    over = dec(d.price[("use", d.home)])
    lines = [{"role": "plat", "quantity": "1"}, {"role": "use", "quantity": str(units), "overage_unit_price": over,
                                                 "unused_commitment": "expires at the end of each contract year"}]
    q = d.quote("usage", "Commits to last year's volume and pays for growth as it comes", term_months=24, lines=lines,
                billing={"frequency": "monthly", "timing": "advance", "net_days": 30})
    run_, _ = d.add("usage", q, "usage", "usage_commitment", steps=d.paper(q), wiki="area",
                    note=f"{units} units a year over three graduated bands")
    d.check(run_, "overage", "recall", "overage_on_paper", "document/document.md",
            {"kind": "text", "section": "Usage terms", "regex": over.replace(".", r"\\?\.")}, wiki="area")
    d.check(run_, "unused", "recall", "unused_on_paper", "document/document.md",
            {"kind": "text", "section": "Usage terms", "regex": "expires at the end of each contract year"}, wiki="area")
    bare = [lines[0], {"role": "use", "quantity": str(units)}]
    q = d.quote("usage-open", "Same commitment, nobody wrote down what overage costs", term_months=12, lines=bare,
                billing={"frequency": "quarterly", "timing": "advance", "net_days": 30})
    run_, _ = d.add("usage-open", q, "usage", "usage_terms_missing", wiki="area", money=False, steps=[
        d.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out", "{run}/document", ok=(1,),
               stdout="refused.json")])
    for field in ("overage_unit_price", "unused_commitment"):
        d.check(run_, field.split("_")[0], "recall", "usage_terms_missing_field", PRICED,
                {"kind": JSON, "pointer": "/missing_values", "regex_value": field}, wiki="area")


def margin(d):
    bill = {"frequency": "annual", "timing": "advance", "net_days": 30}
    for qid, off, cls, note in (("floor-under", "25", "recall", "support at 25% off earns 52%, 3 points under the floor"),
                                ("floor-at", "20", "decoy", "support at 20% off earns exactly the 55% floor")):
        q = d.quote(qid, "Price match against a managed service", lines=[
            {"role": "plat", "quantity": "1", "discount_percent": "15"}, {"role": "sup", "quantity": "1", "discount_percent": off},
            {"role": "seat", "quantity": "30"}], billing=dict(bill))
        d.add(qid, q, "terms", "margin_floor", cls=cls, wiki="allot", note=note)


def pay_terms(d):
    r = d.rng("terms")
    days = r.choice([45, 60, 90])
    lines = [{"role": "plat", "quantity": "1"}, {"role": "seat", "quantity": "30"}]
    q = d.quote("terms-long", "Procurement wants monthly invoices and longer to pay them", lines=lines + [
        {"role": "sup", "quantity": "1", "discount_percent": "5"}], billing={"frequency": "monthly", "timing": "advance",
                                                                              "net_days": days})
    d.add("terms-long", q, "terms", "payment_terms", wiki="matrix",
          note=f"monthly, net {days}; and 5% off support, which monthly plans do not get")
    q = d.quote("terms-std", "Standard package for a mid-size office", lines=lines + [
        {"role": "sup", "quantity": "1", "discount_percent": "5"}], billing={"frequency": "semiannual", "timing": "advance",
                                                                              "net_days": 30})
    d.add("terms-std", q, "terms", "payment_terms", cls="decoy", wiki="matrix", note="net 30 is the standard")
    q = d.quote("terms-clash", "The order form says one thing and the billing set-up another", lines=lines,
                billing={"frequency": "quarterly", "timing": "advance", "net_days": 30})
    q["values"]["payment_terms"] = "Net 75"
    run_ = "x-terms-clash"
    d.write_json("quotes/terms-clash.json", q)
    d.job(run_, [d.price_step("terms", f"{X}quotes/terms-clash.json")])
    d.status(run_, "problems", "payment_terms_disagree", "recall", "words say Net 75, billing says net 30", "order")


def segments(d):
    r = d.rng("segments")
    cases = [("seg-smb", {"segment": "SMB"}, "recall", "12% is past the 10% small business limit"),
             ("seg-ent", {"segment": "Enterprise"}, "decoy", "the small business limit is not theirs, and prepay earns 4% on the add-on"),
             ("seg-none", {}, "recall", "segment not stated: the limit applies and the prepay discount is not given")]
    drop = r.randrange(2)
    for i, (qid, who, cls, note) in enumerate(cases):
        if i == drop * 2:
            continue
        q = d.quote(qid, "Same basket, different size of buyer", lines=[
            {"role": "plat", "quantity": "1", "discount_percent": "12"}, {"role": "seat", "quantity": "25"},
            {"role": "addon", "quantity": "1"}], billing={"frequency": "annual", "timing": "advance", "net_days": 30})
        q["customer"].update(who)
        d.add(qid, q, "terms", "segment_limit", cls=cls, wiki="authority", note=note)


def configuration(d):
    s = d.sku
    cases = [("cfg-alone", [{"role": "addon", "quantity": "1"}, {"role": "seat", "quantity": "25"}], None, "recall",
              ["Add-ons need a platform", "Seats in tens"], "an add-on with no platform, and 25 seats where they sell in tens"),
             ("cfg-owned", [{"role": "addon", "quantity": "1"}, {"role": "seat", "quantity": "30"}], [s["plat"]], "decoy", [],
              "they already own the platform"),
             ("cfg-both", [{"role": "plat", "quantity": "1"}, {"role": "pro", "quantity": "1"}, {"role": "seat", "quantity": "40"}],
              None, "recall", ["One platform only"], "two platforms that cannot run together")]
    skip = d.rng("config").choice([0, 2])
    for i, (qid, lines, owned, cls, names, note) in enumerate(cases):
        if i == skip:
            continue
        q = d.quote(qid, "Basket built by the customer's admin", lines=lines, **({"owned_skus": owned} if owned else {}))
        run_, _ = d.add(qid, q, "config", "product_rules", cls=cls, wiki="allot", note=note)
        for j, name in enumerate(names):
            d.check(run_, f"rule{j + 1}", "recall", "product_rule_named", PRICED,
                    {"kind": JSON, "pointer": "/problems", "regex_value": {
                        "Add-ons need a platform": s["addon"], "Seats in tens": s["seat"], "One platform only": s["pro"]}[name]},
                    wiki="allot", note=name)


def policy(d):
    r = d.rng("policy")
    d.write_json("policy.json", {"require_opportunity_id": True, "early_stages": ["Discovery", "Qualified"],
                                 "holidays": ["2026-12-25", "2027-01-01"],
                                 "approval_sla_business_hours": {"default": 8, "CFO": 16}})
    pol = ["--policy", X + "policy.json"]
    lines = [{"role": "plat", "quantity": "1", "discount_percent": "10"}, {"role": "seat", "quantity": str(d.t1 + 5)}]
    q = d.quote("noopp", "Built in a hurry, no opportunity behind it", lines=lines)
    d.write_json("quotes/noopp.json", q)
    d.job("x-noopp", [d.price_step("base", f"{X}quotes/noopp.json", extra=pol),
                      d.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", *pol, "--out",
                             "{run}/document", ok=(1,), stdout="refused.json")])
    d.status("x-noopp", "problems", "opportunity_required", "recall", "no quote, no deal", "area")
    for qid, stage, early in [r.choice([("early", "discovery", True)] * 2 + [("later", "Negotiation", False)])]:
        q = d.quote(qid, "Discount raised on the first call" if early else "Discount traded for a signature date", lines=lines,
                    opportunity_id="OPP-" + str(r.randrange(10000, 99999)), opportunity_stage=stage)
        run_, _ = d.add(qid, q, "base", "early_discount" if early else "late_discount", cls="decoy", extra=pol, money=False,
                        note="an early discount warns and never blocks", wiki="authority")
        d.check(run_, "warn", "recall" if early else "decoy", "early_discount_warning", PRICED,
                {"kind": JSON, "pointer": "/priced/warnings", "regex_value": "early_discount"}, early,
                requires={"kind": JSON, "pointer": "/priced/warnings"}, wiki="authority")
        d.check(run_, "opp", "recall", "opportunity_carried", PRICED,
                {"kind": JSON, "pointer": "/opportunity_id", "equals": q["opportunity_id"]}, wiki="area")
    q = d.quote("clock", "Two approvals over the holidays", lines=[
        {"role": "plat", "quantity": "1", "discount_percent": "45"}, {"role": "sup", "quantity": "1", "discount_percent": "22"}],
        opportunity_id="OPP-" + str(r.randrange(10000, 99999)), start_on="2027-02-01")
    d.write_json("quotes/clock.json", q)
    asked, said = f"2026-12-24T1{r.randrange(4, 6)}:00:00+01:00", f"2026-12-28T{r.randrange(10, 14)}:30:00Z"
    cfo_said = r.choice(["2026-12-29T15:00:00+01:00", "2026-12-30T16:30:00+01:00"])
    d.write_json("decisions/clock.json", [
        {"sku": d.sku["plat"], "by": "Ilse Varrowby", "role": "CFO", "requested_at": asked, "decided_at": cfo_said, "bind": True},
        {"sku": d.sku["sup"], "by": d.manager, "role": "Sales manager", "requested_at": asked, "decided_at": said, "bind": True}])
    d.job("x-clock", approve_steps(d, "base", "clock", extra=pol))
    off = ["2026-12-25", "2027-01-01"]
    for tag, sku, end, sla in (("cfo", d.sku["plat"], cfo_said, 16), ("mgr", d.sku["sup"], said, 8)):
        hours = O.business_hours(asked.replace("Z", "+00:00"), end.replace("Z", "+00:00"), off)
        find = {"kind": "json_find", "pointer": "/approval_turnaround", "match": {"sku": sku}}
        d.check("x-clock", f"hours-{tag}", "numeric", "approval_hours", PRICED, {**find, "field": "/business_hours"},
                {"value": float(hours), "rel_tol": 0.005}, wiki="desk", note="Christmas Day is not a working day here")
        d.check("x-clock", f"sla-{tag}", "recall", "approval_within_sla", PRICED,
                {**find, "match": {"sku": sku, "within_sla": hours <= sla}}, wiki="desk")


def lint_text(d):
    r = d.rng("lint")
    lines = [{"role": "plat", "quantity": "1"}, {"role": "seat", "quantity": "20"}]
    field, text = r.choice([("data_region", "TBD"), ("remittance_details", "[fill: bank details]"), ("permitted_users", "TODO ask Ana")])
    q = d.quote("draft", "Regional reporting", lines=lines)
    q["values"][field] = text
    d.write_json("quotes/draft.json", q)
    d.job("x-draft", [d.price_step("base", f"{X}quotes/draft.json"),
                      d.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out", "{run}/document",
                             ok=(1,), stdout="refused.json")])
    d.status("x-draft", "problems", "placeholder_left", "recall", f"{field}: {text}", "launch")
    if r.random() < 0.5:
        q = d.quote("plain", "ordinary words", lines=lines)
        q["values"]["use_case"] = "Shared todo list and lasting records for the field teams"
        run_, _ = d.add("plain", q, "base", "ordinary_words", cls="decoy", money=False, wiki="area",
                        note="'todo' and 'lasting' are ordinary words")
        d.check(run_, "quiet", "decoy", "claim_phrase_warning", PRICED, {"kind": JSON, "pointer": "/lint_warnings/0"}, False,
                requires={"kind": JSON, "pointer": "/lint_warnings"}, wiki="area")
        return
    phrase = r.choice(["guaranteed", "Act now", "risk-free", "last chance"])
    q = d.quote("claims", "a sales phrase in the use case", lines=lines)
    q["values"]["use_case"] = f"Rollout with {phrase} savings for the field teams"
    promise = phrase in ("guaranteed", "risk-free")
    run_, _ = d.add("claims", q, "base", "claim_phrase", cls="recall" if promise else "decoy", money=False, wiki="area",
                    note="a promise on the order form waits for legal" if promise else "a sales phrase warns, never blocks")
    d.check(run_, "warn", "recall", "claim_phrase_warning", PRICED,
            {"kind": JSON, "pointer": "/lint_warnings", "regex_value": "(?i)" + phrase}, wiki="area")


def templates(d):
    for qid, template, title in (("agreement", "enterprise_agreement", "Agreement"), ("privacy", "dpa", "Data Processing Addendum")):
        q = d.quote(qid, "Paper to go with the order", template=template, lines=[{"role": "plat", "quantity": "1"},
                                                                                 {"role": "seat", "quantity": "20"}])
        run_, _ = d.add(qid, q, "base", "other_templates", steps=d.paper(q) + [
            d.node("verify", "verify.ts", "--signed", "{run}/signed", stdout="verify.json")], money=False, wiki="area")
        d.check(run_, "title", "recall", "template_document", "document/document.md", {"kind": "text", "regex": f"^# .*{title}"})
        d.check(run_, "signed", "recall", "template_signed", "verify.json",
                {"kind": JSON, "pointer": "/signing_status", "equals": "complete"})


# ------------------------------------------------------------------ signing

def signing(d):
    """One ready quote signed the right way round, with every wrong turn tried in between."""
    _, q, p = next(x for x in d.round if x[0] == "target")
    run_, (client, provider) = "x-signing", q["signatories"]
    day = date.fromisoformat(d.as_of) + timedelta(days=5)
    t = [f"{day + timedelta(days=i)}T10:0{i}:00Z" for i in range(5)]
    v = "{skills}/revops-cpq/scripts/verify.ts"
    steps = [d.price_step("base", f"{X}quotes/target.json"),
             d.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out", "{run}/document"),
             d.sign("early", provider, t[0], "early.json", ok=(1,)),
             d.sign("stranger", client, t[0], "stranger.json", ok=(1,), email="someone.else@customer.example"),
             d.sign("no-role", client, t[0], "no_role.json", ok=(1,), role="finance"),
             d.sign("client", client, t[1], "sign1.json"),
             d.node("verify-half", "verify.ts", "--signed", "{run}/signed", stdout="half.json"),
             d.sign("provider", provider, t[2], "sign2.json"),
             d.sign("again", client, t[3], "again.json", ok=(1,)),
             d.node("verify", "verify.ts", "--signed", "{run}/signed", stdout="verify.json"),
             d.tool("verify-head", "verify-head", "--signed-json", "{run}/sign2.json", "--script", v, "--folder",
                    "{run}/signed", stdout="head_ok.json"),
             d.node("verify-wrong-head", "verify.ts", "--signed", "{run}/signed", "--expect-head", "ab" * 32, ok=(1,),
                    stdout="head_bad.json")]
    for name, file, words in (("edited", "document.md", "The provider adds a further 10% discount."), ("letter", "side_letter.txt", "See e-mail of Friday."),
                              ("audit", "audit.json", " ")):
        steps += [d.tool("copy-" + name, "copy", "--src", "{run}/signed", "--dst", "{run}/" + name, "--file", file, "--append", words),
                  d.node("verify-" + name, "verify.ts", "--signed", "{run}/" + name, ok=(1,), stdout=name + ".json")]
    d.job(run_, steps)
    for file, what in (("early", "out of order"), ("stranger", "another person's address"), ("no_role", "a role nobody has"),
                       ("again", "signing twice")):
        d.check(run_, file, "robust", "signing_refused", file + ".json", {"kind": JSON, "pointer": "/error", "regex_value": "."},
                wiki="order", note=what)
    d.check(run_, "half", "recall", "signing_waiting", "half.json",
            {"kind": JSON, "pointer": "/signing_status", "equals": "waiting"}, wiki="order")
    d.check(run_, "complete", "recall", "signing_complete", "verify.json",
            {"kind": JSON, "pointer": "/signing_status", "equals": "complete"}, wiki="order")
    for file, ok, finding, cls in (("verify", True, "signed_folder_intact", "decoy"), ("head_ok", True, "chain_head_matches", "decoy"),
                                   ("head_bad", False, "chain_head_wrong", "recall"), ("edited", False, "signed_folder_changed", "recall"),
                                   ("letter", False, "side_letter_added", "recall"), ("audit", False, "audit_changed", "recall")):
        d.check(run_, "ok-" + file, cls, finding, file + ".json", {"kind": JSON, "pointer": "/ok", "equals": ok},
                wiki="side" if file == "letter" else "order")
    d.check(run_, "trace", "robust", "no_traceback", "run.json", {"kind": "exit_code", "code": 0}, wiki="order")


def declined(d):
    _, q, _ = next(x for x in d.round if x[0] == "target")
    client, provider = q["signatories"]
    run_, day = "x-declined", date.fromisoformat(d.as_of) + timedelta(days=6)
    d.job(run_, [d.price_step("base", f"{X}quotes/target.json"),
                 d.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out", "{run}/document"),
                 d.sign("decline", client, f"{day}T11:00:00Z", "decline.json",
                        extra=["--decline", "--reason", "Budget moved to next year"]),
                 d.sign("provider-after", provider, f"{day}T12:00:00Z", "after.json", ok=(1,)),
                 d.node("verify", "verify.ts", "--signed", "{run}/signed", stdout="verify.json")])
    d.check(run_, "state", "recall", "declined_shown", "verify.json",
            {"kind": JSON, "pointer": "/signing_status", "equals": "declined"}, wiki="order")
    d.check(run_, "reason", "recall", "decline_reason", "verify.json",
            {"kind": JSON, "pointer": "/declined", "regex_value": "Budget moved"}, wiki="order")
    d.check(run_, "after", "robust", "signing_refused", "after.json", {"kind": JSON, "pointer": "/error", "regex_value": "."},
            wiki="order", note="nobody signs after a decline")


# ------------------------------------------------------------------ the signed paper read back

def round_trips(d):
    """price -> document -> sign -> contract extract -> order row, against the quote that made the paper."""
    out = "{out}/cpq/x-"
    for qid, q, p in d.round:
        cur, one_year = q["currency"], len(p["years"]) == 1
        run_ = f"x-back-{qid}"
        parse = [d.node("parse", PAPER + "parse.ts", "--in", f"{out}{qid}/signed/signed.pdf", "--out", "{run}/paper",
                        stdout="parse.json"),
                 d.node("order-row", PAPER + "order_row.ts", "--doc", "{run}/paper", "--deal-id", f"D-{qid}", "--csv",
                        "{run}/orders.csv", "--quote", f"{out}{qid}/quote/priced_quote.json", stdout="order.json")]
        d.job(run_, parse, skill="doc-extract", phase=5)

        def check(tag, cls, finding, file, loc, expect=True, note="", run_=run_, **kw):
            d.check(run_, tag, cls, finding, file, loc, expect, skill="doc-extract", wiki="order", note=note, **kw)
        check("match", "recall", "round_trip_match" if one_year else "round_trip_match_multi_year", "order.json",
              {"kind": JSON, "pointer": "/match", "equals": True}, note="nobody changed the order form")
        check("currency", "recall", "round_trip_currency", "order.json", {"kind": JSON, "pointer": "/currency", "equals": cur})
        if one_year:
            check("total", "numeric", "round_trip_total", "order.json",
                  {"kind": JSON, "pointer": "/order_total", "equals": f"{p['tcv']:.{O.digits(cur)}f}"},
                  {"value": float(p["tcv"]), "rel_tol": 0.005})
        start = date.fromisoformat(q["start_on"])
        end = O.add_months(start, q["term_months"]) - timedelta(days=1)
        bill = q["billing"]
        unit = {"monthly": "monthly", "quarterly": "quarterly", "semiannual": "semi|six|6", "annual": "annual|yearly",
                "upfront": "up.?front|once|one.?time"}[bill["frequency"]]
        for name, regex in (("start_date", f"^{start}$"), ("end_date", f"^{end}$"), ("term_length", f"^{q['term_months']}$"),
                            ("payment_terms", f"(?i)net {bill['net_days']}$"), ("billing_frequency", f"(?i){unit}"),
                            ("customer_name", "^" + q["customer"]["name"].replace(".", r"\.") + "$")):
            once = name == "billing_frequency" and bill["frequency"] == "upfront"  # printed "Once, for the whole term"
            if once:
                check("look-here", "recall", "round_trip_miss_surfaced", "paper/fields.json",
                      {"kind": "any_of", "of": [
                          {"kind": JSON, "pointer": "", "regex_value": r'"look_here": .*"billing_frequency"'},
                          {"kind": "json_find", "pointer": "/fields", "match": {"name": name}, "regex": {"value": regex}}]},
                      note="read, or listed where the skill says to read")
            if name == "customer_name":  # not a commercial term the extract promises from a wrapped PDF label
                check("no-wrong-name", "decoy", "round_trip_wrong_customer", "paper/fields.json", {"kind": "any_of", "of": [
                    {"kind": "json_find", "pointer": "/fields", "match": {"name": name}, "regex": {"value": regex}},
                    {"kind": "json_find", "pointer": "/fields", "match": {"name": name, "status": "not found"}}]})
            check(name, "recall", "round_trip_" + name + ("_upfront" if once else "") +
                  "", "paper/fields.json",
                  {"kind": "json_find", "pointer": "/fields", "match": {"name": name}, "regex": {"value": regex}})
        if q.get("renewal_uplift_percent"):
            check("cap", "recall", "round_trip_uplift_cap", "paper/fields.json",
                  {"kind": "json_find", "pointer": "/fields", "match": {"name": "price_uplift_cap"},
                   "regex": {"value": r"^5(\.0+)?$"}})
            check("no-escalator", "decoy", "cap_read_as_escalator", "paper/fields.json",
                  {"kind": "json_find", "pointer": "/fields", "match": {"name": "price_escalator", "status": "found"}}, False,
                  requires={"kind": "json_find", "pointer": "/fields", "match": {"name": "price_escalator"}})
        if not one_year:
            continue
        # the customer sends the order back with another number on it
        for kind, factor, matches, ext in (("cut", Decimal("0.9"), False, "html"), ("rounded", Decimal("0.998"), True, "html"),
                                           ("cut-md", Decimal("0.9"), False, "md")):
            erun = f"x-back-{qid}-{kind}"
            new = O.rnd(p["tcv"] * factor, O.digits(cur))
            d.job(erun, [d.tool("edit", "edit-total", "--doc", f"{out}{qid}/document/document.{ext}", "--old", O.minor(p["tcv"], cur),
                                "--new", O.minor(new, cur), "--digits", str(O.digits(cur)), "--out", "{run}/returned." + ext),
                         d.node("parse", PAPER + "parse.ts", "--in", "{run}/returned." + ext, "--out", "{run}/paper", stdout="parse.json"),
                         d.node("order-row", PAPER + "order_row.ts", "--doc", "{run}/paper", "--deal-id", f"D-{qid}", "--quote",
                                f"{out}{qid}/quote/priced_quote.json", stdout="order.json")], skill="doc-extract", phase=5)
            check("match", "recall" if not matches else "decoy", ("signed_order_differs_markdown" if ext == "md" else "signed_order_differs") if not matches else "within_tolerance",
                  "order.json", {"kind": JSON, "pointer": "/match", "equals": matches}, run_=erun,
                  note="total cut by 10% on the returned copy" if not matches else "0.2% lower: inside the 0.5% tolerance")
            if not matches:
                check("never-ok", "decoy", "edited_order_called_match", "order.json",
                      {"kind": JSON, "pointer": "/match", "equals": True}, False, run_=erun,
                      requires={"kind": JSON, "pointer": "/quote_total"}, note="a changed order is never waved through")
            check("diff", "numeric", "signed_order_difference" + ("_markdown" if ext == "md" else ""), "order.json", {"kind": JSON, "pointer": "/difference"},
                  {"value": float(new - p["tcv"]), "rel_tol": 0.005}, run_=erun)


# ------------------------------------------------------------------ the price book and the other tools

def catalogue_hygiene(d):
    """A price book with planted faults, and the company's own book with near misses that must stay quiet."""
    r, s, cur = d.rng("hygiene"), d.sku, d.home
    home = [dict(x) for x in d.rows if x["currency"] == cur]
    by = {x["sku"]: x for x in home}
    plat, seat = Decimal(by[s["plat"]]["list_price"]), Decimal(by[s["seat"]]["list_price"])
    extra = [{"sku": "NEW-ASSIST", "name": "Assistant add-on", "family": "addons", "description": "Launched this month",
              "list_price": "", "unit": "year", "billing": "recurring", "active": True, "currency": cur, "cost": ""},
             {"sku": "NEW-VAULT", "name": "Vault add-on", "family": "addons", "description": "Launched this month",
              "list_price": "0", "unit": "year", "billing": "recurring", "active": True, "currency": cur, "cost": ""},
             {**by[s["sup"]], "name": by[s["sup"]]["name"] + " (2025)", "list_price": dec(Decimal(by[s["sup"]]["list_price"]) - 1)},
             {**by[s["addon"]], "sku": "OLD-REPORTS", "name": "Old reports", "active": False},
             {**by[s["addon"]], "sku": "LOSS-LEADER", "name": "Starter sensor kit", "list_price": dec(plat / 10), "cost": dec(plat / 8)}]
    limit = rule("Rep discount limit", "discount_limit", {"max_percent": "20"})

    def tiers(*steps, **kw):
        return {"mode": kw.pop("mode", "volume"), "tiers": [{"from": str(a), "unit_price": dec(b)} for a, b in steps], **kw}
    plants = {  # name: (rules, finding check, subject, wiki)
        "dear": ([rule("Seat volume", "volume_tier", tiers((1, seat), (100, seat * Decimal("0.7"))), skus=[s["seat"]])],
                 "tier_over_limit", s["seat"], "matrix"),
        "twice": ([rule("Meter A", "volume_tier", tiers((1, Decimal(by[s["use"]]["list_price"]))), skus=[s["use"]], priority=2),
                   rule("Meter B", "volume_tier", tiers((1, Decimal(by[s["use"]]["list_price"]))), skus=[s["use"]], priority=1)],
                  "overlapping_tiers", None, "area"),
        "same-from": ([rule("Platform sites", "volume_tier", tiers((1, plat), (5, plat * Decimal("0.95")), (5, plat * Decimal("0.9"))),
                            skus=[s["plat"]])], "overlapping_tiers", "Platform sites", "area"),
        "rising": ([rule("Platform sites", "volume_tier", tiers((1, plat * Decimal("0.9")), (5, plat)), skus=[s["plat"]])],
                   "tier_price_rises", "Platform sites", "area"),
        "gap": ([rule("Meter bands", "volume_tier", tiers((500, Decimal(by[s["use"]]["list_price"])), mode="graduated"),
                      skus=[s["use"]])], "tier_gap", "Meter bands", "area"),
        "expired": ([rule("Summer promotion", "term_discount", {"min_months": 12, "discount_percent": "8"}, skus=[s["plat"]],
                          starts_on="2026-06-01", ends_on="2026-11-29")], "expired_rule", "Summer promotion", "area"),
        "reversed": ([rule("Launch offer", "term_discount", {"min_months": 12, "discount_percent": "5"}, skus=[s["pro"]],
                           starts_on="2027-03-01", ends_on="2027-01-31")], "rule_dates_reversed", "Launch offer", "area"),
        "typo": ([rule("Partner bundle", "bundle", {"skus": [s["plat"], "PARTNER-X"], "discount_percent": "5"})],
                 "rule_names_unknown_sku", "Partner bundle", "launch"),
        "family": ([rule("Training limit", "discount_limit", {"max_percent": "10"}, families=["trainings"])],
                   "rule_names_unknown_family", "Training limit", "authority"),
        "unread": ([rule("Long-term deal", "term_discount", {"min_months": 36, "discount_pct": "5"}, skus=[s["plat"]])],
                   "rule_does_not_read", "Long-term deal", "area"),
        "clash": ([rule("Add-on base", "requires", {"all_of": [s["pro"]]}, skus=[s["addon"]]),
                   rule("Add-on bar", "excludes", {"skus": [s["pro"]]}, skus=[s["addon"]])], "rules_contradict", s["addon"], "allot"),
        "retired": ([rule("Reporting pack", "package", {"items": [{"sku": s["plat"], "quantity": "1"},
                                                                  {"sku": "OLD-REPORTS", "quantity": "1"}], "discount_percent": "5"})],
                    "inactive_in_bundle", "Reporting pack", "launch")}
    tiered = {"dear": "seat", "twice": "use", "gap": "use", "same-from": "plat", "rising": "plat"}
    names, taken, chosen = list(plants), set(), []
    r.shuffle(names)
    for n in names:
        if tiered.get(n) not in taken or n not in tiered:  # one tier fault per product, or they hide each other
            taken.add(tiered.get(n))
            chosen.append(n)
    d.write_csv("hygiene/products.csv", list(home[0]), home + extra)
    cols = ["name", "kind", "skus", "families", "priority", "active", "starts_on", "ends_on", "config"]
    d.write_csv("hygiene/rules.csv", cols, [limit] + [x for n in chosen for x in plants[n][0]])
    # the near misses
    ok_rules = [limit, rule("Seat volume", "volume_tier", tiers((1, seat), (100, seat * Decimal("0.8"))), skus=[s["seat"]]),
                rule("Meter bands", "volume_tier", tiers((1, Decimal(by[s["use"]]["list_price"])),
                                                         (1001, Decimal(by[s["use"]]["list_price"]) * Decimal("0.9")), mode="graduated"),
                     skus=[s["use"]]),
                rule("Autumn term", "term_discount", {"min_months": 24, "discount_percent": "5"}, skus=[s["plat"]],
                     starts_on="2026-09-01", ends_on=d.as_of),
                rule("Floor", "margin_floor", {"min_percent": "20"}, families=[by[s["plat"]]["family"]])]
    even = [dict(x) for x in home]
    next(x for x in even if x["sku"] == s["train"])["cost"] = by[s["train"]]["list_price"]
    d.write_csv("hygiene/products_ok.csv", list(home[0]), even)
    d.write_csv("hygiene/rules_ok.csv", cols, ok_rules)
    run_ = "x-hygiene"
    d.job(run_, [d.node(n, "catalogue_check.ts", "--catalogue", f"{X}hygiene/products{f}.csv", "--rules", f"{X}hygiene/rules{f}.csv",
                        "--as-of", "{as_of}", "--out", "{run}/" + n, stdout=n + ".json") for n, f in (("planted", ""), ("quiet", "_ok"))])

    def find(tag, check, subject, wiki, note=""):
        loc = {"kind": "json_find", "pointer": "/findings", "match": {"check": check}}
        if subject:
            loc["regex"] = {"subject": subject}
        d.check(run_, tag, "recall", "catalogue_" + check, "planted/catalogue_check.json", loc, wiki=wiki, note=note)
    for n in chosen:
        find(n, *plants[n][1:])
    find("blank", "no_list_price", "NEW-ASSIST", "launch", "on sale before it has a price")
    find("dup", "duplicate_sku", s["sup"], "launch")
    find("loss", "cost_above_list", "LOSS-LEADER", "allot")
    d.check(run_, "zero", "recall", "catalogue_zero_price", "planted/catalogue_check.json",
            {"kind": "json_find", "pointer": "/findings", "match": {"subject": "NEW-VAULT"}}, wiki="launch",
            note="an active product at 0: the wiki's 'zero or manual price' signal")
    d.check(run_, "quiet", "decoy", "catalogue_clean", "quiet/catalogue_check.json", {"kind": JSON, "pointer": "/findings/0"}, False,
            requires={"kind": JSON, "pointer": "/findings"}, wiki="area",
            note="tier exactly at the limit, a rule on its last day, cost equal to list, bands from 1")


def catalogue_edits(d):
    s, cur = d.sku, d.home
    seat, plat = d.price[("seat", cur)], d.price[("plat", cur)]
    sso = nice(plat * Decimal("0.08"), cur)
    good = [{"action": "add_product", "product": {"sku": "AUDIT-TRAIL", "name": "Audit trail", "family": "addons", "unit": "year",
                                                  "list_price": dec(sso), "billing": "recurring", "currency": cur}},
            {"action": "update_product", "sku": s["seat"], "currency": cur, "set": {"list_price": dec(seat * 2)}},
            {"action": "update_rule", "name": f"Volume price {cur}", "set": {"config": {"currency": cur, "mode": "volume", "tiers": [
                {"from": "1", "unit_price": dec(seat * 2)}, {"from": "20", "unit_price": dec(seat * Decimal("1.8"))}]}}},
            {"action": "set_discount_limit", "name": "Add-on limit", "max_percent": "5", "families": ["addons"]}]
    bad = {"formula": [{"action": "add_product", "product": {"sku": "X-1", "name": '=HYPERLINK("http://x.example","Open")', "family": "addons",
                                                            "list_price": "10", "unit": "year", "billing": "recurring", "currency": cur}}],
           "at-sign": [{"action": "update_product", "sku": s["plat"], "currency": cur, "set": {"description": "@SUM(A1:A9)"}}],
           "duplicate": [{"action": "add_product", "product": {"sku": s["plat"], "name": "Second platform", "family": "platform",
                                                               "list_price": "10", "unit": "year", "billing": "recurring", "currency": cur}}],
           "in-use": [{"action": "remove_product", "sku": s["seat"], "currency": c} for c in d.currencies],
           "last-fails": good[:1] + [{"action": "remove_rule", "name": "No such rule"}]}
    args = ["--catalogue", X + "products.csv", "--rules", X + "rules_base.csv"]
    d.write_json("edits/good.json", {"changes": good})
    q = d.quote("edited", "First order on the new price list", lines=[{"sku": "AUDIT-TRAIL", "quantity": "1", "discount_percent": "5"},
                                                                      {"role": "seat", "quantity": "20"}, {"role": "plat", "quantity": "1"}])
    d.write_json("quotes/edited.json", q)
    steps = [d.node("edit", "catalogue_edit.ts", *args, "--changes", X + "edits/good.json", "--as-of", "{as_of}", "--out", "{run}/book",
                    stdout="edit.json"),
             d.price_step("{run}/book/price_rules.csv", X + "quotes/edited.json", cat="{run}/book/products.csv"),
             d.node("again", "catalogue_edit.ts", *args, "--changes", X + "edits/good.json", "--as-of", "{as_of}", "--out", "{run}/book",
                    ok=(0, 1), stdout="again.json")]
    for name, changes in bad.items():
        d.write_json(f"edits/{name}.json", {"changes": changes})
        steps.append(d.node(name, "catalogue_edit.ts", *args, "--changes", f"{X}edits/{name}.json", "--as-of", "{as_of}", "--out",
                            "{run}/" + name, ok=(0, 1), stdout=name + ".json"))
    run_ = "x-edits"
    d.job(run_, steps)
    rows = [dict(x, **({"list_price": dec(seat * 2)} if x["sku"] == s["seat"] and x["currency"] == cur else {})) for x in d.rows]
    rows.append({**good[0]["product"], "active": True, "cost": ""})
    rules = [({**x, "config": good[2]["set"]["config"]} if x["name"] == f"Volume price {cur}" else x) for x in d.books["base"]]
    rules.append(rule("Add-on limit", "discount_limit", {"max_percent": "5"}, families=["addons"]))
    p = O.price_quote(rows, rules, q)
    d.status(run_, p["status"], "edited_price_book", "recall", "priced from the edited files", "launch")
    d.value(run_, "tcv", "edited_price_book_tcv", PRICED, "/priced/totals/tcv_minor", O.minor(p["tcv"], cur), wiki="launch")
    d.value(run_, "applied", "edits_applied", "edit.json", "/applied", "4", wiki="launch")
    for name in [*bad, "again"]:
        d.check(run_, name, "robust", "edit_refused", name + ".json", {"kind": JSON, "pointer": "/error", "regex_value": "."},
                wiki="launch", note={"again": "will not write over the book without --force", "last-fails": "all or nothing"}.get(name, name))


def template_tools(d):
    run_ = "x-templates"
    good = [{"action": "set_template", "name": "Partner order form"},
            {"action": "add_clause", "heading": "Partner of record", "text": "The partner named in this order is the customer's first contact."},
            {"action": "set_pricing", "columns": ["description", "quantity", "unit_price", "discount", "total"], "show_discount_total": True},
            {"action": "add_signer", "slug": "partner", "name": "Partner", "kind": "signer", "step": 2, "label": "Partner",
             "lines": ["name", "signature", "date"]}]
    d.write_json("templates/good.json", {"changes": good})
    d.write_json("templates/no-total.json", {"changes": [{"action": "set_pricing", "columns": ["description", "quantity"]}]})
    d.write_json("templates/no-signer.json", {"changes": [{"action": "remove_signer", "slug": "client"},
                                                          {"action": "remove_signer", "slug": "provider"}]})
    d.write_json("templates/lint.json", {"require_for": ["order_form", "partner_form"]})
    q = d.quote("partner", "Sold with a partner", lines=[{"role": "plat", "quantity": "1"}, {"role": "seat", "quantity": "15"}])
    q["template"] = "order_form"
    d.write_json("quotes/partner.json", q)
    t, e = "{run}/partner_form.json", "{run}/edited.json"
    d.job(run_, [
        d.node("new", "template.ts", "new", "--from", "order_form", "--slug", "partner_form", "--name", "Partner form", "--out", t),
        d.node("new-again", "template.ts", "new", "--from", "order_form", "--slug", "partner_form", "--name", "Partner form", "--out", t,
               ok=(0, 1), stdout="new_again.json"),
        d.node("edit", "template.ts", "edit", "--template", t, "--changes", X + "templates/good.json", "--out", e, stdout="edit.json"),
        d.node("show", "template.ts", "show", "--template", e, stdout="show.json"),
        d.node("no-total", "template.ts", "edit", "--template", t, "--changes", X + "templates/no-total.json", "--out", "{run}/bad1.json",
               ok=(0, 1), stdout="no_total.json"),
        d.node("no-signer", "template.ts", "edit", "--template", t, "--changes", X + "templates/no-signer.json", "--out",
               "{run}/bad2.json", ok=(0, 1), stdout="no_signer.json"),
        d.node("preview", "template.ts", "preview", "--template", e, "--catalogue", X + "products.csv", "--rules", X + "rules_base.csv",
               "--quote", X + "quotes/partner.json", "--out", "{run}/preview", stdout="preview.json"),
        d.node("sign-preview", "sign.ts", "--document", "{run}/preview", "--role", "client", "--name", "A B", "--email", "a@b.example",
               "--now", "2026-12-02T09:00:00Z", "--out", "{run}/signed", ok=(0, 1), stdout="sign_preview.json"),
        d.price_step("base", X + "quotes/partner.json"),
        d.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out", "{run}/document"),
        d.node("lint", "lint.ts", "--document", "{run}/document", "--party", q["customer"]["name"], stdout="lint.json"),
        d.node("lint-party", "lint.ts", "--document", "{run}/document", "--party", "Somebody Else Holdings", ok=(0, 1),
               stdout="lint_party.json"),
        d.tool("draft", "copy", "--src", "{run}/document", "--dst", "{run}/draft", "--file", "document.md", "--append", "Delivery date: TBD"),
        d.node("lint-draft", "lint.ts", "--document", "{run}/draft", ok=(0, 1), stdout="lint_draft.json")])
    p = d.priced("partner", q, "base")

    def refuse(tag, file, note):
        d.check(run_, tag, "robust", "template_refused", file, {"kind": JSON, "pointer": "/error", "regex_value": "."}, note=note)
    refuse("overwrite", "new_again.json", "no --force")
    refuse("no-total", "no_total.json", "a price table keeps its total column")
    refuse("no-signer", "no_signer.json", "the last signer stays")
    refuse("preview-sign", "sign_preview.json", "a preview is not for signature")
    d.check(run_, "slug", "recall", "template_edited", "show.json", {"kind": JSON, "pointer": "/name", "equals": "Partner order form"})
    d.check(run_, "signer", "recall", "template_signer_added", "show.json",
            {"kind": "json_find", "pointer": "/roles", "match": {"slug": "partner", "step": 2}})
    d.check(run_, "clean", "decoy", "template_problems", "show.json", {"kind": JSON, "pointer": "/problems/0"}, False,
            requires={"kind": JSON, "pointer": "/problems"})
    d.check(run_, "banner", "recall", "preview_marked", "preview/preview.md", {"kind": "text", "regex": "Preview: not for signature"})
    d.check(run_, "clause", "recall", "template_clause_added", "preview/preview.md", {"kind": "text", "regex": "Partner of record"})
    digits = O.minor(p["tcv"], d.home)
    d.check(run_, "preview-tcv", "numeric", "preview_priced", "preview.json",
            {"kind": JSON, "pointer": "/totals/tcv"}, {"value": float(p["tcv"]), "rel_tol": 0.005}, note=f"{digits} minor units")
    d.check(run_, "lint", "decoy", "lint_clean", "lint.json", {"kind": JSON, "pointer": "/ok", "equals": True})
    d.check(run_, "lint-party", "recall", "lint_party_missing", "lint_party.json", {"kind": JSON, "pointer": "", "regex_value": "(?i)party"},
            note="the named party is not on the paper")
    d.check(run_, "lint-party-code", "recall", "lint_exit_code", "run.json",
            {"kind": "json_find", "pointer": "/steps", "match": {"step": "lint-party", "exit_code": 1, "traceback": False}})
    d.check(run_, "lint-draft", "recall", "lint_placeholder", "lint_draft.json", {"kind": JSON, "pointer": "", "regex_value": "TBD"},
            wiki="launch")


def calculator(d):
    r, cur = d.rng("calc"), d.home
    seat = d.price[("seat", cur)]
    qty = r.randrange(d.t1 + 3, d.t2 - 3)
    tier = O.rnd(seat * Decimal("0.92"), O.digits(cur))
    gross = tier * qty
    total, _ = round_total(gross, cur, range(880, 996, 7))
    pct = O.derive_percent([gross], total, cur)
    # year 3 of 36 months: tier price uplifted twice
    up = O._price(tier, 2, d.uplift, 1, cur)
    sku = ["--sku", d.sku["seat"], "--catalogue", X + "products.csv", "--rules", X + "rules_base.csv", "--currency", cur, "--quantity"]
    start = ["--start-on", "2027-02-01"]
    run_ = "x-calc"
    cases = {"forward": ["--unit-price", dec(seat), "--currency", cur, "--quantity", "150", "--discount", "12.5"],
             "amount": ["--unit-price", dec(seat), "--currency", cur, "--quantity", "100", "--discount-amount", dec(seat * 7)],
             "reverse": [*sku, str(qty), *start, "--total", dec(total)],
             "year3": [*sku, str(qty), "--year", "3", "--term-months", "36", *start, "--discount", "0"],
             "top-tier": [*sku, str(d.t2), *start, "--discount", "0"],
             "undated": [*sku, str(qty), "--discount", "0"],
             "both": ["--unit-price", "10", "--quantity", "5", "--discount", "5", "--total", "40"],
             "above": ["--unit-price", "10", "--quantity", "5", "--total", "60"],
             "negative": ["--unit-price", "10", "--quantity", "-5", "--discount", "5"],
             "words": ["--unit-price", "ten", "--quantity", "5", "--discount", "5"]}
    d.job(run_, [d.node(n, "calc.ts", *a, stdout=n + ".json", ok=(0, 1)) for n, a in cases.items()])
    net = {"forward": O.rnd(O.F(seat) * 150 * O.F("0.875"), O.digits(cur)), "amount": seat * 93, "reverse": total,
           "year3": O.rnd(up * qty, O.digits(cur)),
           "top-tier": O.rnd(O.rnd(seat * Decimal("0.74"), O.digits(cur)) * d.t2, O.digits(cur))}
    for name, x in net.items():
        d.value(run_, name, "calculator_net", name + ".json", "/net_minor", O.minor(x, cur))
    d.value(run_, "amount-pct", "calculator_percent", "amount.json", "/discount_percent", "7")
    d.value(run_, "reverse-pct", "calculator_percent", "reverse.json", "/discount_percent", dec(pct), note="the tier price, then the total")
    d.check(run_, "tier-approval", "recall", "calculator_approval", "top-tier.json",
            {"kind": JSON, "pointer": "/approval/needed", "equals": True}, wiki="matrix", note="26% off list through the tier alone")
    d.check(run_, "no-approval", "decoy", "calculator_approval", "year3.json",
            {"kind": JSON, "pointer": "/approval/needed", "equals": False}, wiki="matrix", note="uplift hides no discount and makes none")
    d.check(run_, "undated", "recall", "calculator_rule_skipped", "undated.json",
            {"kind": "json_find", "pointer": "/rules_skipped", "match": {"name": "Autumn promotion"}})
    for name in ("both", "above", "negative", "words"):
        d.check(run_, name, "robust", "calculator_refused", name + ".json", {"kind": JSON, "pointer": "/error", "regex_value": "."})
    d.check(run_, "trace", "robust", "no_traceback", "run.json", {"kind": "exit_code", "code": 0})


def hostile(d):
    """Broken and hostile quote files: a JSON error or a quote with status problems, never a crash and never a price."""
    base = d.quote("hostile", "Hostile input", lines=[{"role": "plat", "quantity": "1"}, {"role": "seat", "quantity": "20"}])

    def made(**over):
        q = json.loads(json.dumps(base))
        for k, v in over.items():
            if v is None:
                q.pop(k, None)
            else:
                q[k] = v
        return q

    def line(**over):
        return made(lines=[{"sku": d.sku["seat"], "quantity": "20", **over}])
    cases = {"neg-qty": line(quantity="-5"), "neg-price": line(unit_price="-1"), "nan-text": line(quantity="NaN"),
             "infinite": line(quantity="Infinity"), "exponent": line(quantity="1e9"), "huge": line(quantity="9" * 40),
             "commas": line(quantity="1,2,0,0,0"), "formula": line(quantity="=2+3"), "over-100": line(discount_percent="101"),
             "both": line(discount_percent="5", total="100"), "above-gross": line(total="999999999"), "unknown-key": line(qty="4"),
             "no-currency": made(currency=None), "no-lines": made(lines=None), "zero-term": made(term_months=0),
             "long-term": made(term_months=18, lines=None, years=d.years([{"sku": d.sku["seat"], "quantity": "5"}])),
             "no-such-day": made(start_on="2027-02-30"), "odd-billing": made(billing={"frequency": "fortnightly"}),
             "odd-days": made(billing={"frequency": "annual", "net_days": 400}), "not-a-list": made(lines={"sku": "SEAT"}),
             "reserved": made(values={**base["values"], "tcv": "1"})}
    names = list(cases)
    d.rng("hostile").shuffle(names)
    always = ["neg-qty", "no-currency", "nan-text", "huge", "formula", "no-lines"]
    names = sorted(always + [n for n in names if n not in always][:6])
    raw = {"raw-nan": json.dumps(line()).replace('"20"', "NaN"), "cut-short": json.dumps(base)[:200], "empty": ""}
    for n in names:
        d.write_json(f"hostile/{n}.json", cases[n])
    for n, text in raw.items():
        d.write(f"hostile/{n}.json", text)
    d.write("hostile/no_price_column.csv", "sku,name\nA,B\n")
    run_ = "x-hostile"
    steps = [d.price_step("base", f"{X}hostile/{n}.json", out="out-" + n, name=n, stdout=n + ".json", ok=(0, 1)) for n in [*names, *raw]]
    good = X + "quotes/target.json"
    steps += [d.price_step("base", X + "hostile/not_there.json", out="o1", name="no-file", stdout="no-file.json", ok=(0, 1)),
              d.price_step("base", good, out="o2", name="bad-columns", stdout="bad-columns.json", ok=(0, 1), cat="hostile/no_price_column.csv"),
              d.node("doc-unpriced", "document.ts", "--quote", good, "--out", "{run}/o3", ok=(0, 1), stdout="doc-unpriced.json"),
              d.node("verify-nothing", "verify.ts", "--signed", "{run}/nothing", ok=(0, 1), stdout="verify-nothing.json"),
              d.price_step("base", good, out="o4", name="bad-change", stdout="bad-change.json", ok=(0, 1),
                           extra=["--changes", X + "hostile/change.json"])]
    d.write_json("hostile/change.json", {"changes": [{"action": "set_discount", "discount_percent": "5"},
                                                     {"action": "update_line", "sku": "NOT-THERE", "set": {"quantity": "2"}}]})
    d.job(run_, steps)
    for s in steps:
        n = s["name"]
        d.check(run_, n, "robust", "hostile_input", n + ".json",
                {"kind": JSON, "pointer": "", "regex_value": r'"error": "[^"]|"status": "problems"'}, note=n)
        d.check(run_, n + "-trace", "robust", "hostile_no_traceback", "run.json",
                {"kind": "json_find", "pointer": "/steps", "match": {"step": n, "traceback": False}})
    # formula text in a customer's name is data: printed as text, never refused, never live
    q = made(customer={**base["customer"], "name": "=HYPERLINK Holdings {{seller_name}} <b>AB</b>"})
    d.write_json("quotes/inject.json", q)
    d.job("x-inject", [d.price_step("base", X + "quotes/inject.json"),
                       d.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out", "{run}/document")])
    d.status("x-inject", "ready", "injected_name", "robust", "markup in a name is only text")
    d.check("x-inject", "inert", "decoy", "injected_markup_live", "document/document.html", {"kind": "text", "regex": "<b>AB</b>"}, False,
            requires={"kind": "text", "regex": "HYPERLINK Holdings"})
    d.check("x-inject", "no-fill", "decoy", "injected_variable_filled", "document/document.html",
            {"kind": "text", "regex": "HYPERLINK Holdings " + d.c["name"]}, False, requires={"kind": "text", "regex": "HYPERLINK Holdings"})
    # typed changes, applied in order
    run_ = "x-changes"
    d.write_json("changes/in_words.json", {"changes": [
        {"action": "set_years", "count": 3}, {"action": "add_lines", "lines": [{"sku": d.sku["addon"], "quantity": "2"}]},
        {"action": "set_discount", "year": "Year 2", "sku": d.sku["plat"], "discount_percent": "12"},
        {"action": "set_line_total", "year": "Year 1", "sku": d.sku["seat"], "total": dec(d.price[("seat", d.home)] * 18)},
        {"action": "remove_line", "year": "Year 3", "sku": d.sku["addon"]},
        {"action": "set_billing", "billing": {"frequency": "semiannual", "timing": "arrears", "net_days": 14}},
        {"action": "set_values", "values": {"payment_terms": None, "billing_frequency": None}}]})
    d.write_json("quotes/changes.json", base)
    after = made(term_months=36, lines=None, billing={"frequency": "semiannual", "timing": "arrears", "net_days": 14}, years=d.years(
        *[[dict(x) for x in base["lines"]] + [{"sku": d.sku["addon"], "quantity": "2"}] for _ in range(3)]))
    after["years"][1]["lines"][0]["discount_percent"] = "12"
    after["years"][0]["lines"][1]["total"] = dec(d.price[("seat", d.home)] * 18)
    after["years"][2]["lines"].pop()
    p = d.priced("changes", after, "base")
    d.job(run_, [d.price_step("base", X + "quotes/changes.json", extra=["--changes", X + "changes/in_words.json"]),
                 d.tool("add-up", "add-up", "--schedule", "{run}/quote/invoice_schedule.csv", "--out", "{run}/schedule_sum.json")])
    d.status(run_, p["status"], "changes_in_words", "recall", "seven changes in order")
    d.value(run_, "applied", "changes_applied", PRICED, "/changes_applied", "7")
    d.money(run_, after, p, "changes_in_words")
