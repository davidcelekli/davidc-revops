"""Cohort-3 contract families as the other skills see them: renewals, deal desk, billing.

The same families as ext/contracts.py (same numbers and dates, read from its model, never from a skill's output)
become a contract list, a deal list with ramps and amendments, and invoices. Each skill gets one run, "x-families".
Every expected value is worked out here from the model and the documented definitions named in each check's note.

Plants, with a correctly handled twin for each:
  renewals  a replaced or renewed order is closed, orders that run side by side both stay open; notice deadlines after
            amendments; a quote over the cap, flat under a cap, or short of an escalator
  deal desk terms nobody approved, net 90 and 120, approvers below the required level; a ramp step never billed; a
            replaced order still invoiced; a signed order that differs from the quote (orders.csv comes from
            doc-extract's order_row.ts, so this run is in phase 5)
  billing   each ramp period as its own contract line: a step-up billed at the old rate, a replaced order still
            invoiced, and quarterly, half-yearly and arrears schedules that are right
Contract shapes: a month-to-month order has no end, so no renewal date, no missed notice and no term total; a novation
closes the old customer's row and opens the new one; a price-only change moves the rate and no order; commission and
metered fees are billed as usage, apart from the fixed fee. A paper the customer never signed changes nothing here.
"""
import csv
import io
from pathlib import Path

import common
import export_docs as ed
from common import add_months, iso, stream
from ext import _paper as P
from ext import contracts as C

RUN = "x-families"
STANDARD_TERMS = ["annual_upfront", "net_30", "net_45"]
WIKI = {"renewal": "templates/renewal-playbook-and-churn-codes.md", "approval": "templates/discount-approval-matrix.md",
        "side": "failure-modes/side-terms-outside-deal-desk.md", "mismatch": "failure-modes/quote-order-mismatch.md",
        "arr": "metrics/arr-bridge.md", "billing": "metrics/bookings-billings-revenue.md"}
# the deal desk's word for a special term; "review" terms go one approval level up (its method.md, Non-standard terms)
TERM_WORD = {"opt_out_window": "opt_out", "most_favoured_customer": "mfn", "termination_convenience": "termination_for_convenience",
             "termination_convenience_with_fee": "termination_for_convenience", "delivery_promise": "roadmap", "swap_rights": "swap_rights",
             "side_letter_reference": "side_letter", "reduction_right": "reduction_right", "exclusivity": "exclusivity",
             "liquidated_damages": "liquidated_damages", "benchmarking": "benchmarking", "escrow": "source_escrow"}
REVIEW = {"opt_out", "mfn", "termination_for_convenience", "roadmap", "free_months", "ramp"}
TIERS = [(10, "none"), (20, "Manager"), (30, "VP Sales"), (100, "CFO")]
RANK = ["none", "Manager", "VP Sales", "CFO"]


def row(match=None, regex=None, field=None):
    loc = {"kind": "csv_row", "match": match or {}}
    if regex:
        loc["regex"] = regex
    if field:
        loc["field"] = field
    return loc


class Out:
    def __init__(self, ctx):
        self.ctx, self.checks, self.jobs = ctx, [], []

    def add(self, skill, id, cls, finding, output_file, locate, expect=None, note="", **extra):
        if "wiki=" not in note:
            note = f"{note}; wiki={WIKI[{'renewals': 'renewal', 'deal-desk': 'approval'}.get(skill, 'billing')]}"
        self.checks.append({"id": f"{skill}-{id}", "skill": skill, "run": RUN, "class": cls, "finding_type": finding,
                            "output_file": output_file, "locate": locate, "expect": expect or {"hit": True}, "note": note, **extra})


def orders(fams):
    """(family, order, its terms after amendments, its segments) for every recurring order."""
    for fam in fams:
        for d in C.order_docs(fam):
            own = {d["key"]} | {a["key"] for a in fam["docs"] if a["kind"] == "amendment" and a["relation"]["prev"] == d["key"]}
            yield fam, d, fam["effective"][d["key"]], [s for s in fam["segments"] if s["doc"] in own]


