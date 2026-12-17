"""Independent pricing oracle for the cohort 3 CPQ scenarios.

Written in Decimal from skills/revops-cpq/references/method.md ("The engine", "Money", "Rule kinds", "The quote file",
"Approver tiers", "Deal process") and ordinary commercial arithmetic. It never runs or ports the skill's code.

Readings taken where method.md leaves room (each listed in the findings file):
  R1  a part year is "cut to the part the line covers, then rounded as in step 3", and step 3 rounds to two decimals
      more than the minor unit "or than the starting price when that has more". The starting price of that second
      rounding may be read as the uplifted price (our reading), as the price before the uplift, or the two roundings
      as one. All three are priced; `exact` is False where they give different totals (a cent on a large line).
  R2  "each contract year's recurring total is spread": the schedule cuts the sum of the lines that start together.
      The cut per printed line (each graduated band is one) is computed too; an invoice is `exact` only where both agree.
  R3  a bundle's discount applies to the lines of the bundle's own SKUs.
  R4  a usage commitment is recurring (Shared definitions, 4), so ACV and the effective discount include it; it is the
      year's committed quantity, so proration does not cut it.
  R5  an upgrade credit uses the catalogue list price, not the uplifted one.
  R7  a line that starts inside a billing period is first invoiced on its own start date (in advance), for the days
      left of that period. The text does not say so (it only says "by days in the period a line starts inside"), so the
      number of invoices is not graded there.
  R6  when discount and list are the same unit price, cent rounding of the line total alone is never "above the limit"
      ("A discount exactly at the limit needs no approval").
"""
from __future__ import annotations

import calendar
import re
from datetime import date, datetime, timedelta
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction

ZERO_DIGIT = {"JPY", "KRW", "VND", "CLP", "ISK", "UGX", "XAF", "XOF", "PYG", "RWF", "GNF", "KMF", "VUV", "XPF", "BIF",
              "DJF", "HUF", "TWD"}
THREE_DIGIT = {"KWD", "BHD", "OMR", "JOD", "IQD", "LYD", "TND"}
PERIOD_MONTHS = {"monthly": 1, "quarterly": 3, "semiannual": 6, "annual": 12}
RANKS = [(3, ("cfo", "chief financial officer", "ceo", "chief executive officer")),
         (2, ("vp", "vice president", "head of sales", "cro", "chief revenue officer", "chief sales officer")),
         (1, ("manager", "sales manager", "director"))]


def digits(currency):
    return 0 if currency in ZERO_DIGIT else 3 if currency in THREE_DIGIT else 2


def D(x):
    return x if isinstance(x, Decimal) else Decimal(str(x))


def rnd(x, places, mode=ROUND_HALF_UP):
    """Half away from zero (Decimal's ROUND_HALF_UP) to `places` decimals; x is a Decimal or a Fraction."""
    with localcontext() as ctx:
        ctx.prec = 60
        if isinstance(x, Fraction):
            scaled = x * 10 ** places
            sign = -1 if scaled < 0 else 1
            n, d = abs(scaled.numerator), scaled.denominator
            q = n // d if mode == ROUND_DOWN else (2 * n + d) // (2 * d)
            return Decimal(sign * q).scaleb(-places)
        return D(x).quantize(Decimal(1).scaleb(-places), rounding=mode)


def F(x):
    return Fraction(D(x))


def minor(x, currency):
    return str(int(D(x).scaleb(digits(currency))))


def text(x):
    """A decimal without exponent or trailing zeros."""
    s = format(D(x), "f")
    return (s.rstrip("0").rstrip(".") if "." in s else s) or "0"


def add_months(d, n):
    m0 = d.month - 1 + n
    y, m = d.year + m0 // 12, m0 % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def rank(title):
    t = str(title or "").lower()
    return next((r for r, names in RANKS if t in names or (r == 2 and t.startswith("vp "))), 0)


def places(x):
    return max(0, -D(x).normalize().as_tuple().exponent)


# ------------------------------------------------------------------ rules

def conditions_hold(rule, quote):
    """applies_when: every condition holds; a quote that does not say: a limit applies, a discount is not given."""
    when = rule["config"].get("applies_when") or {}
    silent_ok = rule["kind"] == "discount_limit"
    freq = when.get("billing_frequency")
    if freq:
        said = (quote.get("billing") or {}).get("frequency")
        if said is None and not silent_ok:
            return False
        if said is not None and said not in freq:
            return False
    for field, allowed in (when.get("customer") or {}).items():
        said = quote["customer"].get(field)
        if said in (None, ""):
            if not silent_ok:
                return False
        elif str(said).strip().lower() not in [str(a).lower() for a in allowed]:
            return False
    return True