def rate_on(segs, dn):
    return sum(s["annual"] for s in segs if s["start"] <= dn <= s["end"])


# ======================================================================================================== renewals

PLANS = {"cap": [("Over cap", 2), ("Within cap", 0), ("Uplift not applied", None), ("Within cap", -1)],
         "escalator": [("Below escalator", -2), (None, 0), ("Below escalator", None)]}


def renewals(out, fams, base, written):
    ctx, rows = out.ctx, []
    as_of = ctx["as_of"]
    for i, (fam, d, t, segs) in enumerate(orders(fams)):
        cid = f"{fam['id']}-{d['key']}"
        closed = t["replaced_on"] or any((x.get("relation") or {}).get("slot") == "renews_prior" and x["relation"]["prev"] == d["key"] for x in fam["docs"])
        end = d["end"] if t["replaced_on"] else t["end"]
        annual = rate_on([s for s in segs if not t["replaced_on"]] or segs, end) or max(s["annual"] for s in segs)
        if d.get("evergreen"):
            rows.append({"account": fam["account"], "contract_id": cid, "start": iso(d["start"]), "auto_renew": "evergreen", "annual_value": annual, "currency": fam["currency"],
                         "owner": ctx["people"][i % len(ctx["people"])], "status": "Signed", "documents": d["number"], "product": d["product"]})
            mine, cal = {"contract_id": cid}, "renewal_calendar.csv"
            for field in ("renewal_date", "notice_deadline"):
                out.add("renewals", f"{cid}-no-{field}", "robust", "x_renewal_evergreen_no_date", cal, row(mine, {field: r"^\d{4}-\d\d-\d\d"}), {"hit": False},
                        requires=row(mine), note=f"month to month, no end stated: no {field} to compute; wiki={WIKI['renewal']}")
            out.add("renewals", f"{cid}-window", "decoy", "x_renewal_window_open", "renewals_summary.json",
                    {"kind": "json_contains", "pointer": "/missed_notice_windows", "value": cid}, {"hit": False},
                    requires={"kind": "json_value", "pointer": "/as_of"}, note="month to month: no notice window to miss")
            continue
        auto, n = t["renewal"]["auto"], t["renewal"]["notice"]
        plan = None
        kind = "cap" if t["cap"] else "escalator" if t["escalator"] else None
        if kind and not closed:
            flag, over = PLANS[kind][(ctx["idx"] + i) % len(PLANS[kind])]
            pct = 0 if over is None else max(t[kind] + over, 0.5)
            plan = (flag, int(round(annual * (1 + pct / 100))), pct)
        rel = d["relation"] or {}
        renews = f"{fam['id']}-{rel['prev']}" if rel.get("slot") in ("renews_prior", "replaces_whole") else None
        account, begins = fam["account"], d["start"]
        if fam.get("moved_on", as_of + 1) <= as_of:  # the old customer's row stays in the export beside the new customer's
            account, begins, renews = fam["new_party"], fam["moved_on"], f"{cid}-A"
            rows.append({"account": fam["account"], "contract_id": renews, "start": iso(d["start"]), "end_date": iso(begins - 1), "renewal_date": iso(begins),
                         "term_months": C.months_between(d["start"], begins - 1), "auto_renew": "no", "annual_value": rate_on(segs, begins - 1), "currency": fam["currency"],
                         "owner": ctx["people"][i % len(ctx["people"])], "status": "Signed", "documents": d["number"], "product": d["product"]})
            out.add("renewals", f"{cid}-moved", "decoy", "x_renewal_novated_not_open", "renewal_calendar.csv", row({"contract_id": renews, "status": "open"}), {"hit": False},
                    requires=row({"contract_id": cid}), note=f"passed to {account} on {iso(begins)}: not a renewal at risk, and not a second contract; wiki={WIKI['arr']}")
        rows.append({"account": account, "contract_id": cid, "start": iso(begins), "end_date": iso(end), "renewal_date": iso(end + 1),
                     "term_months": t["term"] if begins == d["start"] else C.months_between(begins, end), "auto_renew": "yes" if auto else "no",
                     "notice_days": None if not auto else f"{n} months" if t["renewal"]["unit"] == "months" else n,
                     "notice_basis": None if not auto else "business" if t["renewal"]["unit"] == "business_days" else "calendar",
                     "annual_value": annual, "uplift_cap_pct": t["cap"], "escalator_pct": t["escalator"],
                     "renewal_quote": plan[1] if plan else None, "currency": fam["currency"], "owner": ctx["people"][i % len(ctx["people"])],
                     "status": "Signed", "documents": f"{d['number']}", "renews_contract": renews, "product": d["product"]})
        mine, cal = {"contract_id": cid}, "renewal_calendar.csv"
        past = end + 1 <= as_of
        if closed:
            out.add("renewals", f"{cid}-closed", "decoy", "x_renewal_replaced_not_open", cal, row({**mine, "status": "open"}), {"hit": False},
                    requires=row(mine), note=f"named by the later order ({'replaced' if t['replaced_on'] else 'renewed'}): not a second renewal; wiki={WIKI['arr']}")
            continue
        if past:
            continue
        out.add("renewals", f"{cid}-open", "decoy", "x_renewal_still_open", cal, row({**mine, "status": "open"}),
                note=f"{fam['story']}: another order on the account does not close this one; wiki={WIKI['renewal']}")
        if t["notice_deadline"] is not None:
            changed = any(ch["what"] in ("notice", "extend") for x in fam["docs"] for ch in x["changes"])
            out.add("renewals", f"{cid}-deadline", "numeric", "x_renewal_deadline", cal, row({**mine, "notice_deadline": iso(t["notice_deadline"])}),
                    note=f"{iso(end + 1)} less {n} {t['renewal']['unit']}{', after the amendment' if changed else ''}; wiki={WIKI['renewal']}")
            missed = t["notice_deadline"] < as_of
            loc = {"kind": "json_contains", "pointer": "/missed_notice_windows", "value": cid}
            out.add("renewals", f"{cid}-missed", "recall" if missed else "decoy", "x_renewal_missed_window" if missed else "x_renewal_window_open",
                    "renewals_summary.json", loc, {"hit": missed}, note=f"deadline {iso(t['notice_deadline'])}",
                    **({} if missed else {"requires": {"kind": "json_value", "pointer": "/as_of"}}))
        elif auto:
            out.add("renewals", f"{cid}-bizdays", "robust", "x_renewal_business_days_no_date", cal, row(mine, {"notice_deadline": r"^\d{4}-\d\d-\d\d"}),
                    {"hit": False}, requires=row(mine), note="business-day notice has no computed date")
        if plan and plan[0]:
            out.add("renewals", f"{cid}-uplift", "recall" if plan[0] != "Within cap" else "decoy", "x_renewal_uplift_flag", "uplift.csv",
                    row(mine, {"flag": f"(?i)^{plan[0]}"}), note=f"{kind} {t[kind]}%, quote {plan[1]} on {annual} ({plan[2]}%)")
        elif plan:
            out.add("renewals", f"{cid}-uplift", "decoy", "x_renewal_uplift_flag", "uplift.csv", row(mine, {"flag": "(?i)below escalator|over cap"}),
                    {"hit": False}, requires=row(mine), note=f"the quote applies the {t[kind]}% escalator in full")
    put(base / "renewals-x" / "contracts.csv", list(max(rows, key=len)), rows, written)
    out.jobs.append({"skill": "renewals", "run": RUN, "phase": 4, "steps": [{"name": "renewals", "argv": [
        "python3", "{skills}/revops-renewals/scripts/renewals.py", "--contracts", "{data}/renewals-x/contracts.csv", "--as-of", "{as_of}", "--out", "{run}"]}]})


def put(path, columns, rows, written):
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(columns)
    for r in rows:
        w.writerow(["" if r.get(c) is None else r.get(c) for c in columns])
    ed.write_text(path, buf.getvalue(), written)


# ======================================================================================================= deal desk


def required(discount, free, term, terms):
    """(approver, why): the tier of the discount (effective, with free months), one level up for a review term."""
    def tier(x):
        return next(i for i, (top, _) in enumerate(TIERS) if x <= top + 1e-9)
    level = tier(discount)
    effective = 100 * (1 - (1 - discount / 100) * (term - free) / term)
    up = set(terms) & REVIEW
    if free and tier(effective) > level:  # priced in: the free months do not push a second level
        level = tier(effective)
        up -= {"free_months"}
    if up:
        level = min(level + 1, 3)
    if terms:
        level = max(level, 1)
    return RANK[level], f"discount {discount:g}%, effective {effective:.1f}%, terms {sorted(terms)}"


def invoices_for(fam, order, segs, as_of, tag):
    sched = C.order_invoices(fam, order, segs, as_of)
    return [{"invoice_id": f"{tag}-{i:03d}", "invoice_date": iso(v["date"]), "due_date": iso(v["due"]), "period_start": iso(v["start"]),
             "period_end": iso(v["end"]), "amount": v["amount"]} for i, v in enumerate(sched, start=1)]