def live_rules(rules, quote):
    out = []
    for r in rules:
        if r.get("active") is False:
            continue
        start = quote.get("start_on")
        if (r.get("starts_on") or r.get("ends_on")) and not start:
            continue
        if r.get("starts_on") and start < r["starts_on"] or r.get("ends_on") and start > r["ends_on"]:
            continue
        if r["config"].get("currency", quote["currency"]) != quote["currency"]:
            continue
        if conditions_hold(r, quote):
            out.append(r)
    return sorted(out, key=lambda r: (-int(r.get("priority") or 0), r["name"]))


def covers(rule, product):
    if not rule.get("skus") and not rule.get("families"):
        return True
    return product["sku"] in (rule.get("skus") or []) or product["family"] in (rule.get("families") or [])


# ------------------------------------------------------------------ pricing

def quote_years(quote):
    """[{label, key, months, lines, start, end (exclusive)}]"""
    term = int(quote["term_months"])
    start = date.fromisoformat(quote["start_on"]) if quote.get("start_on") else None
    n = -(-term // 12)
    given = quote.get("years") or [{"key": f"year_{i + 1}", "label": f"Year {i + 1}", "lines": quote["lines"]}
                                   for i in range(n)]
    if len(given) != n:
        raise ValueError("years do not match the term")
    return [{"key": y["key"], "label": y["label"], "lines": y["lines"], "index": i, "months": min(12, term - 12 * i),
             "start": start and add_months(start, 12 * i), "end": start and add_months(start, min(term, 12 * i + 12)),
             "full_end": start and add_months(start, 12 * i + 12)} for i, y in enumerate(given)]


def _share(quote, year, line):
    """The part of the contract year a recurring line covers (a Fraction)."""
    mode = quote.get("proration")
    if not mode:
        return Fraction(1)
    begin = date.fromisoformat(line["starts_on"]) if line.get("starts_on") else year["start"]
    if mode == "daily":
        return Fraction((year["end"] - begin).days, (year["full_end"] - year["start"]).days)
    skipped = 0
    while add_months(year["start"], skipped) < begin:
        skipped += 1
    return Fraction(year["months"] - skipped, 12)


READINGS = ("restart", "same", "once")  # R1


def _price(base, year_index, uplift, share, currency, reading="restart"):
    """Uplift compounded, rounded to two decimals past the minor unit (or past the price's own), then prorated."""
    base = D(base)
    keep = max(digits(currency), places(base)) + 2
    p = F(base)
    if uplift is not None and year_index:
        p *= (1 + F(uplift) / 100) ** year_index
        if reading != "once":
            p = F(rnd(p, keep))
    if share != 1:
        if reading == "restart":
            keep = max(digits(currency), places(rnd(p, 12))) + 2
        p *= share
    return rnd(p, keep) if p != F(base) else base


def derive_percent(gross_parts, total, currency):
    """The fewest decimals (0 to 6) whose net, rounded per band, equals the total; nearest the exact ratio."""
    gross = sum((g for g in gross_parts), Decimal(0))
    ratio = (F(gross) - F(total)) / F(gross) * 100
    dg = digits(currency)
    for k in range(7):
        base = rnd(ratio, k, ROUND_DOWN)
        step = Decimal(1).scaleb(-k)
        hits = [c for c in (base - step, base, base + step) if 0 <= c <= 100 and
                sum(rnd(F(g) * (1 - F(c) / 100), dg) for g in gross_parts) == D(total)]
        if hits:
            return min(hits, key=lambda c: abs(F(c) - ratio))
    return None


def price_quote(products, rules, quote, reading="restart"):
    cur, dg = quote["currency"], digits(quote["currency"])
    book = {p["sku"]: p for p in products if p["currency"] == cur}
    everywhere = {p["sku"] for p in products}
    live = live_rules(rules, quote)
    kinds = {}
    for r in live:
        kinds.setdefault(r["kind"], []).append(r)
    term = int(quote["term_months"])
    out = {"currency": cur, "years": [], "approvals": [], "problems": [], "missing": [], "lines": []}
    one_time = recurring = cat_list = Decimal(0)
    cost_net = cost_sum = Decimal(0)
    for y in quote_years(quote):
        net_year = Decimal(0)
        present, counts = set(quote.get("owned_skus") or []), {}
        for ln in y["lines"]:
            if D(ln["quantity"]) > 0:
                present.add(ln["sku"])
                counts[ln["sku"]] = counts.get(ln["sku"], Decimal(0)) + D(ln["quantity"])
        bought = set(counts)
        bundles = [r for r in kinds.get("bundle", []) if set(r["config"]["skus"]) <= bought]
        spend = Decimal(0)
        spend_rule = (kinds.get("spend_discount") or [None])[0]
        for ln in y["lines"]:
            p = book.get(ln["sku"])
            if spend_rule and p and p["billing"] != "one_time" and covers(spend_rule, p):
                spend += D(ln["quantity"]) * D(p["list_price"])
        for ln in y["lines"]:
            p, qty = book.get(ln["sku"]), D(ln["quantity"])
            if p is None:
                if ln["sku"] in everywhere:
                    out["problems"].append(("no_price_in_currency", ln["sku"]))
                    continue
                if not (ln.get("description") and ln.get("unit_price") is not None):
                    out["problems"].append(("unknown_sku", ln["sku"]))
                    continue
            billing = p["billing"] if p else "one_time" if ln.get("one_time") else "recurring"
            if billing == "usage":
                for field in ("overage_unit_price", "unused_commitment"):
                    if ln.get(field) in (None, ""):
                        out["missing"].append((ln["sku"], field))
            agreed = ln.get("unit_price") is not None
            share = _share(quote, y, ln) if billing == "recurring" else Fraction(1)
            if billing == "recurring" and y["months"] < 12 and not quote.get("proration"):
                if agreed:
                    share = Fraction(y["months"], 12)
                elif p:
                    out["problems"].append(("part_year", ln["sku"]))
            up = next((r for r in kinds.get("year_uplift", []) if p and covers(r, p)), None)
            upp = up["config"]["percent"] if up else None
            tier = None if agreed or not p else next((r for r in kinds.get("volume_tier", []) if covers(r, p)), None)
            auto = Decimal(0)
            bands = [(qty, D(ln["unit_price"]) if agreed else D(p["list_price"]))]
            if tier:
                tiers = [(D(t["from"]), t) for t in tier["config"]["tiers"]]
                if tier["config"].get("mode", "volume") == "volume":
                    by_then = sum(D(o["quantity"]) for o in y["lines"] if o["sku"] == ln["sku"]
                                  and (o.get("starts_on") or "") <= (ln.get("starts_on") or "")) if ln.get("starts_on") \
                        else qty
                    reached = [t for f, t in tiers if f <= by_then]
                    if reached:
                        bands = [(qty, D(reached[-1].get("unit_price", p["list_price"])))]
                        auto += D(reached[-1].get("discount_percent", 0))
                else:
                    bands, below = [], Decimal(0)
                    for i, (f, t) in enumerate(tiers):
                        top = tiers[i + 1][0] - 1 if i + 1 < len(tiers) else None
                        take = max(Decimal(0), (qty if top is None else min(qty, top)) - below)
                        if take:
                            bands.append((take, D(t["unit_price"])))
                        below = top if top is not None else below
            if not agreed:
                bands = [(q, _price(u, y["index"], upp, share, cur, reading)) for q, u in bands]
            if p:
                if spend_rule and billing != "one_time" and covers(spend_rule, p):
                    hit = [t for t in spend_rule["config"]["tiers"] if D(t["from"]) <= spend]
                    auto += D(hit[-1]["discount_percent"]) if hit else 0
                terms = [r for r in kinds.get("term_discount", []) if covers(r, p) and r["config"]["min_months"] <= term]
                if terms:
                    longest = max(r["config"]["min_months"] for r in terms)
                    auto += D(next(r for r in terms if r["config"]["min_months"] == longest)["config"]["discount_percent"])
                auto += sum((D(b["config"].get("discount_percent", 0)) for b in bundles if p["sku"] in b["config"]["skus"]),
                            Decimal(0))
                if ln.get("package"):
                    auto += sum((D(r["config"].get("discount_percent", 0)) for r in kinds.get("package", [])
                                 if r["name"] == ln["package"]), Decimal(0))
            disc = min(auto, Decimal(100))
            gross_parts = [rnd(q * u, dg) for q, u in bands]
            if ln.get("discount_percent") is not None:
                disc = D(ln["discount_percent"])
            elif ln.get("total") is not None:
                disc = derive_percent([q * u for q, u in bands], D(ln["total"]), cur)
                if disc is None:
                    raise ValueError("no exact percentage for this total; choose another scenario number")
            nets = [rnd(F(q) * F(u) * (1 - F(disc) / 100), dg) for q, u in bands]
            net = sum(nets, Decimal(0))
            net_year += net
            row = {"year": y["label"], "sku": ln["sku"], "quantity": qty, "unit_prices": [u for _, u in bands],
                   "discount": disc, "gross": sum(gross_parts, Decimal(0)), "net": net, "parts": nets, "billing": billing,
                   "begins": date.fromisoformat(ln["starts_on"]) if ln.get("starts_on") else y["start"], "y": y["index"]}
            out["lines"].append(row)
            list_unit = _price(p["list_price"], y["index"], upp, share, cur, reading) if p else None
            if billing == "one_time":
                one_time += net
            else:
                recurring += net
                cat_unit = _price(p["list_price"], 0, None, share, cur, reading) if p else bands[0][1]
                cat_list += rnd(qty * cat_unit, dg)
            # approvals: discount limit
            limits = [r for r in kinds.get("discount_limit", []) if not p or covers(r, p)]
            if limits and p:
                strict = min(limits, key=lambda r: D(r["config"]["max_percent"]))
                if len(bands) == 1 and bands[0][1] == list_unit:
                    off, own = F(disc), True                                                                  # R6
                else:
                    # before either side is rounded to the cent: on a 25.46 line the cents alone move it by 0.01 of a point
                    base = F(qty) * F(list_unit)
                    off, own = (1 - sum(F(q) * F(u) for q, u in bands) * (1 - F(disc) / 100) / base) * 100 if base else Fraction(0), False
                if off > F(strict["config"]["max_percent"]):
                    band = next((b["approver"] for b in strict["config"].get("approvers", []) if off <= F(b["up_to"])), None)
                    out["approvals"].append({"year": y["label"], "sku": ln["sku"], "percent": text(disc) if own else None,
                                             "shown": format(rnd(off, 2), "f"), "approver": band, "rule": strict["name"],
                                             "basis": "discount" if own else "net_vs_list"})
            elif not p and any(r["kind"] == "discount_limit" for r in rules):
                out["approvals"].append({"year": y["label"], "sku": ln["sku"], "percent": "0", "shown": "0.00",
                                         "approver": "deal desk, after a product or engineering feasibility check",
                                         "basis": "custom_line"})
            # margin: cost for the same part as the price, never uplifted
            if p and p.get("cost") not in (None, ""):
                cost = rnd(F(qty) * F(p["cost"]) * share, dg)
                cost_net, cost_sum = cost_net + net, cost_sum + cost
                floors = [r for r in kinds.get("margin_floor", []) if covers(r, p)]
                if floors and net > 0:
                    floor = max(floors, key=lambda r: D(r["config"]["min_percent"]))
                    got = (1 - F(cost) / F(net)) * 100
                    short = F(floor["config"]["min_percent"]) - got
                    if short > 0:
                        out["approvals"].append({"year": y["label"], "sku": "margin:" + ln["sku"], "percent": None,
                                                 "shown": format(rnd(short, 2), "f"), "basis": "margin",
                                                 "approver": floor["config"].get("approver"), "rule": floor["name"]})
            # upgrade credit
            if ln.get("upgrade_from"):
                u = ln["upgrade_from"]
                rule = next((r for r in kinds.get("upgrade", []) if r["config"]["from_sku"] == u["sku"]
                             and r["config"]["to_sku"] == ln["sku"]), None)
                if not rule:
                    out["problems"].append(("no_upgrade_rule", ln["sku"]))
                else:
                    credit = F(book[u["sku"]]["list_price"]) * F(u.get("quantity", 1)) * F(u["remaining_months"]) / 12 \
                        * F(rule["config"].get("credit_percent", 100)) / 100
                    credit = min(rnd(rnd(credit, 6, ROUND_DOWN), dg), net)
                    net_year -= credit
                    one_time -= credit
                    out["lines"].append({**row, "sku": u["sku"], "net": -credit, "gross": -credit, "billing": "one_time",
                                         "credit": True})
        for b in bundles:
            for inc in b["config"].get("includes", []):
                if book[inc["sku"]]["billing"] != "one_time":
                    raise ValueError("a recurring free item is left out of the oracle")
                present.add(inc["sku"])
        for r in live:
            broken = _broken(r, y["lines"], book, present, counts)
            if broken and r["config"].get("level", "block") == "block":
                out["problems"].append((r["kind"], r["name"], y["label"]))
        out["years"].append({"label": y["label"], "net": net_year})
    for i, _ in enumerate(quote.get("special_terms") or []):
        out["approvals"].append({"year": "all", "sku": f"special_term:{i}", "percent": "0", "shown": "0.00",
                                 "basis": "special_term",
                                 "approver": "deal desk and finance (legal for a legal clause)"})
    promised = re.search(r"(?i)\b(guaranteed|risk-free)\b", (quote.get("values") or {}).get("use_case", ""))
    if quote.get("special_terms") or promised:   # owner's rule: wording the approved template lacks waits for legal as well
        out["approvals"].append({"year": "all", "sku": "legal_wording", "percent": "0", "shown": "0.00", "basis": "legal_wording",
                                 "approver": "Legal"})
    _payment_terms(kinds, quote, out)
    out["net"] = out["tcv"] = sum((y["net"] for y in out["years"]), Decimal(0))
    out["one_time"], out["recurring"] = one_time, recurring
    out["acv"] = rnd(F(recurring) * 12 / term, dg)
    out["catalogue_list"] = cat_list
    out["effective"] = format(rnd((1 - F(recurring) / F(cat_list)) * 100, 2), "f") if cat_list else None
    if out["effective"] == "-0.00":
        out["effective"] = "0.00"
    out["margin"] = {"net": cost_net, "cost": cost_sum,
                     "percent": format(rnd((1 - F(cost_sum) / F(cost_net)) * 100, 2), "f") if cost_net else None}
    if out["tcv"] < 0:
        out["problems"].append(("negative_total", ""))
    out["status"] = "problems" if out["problems"] else "missing_values" if out["missing"] else \
        "needs_approval" if out["approvals"] else "ready"
    out["schedule"] = invoice_schedule(quote, out["lines"]) if quote.get("billing") and quote.get("start_on") else None
    if reading == READINGS[0]:
        others = [price_quote(products, rules, quote, r) for r in READINGS[1:]]
        out["exact"] = all([ln["net"] for ln in o["lines"]] == [ln["net"] for ln in out["lines"]] for o in others)
    return out


def _broken(rule, lines, book, present, counts):
    c, kind = rule["config"], rule["kind"]
    if kind not in ("requires", "excludes", "quantity_rule"):
        return False
    subject = [s for s in counts if s in book and covers(rule, book[s])]
    if not subject:
        return False
    if kind == "requires":
        return not set(c.get("all_of", [])) <= present or bool(c.get("any_of")) and not set(c["any_of"]) & present
    if kind == "excludes":
        return bool(set(c["skus"]) & present)
    for s in subject:
        q = counts[s]
        if "min" in c and q < D(c["min"]) or "max" in c and q > D(c["max"]) or \
                "multiple_of" in c and q % D(c["multiple_of"]) or "match_sku" in c and q != counts.get(c["match_sku"], 0):
            return True
    return False


def _payment_terms(kinds, quote, out):
    rule, b = (kinds.get("payment_terms") or [None])[0], quote.get("billing")
    if rule and not b:
        out["problems"].append(("no_billing_terms", rule["name"]))
    if not rule or not b:
        return
    c, timing, days = rule["config"], b.get("timing", "advance"), int(b.get("net_days", 0))
    if "max_net_days" in c and days > c["max_net_days"] or "frequencies" in c and b["frequency"] not in c["frequencies"] \
            or "timing" in c and timing not in c["timing"]:
        out["approvals"].append({"year": "all", "sku": f"payment_terms:{b['frequency']}-{timing}-net{days}", "percent": "0",
                                 "shown": "0.00", "basis": "payment_terms", "approver": c.get("approver", "finance")})


# ------------------------------------------------------------------ invoices

def _cut(quote, groups, year, step, arrears):
    """{invoice date: amount} for one contract year; groups = {start date: [amounts]}. Arrears: the period's last day."""
    dg, start = digits(quote["currency"]), date.fromisoformat(quote["start_on"])
    bounds, m = [], 12 * year["index"]
    stop = m + year["months"]
    while m < stop:
        n = min(step, stop - m)
        bounds.append((add_months(start, m), add_months(start, m + n), n))
        m += n
    out = {(z - timedelta(days=1) if arrears else a): Decimal(0) for a, z, _ in bounds}
    total = Decimal(0)
    for begin, amounts in groups.items():
        parts = [(max(a, begin), z, Fraction(n) if begin <= a else Fraction(n) * Fraction((z - begin).days, (z - a).days))
                 for a, z, n in bounds if begin < z]
        whole = sum(w for _, _, w in parts)
        for x in amounts:
            total += x
            for a, z, w in parts:
                on = z - timedelta(days=1) if arrears else a
                out[on] = out.get(on, Decimal(0)) + rnd(F(x) * w / whole, dg, ROUND_DOWN)
    last = max(out)
    out[last] += total - sum(out.values(), Decimal(0))
    return out


def invoice_schedule(quote, lines):
    """[{on, due, amount, exact}] in date order. Arrears bill at the period's end: method.md does not say whether on
    the last day or the day after, so `on` is the last day and `on_alt` the day after."""
    b, cur = quote["billing"], quote["currency"]
    arrears, upfront = b.get("timing", "advance") == "arrears", b["frequency"] == "upfront"
    merged, split, mid = {}, {}, set()
    for year in quote_years(quote):
        mine = [ln for ln in lines if ln["y"] == year["index"]]
        groups = {}
        for ln in mine:
            if ln["billing"] == "one_time":
                for book in (merged, split):
                    book[ln["begins"]] = book.get(ln["begins"], Decimal(0)) + ln["net"]
            elif upfront:
                first = date.fromisoformat(quote["start_on"])
                for book in (merged, split):
                    book[first] = book.get(first, Decimal(0)) + ln["net"]
            else:
                groups.setdefault(ln["begins"], []).extend(ln["parts"])
        if not groups:
            continue
        step = PERIOD_MONTHS[b["frequency"]]
        together = _cut(quote, {k: [sum(v, Decimal(0))] for k, v in groups.items()}, year, step, arrears)
        for book, parts in ((merged, together), (split, _cut(quote, groups, year, step, arrears))):
            for on, x in parts.items():
                book[on] = book.get(on, Decimal(0)) + x
        if not arrears:
            periods = {add_months(date.fromisoformat(quote["start_on"]), 12 * year["index"] + m) for m in range(0, year["months"], step)}
            mid |= set(groups) - periods
    out, carry = [], Decimal(0)
    for on in sorted(merged):
        amount = merged[on] + carry
        carry = min(amount, Decimal(0))
        amount = max(amount, Decimal(0))
        if amount or carry == 0:
            out.append({"on": on, "on_alt": on + timedelta(days=1) if arrears else on, "amount": amount,
                        "due": on + timedelta(days=int(b.get("net_days", 0))), "exact": merged[on] == split.get(on), "inside": on in mid,
                        "minor": minor(amount, cur)})
    return [x for x in out if x["amount"] != 0]


# ------------------------------------------------------------------ approvals and the desk clock

def after_approvals(priced, quote, decisions):
    """Pending approvals left after `decisions` [{year, sku, role, expires_on?, stale?}] (sku as in priced['approvals'])."""
    left = []
    for a in priced["approvals"]:
        ok = False
        for d in decisions:
            if (d["year"], d["sku"]) != (a["year"], a["sku"]) or d.get("stale"):
                continue
            if d.get("expires_on") and d["expires_on"] < quote["start_on"]:
                continue
            if a["basis"] == "discount" or a["basis"] == "net_vs_list":
                if a["approver"] and rank(d["role"]) < rank(a["approver"]):
                    continue
            ok = True
        if not ok:
            left.append(a)
    return left


def business_hours(requested, decided, holidays=()):
    """Monday to Friday, 09:00 to 17:00 on the requester's clock, less listed holidays; to two decimals."""
    a, b = datetime.fromisoformat(requested), datetime.fromisoformat(decided)
    if a.tzinfo:
        b = b.astimezone(a.tzinfo)
    a, b = a.replace(tzinfo=None), b.replace(tzinfo=None)
    total, day = timedelta(0), a.date()
    while day <= b.date():
        if day.weekday() < 5 and day.isoformat() not in holidays:
            lo = max(a, datetime.combine(day, datetime.min.time()).replace(hour=9))
            hi = min(b, datetime.combine(day, datetime.min.time()).replace(hour=17))
            total += max(hi - lo, timedelta(0))
        day += timedelta(days=1)
    return rnd(Fraction(int(total.total_seconds()), 3600), 2)