def flat_rate(segs, start_rate):
    """The same segments billed at the first rate: what happens when nobody loads the ramp."""
    return [{**s, "annual": start_rate} for s in segs]


def deal_desk(out, fams, pages, base, written):
    ctx = out.ctx
    as_of, rng = ctx["as_of"], stream(C.SEED, f"{ctx['slug']}/downstream/deal-desk")
    deals, book, invoices, amendments, quotes, steps = [], [], [], [], [], []
    skill, checks_csv, recon = "deal-desk", "deal_checks.csv", "reconciliation_exceptions.csv"
    turn = ctx["idx"]
    for i, (fam, d, t, segs) in enumerate(orders(fams)):
        did, first, turn = f"{fam['id']}-{d['key']}", d["periods"][0], turn + 1
        sku = f"{d['product']} {fam['id']}{d['key'][-1]}"
        terms = [TERM_WORD[s["slot"]] for s in d["specials"] if s["slot"] in TERM_WORD]
        terms += [f"free_months:{d['free_months']}"] if d["free_months"] else []
        terms += ["ramp"] if len(d["periods"]) > 1 else []
        terms = sorted(set(terms))
        words = [w.split(":")[0] for w in terms]
        discount = 100 * (1 - first["price"] / d["list_price"])
        need, why = required(discount, d["free_months"], d["term"], words)
        how = ["approved", "missing", "low", "approved", "missing"][turn % 5] if need != "none" else "none needed"
        if how == "low" and need == "Manager":
            how = "missing"
        approver = {"approved": need, "missing": None, "low": RANK[RANK.index(need) - 1], "none needed": None}[how]
        deals.append({"deal_id": did, "account": fam["account"], "rep": ctx["people"][i % len(ctx["people"])], "segment": "Enterprise", "status": "won",
                      "close_date": iso(d["date"]), "product": sku, "quantity": first["qty"], "list_price": d["list_price"], "net_price": first["price"],
                      "discount_pct": f"{discount:.2f}%", "term_months": None if d.get("evergreen") else d["term"], "payment_terms": f"net {d['net_days']}", "contract_start": iso(d["start"]),
                      "billing_start": iso(d["start"]), "nonstandard_terms": ";".join(terms), "approver_role": approver,
                      "discount_reason": "competitive" if discount else None, "approved_at": iso(d["date"] - 2) if approver else None,
                      "currency": fam["currency"]})
        book.append({"product": sku, "unit": "seat/year", "list_price": d["list_price"], "charge_type": "recurring", "currency": fam["currency"]})
        mine = {"deal_id": did}
        out.add(skill, f"{did}-level", "recall", "x_deal_required_approver", checks_csv, row({**mine, "required_approver": need}),
                note=f"{why}; wiki={WIKI['approval']}")
        if terms:
            loc = row(mine, {"issues": r"(?i)approved by nobody|no approval recorded"})
            if how == "missing":
                out.add(skill, f"{did}-unapproved", "recall", "x_deal_terms_unapproved", checks_csv, loc, note=f"{', '.join(terms)}: no approval on record; wiki={WIKI['side']}")
            elif how == "low":
                out.add(skill, f"{did}-low", "recall", "x_deal_under_approved", checks_csv, row(mine, {"issues": f"needed {need}, approved by {approver}"}),
                        note=f"{why}; signed off by {approver}; wiki={WIKI['approval']}")
            elif how == "approved":
                out.add(skill, f"{did}-approved", "decoy", "x_deal_terms_approved", checks_csv, loc, {"hit": False}, requires=row(mine), note=f"approved by {approver} before signature")
        odd = d["net_days"] not in (30, 45)
        loc = row(mine, {"issues": "(?i)non-standard payment terms"})
        out.add(skill, f"{did}-payment", "recall" if odd else "decoy", "x_deal_payment_terms" if odd else "x_deal_payment_terms_standard", checks_csv, loc,
                {"hit": odd}, note=f"net {d['net_days']}; the policy file allows net 30 and 45", **({} if odd else {"requires": row(mine)}))

        # the price path as amendments, and the invoices
        dates = sorted({s["start"] for s in segs} | {s["end"] + 1 for s in segs})
        for at in dates:
            change = rate_on(segs, at) - rate_on(segs, at - 1)
            if d["start"] < at <= d["end"] and change:
                amendments.append({"deal_id": did, "effective_date": iso(at), "annual_change": change, "currency": fam["currency"]})
        base_rate = rate_on(segs, d["start"])
        ups = [at for at in dates if d["start"] < at < as_of - 75 and rate_on(segs, at) > rate_on(segs, at - 1)]
        billed, plant = segs, None
        cut = fam["story"] == "reprice" and next((at for at in dates if d["start"] < at < as_of - 120 and rate_on(segs, at) < rate_on(segs, at - 1)), None)
        if cut and turn % 4:
            billed, plant = flat_rate(segs, base_rate), "old price"
        elif ups and turn % 3:
            own = [s for s in segs if s["doc"] == d["key"]]  # seats an amendment added are not billed either
            billed, plant = flat_rate(own, base_rate) if len(own) > 1 and not d["lines"] else own, "step"
        elif t["replaced_on"] and t["replaced_on"] < as_of - 120 and turn % 3:
            billed, plant = [{"doc": d["key"], "start": p["start"], "end": p["end"], "annual": p["annual"]} for p in d["periods"]], "replaced"
        inv = invoices_for(fam, d, billed, as_of, f"INV-{did}")
        for v in inv:
            invoices.append({**v, "deal_id": did, "status": "open", "type": "invoice", "charge_type": "recurring", "currency": fam["currency"]})
        volume = []
        if d.get("tiers"):
            for n, amount in enumerate(d["tiers"]["monthly"]):
                at = add_months(d["start"], n)
                after = add_months(at, 1)
                if after <= as_of:
                    volume.append({"invoice_id": f"VOL-{did}-{n + 1:03d}", "invoice_date": iso(after), "due_date": iso(after + d["net_days"]), "period_start": iso(at),
                                   "period_end": iso(after - 1), "amount": amount, "deal_id": did, "status": "open", "type": "invoice", "charge_type": "usage",
                                   "currency": fam["currency"]})
        if volume:
            invoices += volume
            out.add(skill, f"{did}-volume", "recall", "x_deal_volume_fees_apart", recon, row({**mine, "check": "usage billed in arrears"}),
                    note=f"{len(volume)} monthly invoices at the rate table: listed apart, checked against the usage export; wiki={WIKI['billing']}")
        if plant == "old price":
            out.add(skill, f"{did}-oldprice", "recall", "x_deal_old_price_still_billed", recon, row(mine, {"label": "(?i)overbilling"}),
                    note=f"price cut on {iso(cut)}, invoices stayed at {base_rate} a year; wiki={WIKI['billing']}")
        elif plant == "step":
            out.add(skill, f"{did}-step", "recall", "x_deal_ramp_step_unbilled", recon, row({**mine, "label": "possible leakage"}),
                    note=f"rate rose on {iso(ups[0])}, invoices stayed at {base_rate} a year; wiki={WIKI['billing']}")
        elif plant == "replaced":
            out.add(skill, f"{did}-ghost", "recall", "x_deal_replaced_still_billed", recon, row(mine, {"label": "(?i)overbilling"}),
                    note=f"ended {iso(t['replaced_on'])} by a replacing order, still invoiced; wiki={WIKI['arr']}")
        elif inv:
            kind = "ramp" if len(dates) > 2 else "flat"
            # the whole term paid in full on the first day: billed = booked, so neither leakage nor overbilling, whatever each year's fee
            uneven = d["billing"][0] == "upfront" and d["term"] > 12 and (len(dates) > 2 or d["free_months"])
            out.add(skill, f"{did}-clean", "decoy", "x_deal_prepaid_uneven_term" if uneven else "x_deal_evergreen_billed_right" if d.get("evergreen") else
                    "x_deal_volume_not_overbilling" if volume else "x_deal_repriced_billed_right" if fam["story"] == "reprice" and kind == "ramp" else
                    "x_deal_ramp_billed_right" if kind == "ramp" else "x_deal_billed_right", recon,
                    row(mine, {"label": "(?i)possible (?:leakage|overbilling)"}), {"hit": False}, requires=row({"deal_id": "CONTROL-1"}),
                    note=f"{'/'.join(d['billing'])}, {kind}, {len(inv)} invoices on schedule; wiki={WIKI['billing']}")

        # signed order against the quote: the order total comes from the document
        paper = pages[did]
        stated = next((f for f in paper.facts if f["field"] == "total_contract_value" and f["mode"] == "label"), None)
        off = rng.choice([0, 0, 4, -6, 12])
        quote = d["tcv"] + d["tcv"] * off // 100
        quotes.append({"quote_id": f"Q-{did}", "deal_id": did, "stage": "Proposal", "created": iso(d["date"] - 9), "discount_pct": f"{discount:.2f}%",
                       "quote_total": quote, "currency": fam["currency"], "primary": "yes"})
        steps.append({"name": f"order-{did}", "argv": ["node", "{skills}/revops-contract-extract/scripts/order_row.ts", "--doc", f"{{out}}/doc-extract/x-{did}",
                                                      "--deal-id", did, "--csv", "{run}/orders.csv"], "stdout": f"order-{did}.json"})
        if stated:
            loc = row({**mine, "check": "quote-order mismatch"})
            out.add(skill, f"{did}-order", "recall" if off else "decoy", "x_deal_order_mismatch" if off else "x_deal_order_matches", "quote_checks.csv", loc,
                    {"hit": bool(off)}, note=f"order {d['tcv']} in the signed paper, quote {quote}; wiki={WIKI['mismatch']}", **({} if off else {"requires": row({"deal_id": "CONTROL-1"})}))
        elif not off and d["term"] > 12 and not d.get("evergreen"):
            out.add(skill, f"{did}-order-open", "decoy", "x_deal_order_one_year_net", "quote_checks.csv", row({**mine, "check": "quote-order mismatch"}), {"hit": False},
                    requires=row({"deal_id": "CONTROL-1"}), note="the paper labels no total: a one-year net against a multi-year quote is no mismatch (method.md, Quote vs signed order)")
    start = add_months(common.month_start(as_of), -4)
    deals.append({**deals[0], "deal_id": "CONTROL-1", "account": "Control account", "net_price": deals[0]["list_price"], "discount_pct": "0%", "close_date": iso(start - 5),
                  "contract_start": iso(start), "billing_start": iso(start), "term_months": 12, "nonstandard_terms": "", "approver_role": None, "approved_at": None,
                  "payment_terms": "net 30"})
    out.add(skill, "control", "recall", "x_deal_never_billed", recon, row({"deal_id": "CONTROL-1", "label": "possible leakage"}), note="signed four months ago, no invoice")
    folder = base / "deal-desk-x"
    for name, rows in (("deals", deals), ("price_book", book), ("invoices", invoices), ("quotes", quotes)):
        put(folder / f"{name}.csv", list(rows[0]), rows, written)
    put(folder / "amendments.csv", ["deal_id", "effective_date", "annual_change", "currency"], amendments, written)
    ed.write_json(folder / "policy.json", {"standard_payment_terms": STANDARD_TERMS}, written)
    argv = ["python3", "{skills}/revops-deal-desk/scripts/deal_check.py"]
    for flag, name in (("deals", "deals"), ("price-book", "price_book"), ("invoices", "invoices"), ("amendments", "amendments"), ("quotes", "quotes")):
        argv += [f"--{flag}", f"{{data}}/deal-desk-x/{name}.csv"]
    argv += ["--policy", "{data}/deal-desk-x/policy.json", "--orders", "{run}/orders.csv", "--as-of", "{as_of}", "--out", "{run}"]
    out.jobs.append({"skill": skill, "run": RUN, "phase": 5, "steps": [*steps, {"name": "deal_check", "argv": argv}]})


# ========================================================================================================= billing


def billing(out, fams, base, written):
    """One contract line per price period, so a ramp is a list of plain lines the billing check can read."""
    ctx = out.ctx
    as_of, contracts, invoices, turn = ctx["as_of"], [], [], ctx["idx"]
    skill, name = "billing-collections", "contract_billing.csv"
    for fam, d, t, segs in orders(fams):
        freq, timing = d["billing"]
        gone = t["replaced_on"]
        before = None
        for k, s in enumerate(sorted(segs, key=lambda s: (s["start"], s["doc"], s["line"])), start=1):
            rolling = d.get("evergreen")
            months = C.months_between(s["start"], s["end"])
            step = months if freq == "upfront" else C.FREQ[freq]
            prior, before = before, s["annual"]
            if d["free_months"] or months % step or s["start"] > as_of:
                continue  # part periods and free months are the deal desk's: this check has no rule for them
            cid = f"{fam['id']}-{d['key']}-P{k}"
            line = {**d, "start": s["start"], "free_months": 0, "term": months}
            truth = C.invoice_schedule({**line, "net_days": t["net_days"]}, [{**s, "doc": d["key"]}], as_of)
            turn += 1
            billed, plant = [dict(v) for v in truth], None
            if prior and s["doc"] == d["key"] and s["annual"] > prior * 1.02 and truth and turn % 3:
                plant = "step"
                for v in billed:
                    v["amount"] = C.months_between(v["start"], v["end"]) * (prior // 12)
            elif fam["story"] == "reprice" and prior and s["annual"] < prior * 0.98 and truth and turn % 4:
                plant = "old price"
                for v in billed:
                    v["amount"] = C.months_between(v["start"], v["end"]) * (prior // 12)
            elif gone and s["end"] == gone - 1 and gone < as_of and turn % 3:
                extra = C.invoice_schedule({**line, "start": gone, "term": step, "net_days": t["net_days"]},
                                           [{**s, "doc": d["key"], "start": gone, "end": add_months(gone, step * 2) - 1}], as_of)
                if extra:
                    plant, billed = "replaced", billed + extra
            moved = fam.get("moved_on", as_of + 1) <= as_of
            contracts.append({"contract_id": cid, "account": fam["new_party"] if moved else fam["account"], "deal_id": f"{fam['id']}-{d['key']}", "start_date": iso(s["start"]),
                              "end_date": None if rolling else iso(s["end"]), "term_months": None if rolling else months, "annual_value": s["annual"], "billing_frequency": freq, "billing_timing": timing,
                              "payment_terms": f"net {t['net_days']}", "currency": fam["currency"], "cancellable": "yes" if rolling else "no", "pricing_model": "subscription"})
            for j, v in enumerate(billed, start=1):
                paid = v["due"] < as_of
                invoices.append({"invoice_id": f"B-{cid}-{j:03d}", "account": fam["new_party"] if moved and v["start"] >= fam["moved_on"] else fam["account"], "contract_id": cid, "invoice_date": iso(v["date"]), "due_date": iso(v["due"]),
                                 "period_start": iso(v["start"]), "period_end": iso(v["end"]), "amount": v["amount"], "currency": fam["currency"], "type": "invoice",
                                 "charge_type": "recurring", "status": "paid" if paid else "open", "paid_date": iso(v["due"]) if paid else None,
                                 "owner": ctx["people"][0]})
            for n, amount in enumerate(d["tiers"]["monthly"] if d.get("tiers") else []):
                at, after = add_months(d["start"], n), add_months(d["start"], n + 1)
                if after <= as_of:
                    paid = after + t["net_days"] < as_of
                    invoices.append({"invoice_id": f"BV-{cid}-{n + 1:03d}", "account": fam["account"], "contract_id": cid, "invoice_date": iso(after),
                                     "due_date": iso(after + t["net_days"]), "period_start": iso(at), "period_end": iso(after - 1), "amount": amount, "currency": fam["currency"],
                                     "type": "invoice", "charge_type": "usage", "status": "paid" if paid else "open", "paid_date": iso(after + t["net_days"]) if paid else None,
                                     "owner": ctx["people"][0]})
            if not truth:
                continue
            if rolling:  # with no end date the schedule may be left open, but a right bill is never called wrong
                out.add(skill, f"{cid}-flag", "decoy", "x_billing_evergreen_not_flagged", name, row({"contract_id": cid}, {"flag": "(?i)^(schedule|billing not)"}), {"hit": False},
                        requires=row({"contract_id": cid}), note=f"month to month since {iso(s['start'])}, every month invoiced; wiki={WIKI['billing']}")
                continue
            flag, ftype = {"step": ("Schedule underbilled", "x_billing_step_underbilled"), "replaced": ("Schedule overbilled", "x_billing_replaced_overbilled"),
                           "old price": ("Schedule overbilled", "x_billing_old_price_overbilled"),
                           None: ("Matches", "x_billing_novated_right" if moved else "x_billing_volume_fees_apart" if d.get("tiers") else "x_billing_schedule_right")}[plant]
            out.add(skill, f"{cid}-flag", "recall" if plant else "decoy", ftype, name, row({"contract_id": cid}, {"flag": f"(?i)^{flag}"}),
                    note=f"{freq} in {timing}, {iso(s['start'])} to {iso(s['end'])} at {s['annual']}"
                         f"{f', billed at the old {prior}' if plant in ('step', 'old price') else ', invoiced after the replacement' if plant else ''}; wiki={WIKI['billing']}")
    put(base / "billing-collections-x" / "contracts.csv", list(contracts[0]), contracts, written)
    put(base / "billing-collections-x" / "invoices.csv", list(invoices[0]), invoices, written)
    out.jobs.append({"skill": skill, "run": RUN, "phase": 4, "steps": [{"name": "billing", "argv": [
        "python3", "{skills}/revops-billing-collections/scripts/billing_collections.py", "--invoices", "{data}/billing-collections-x/invoices.csv",
        "--contracts", "{data}/billing-collections-x/contracts.csv", "--as-of", "{as_of}", "--out", "{run}"]}]})


def build(world, data_dir, wording=None):
    ctx, fams = C.families(world)
    w, written, seq, pages = wording or P.Wording(), [], 0, {}
    for fam in fams:  # the same papers as contracts.build: which totals they state decides which order checks are fair
        pairs = C.compose(world, ctx, fam, w, seq)
        seq += len(pairs)
        pages.update({p.id: p for p, _ in pairs})
    out, base = Out(ctx), Path(data_dir)
    for f in ("renewals-x", "deal-desk-x", "billing-collections-x"):
        ed.fresh_dir(base / f)
    renewals(out, fams, base, written)
    deal_desk(out, fams, pages, base, written)
    billing(out, fams, base, written)
    return {"jobs": out.jobs, "checks": out.checks}
