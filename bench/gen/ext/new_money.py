"""New money outputs: RPO and cRPO, the effect of a price change, gross margin, lifetime value, LTV:CAC and magic number."""
import common as cm
from ext.new_common import Day, Retry, apart, first, fy_label, last, ptr, rnd, row, two_proportions

BILL, MKT = "billing-collections", "marketing-performance"

# ------------------------------------------------------------------ remaining performance obligations


def schedule(start, months, step):
    """Billing periods [(first day, last day)] of a term that its billing frequency divides."""
    assert months % step == 0
    return [(cm.add_months(start, k), cm.add_months(start, k + step) - 1) for k in range(0, months, step)]


def unbilled_after(periods, fee, billed, at, horizon):
    """(unbilled in all, unbilled that falls on the days after `at` up to `horizon`). What is billed fills the oldest periods first."""
    total = coming = 0.0
    for a, b in periods:
        paid = min(fee, max(0.0, billed))
        billed -= paid
        left = fee - paid
        total += left
        days = max(0, min(b, horizon) - max(a, at + 1) + 1)
        coming += left * days / (b - a + 1)
    return total, coming


def rpo(o, r):
    at, horizon = last("2026-10"), last("2027-10")
    contracts, invoices, deals, finance, truth = [], [], [], [], {}
    curs = [o.cur] + o.others[:2]

    def contract(cur, tag, start, months, step, paid, **kw):
        """`paid` periods are invoiced on their first day (in advance) or the day after their last (in arrears)."""
        cid = f"NC{len(contracts):03d}"
        kw = {"cancellable": "no", "status": "active", "timing": "advance", "signed": None, "credit": 0, "late": 0, "counts": True, **kw}
        value = round(o.unit * r.uniform(0.5, 3) / 1200) * 1200
        if value == 0:
            value = 1200
        fee, periods = value * step / 12, schedule(start, months, step)
        name = o.names[len(contracts) % len(o.names)]
        contracts.append({"contract_id": cid, "account": name, "deal_id": f"ND{cid}" if kw["signed"] else "", "start_date": Day(start), "end_date": Day(periods[-1][1]), "annual_value": o.money(value, cur),
                          "billing_frequency": {12: "annual", 3: "quarterly", 1: "monthly"}[step], "billing_timing": kw["timing"], "payment_terms": "net 30", "currency": cur,
                          "cancellable": kw["cancellable"], "status": kw["status"]})
        if kw["signed"]:
            deals.append({"deal_id": f"ND{cid}", "account": name, "contract_id": cid, "close_date": Day(kw["signed"]), "start_date": Day(start), "amount": o.money(value, cur), "currency": cur, "status": "won", "type": "new"})
        billed = 0.0

        def invoice(day, amount, a, b, kind="invoice", charge="recurring", credits=""):
            invoices.append({"invoice_id": f"NI{len(invoices):04d}", "account": name, "contract_id": cid, "invoice_date": Day(day), "due_date": Day(day + 30), "period_start": Day(a), "period_end": Day(b),
                             "amount": o.money(amount, cur), "currency": cur, "type": kind, "charge_type": charge, "status": "paid" if day < at - 40 else "open", "credits_invoice_id": credits})
            return invoices[-1]["invoice_id"]

        for k, (a, b) in enumerate(periods[:paid]):
            day = a if kw["timing"] == "advance" else b + 1
            if day > at:
                raise Retry("a planned invoice is dated after the balance")
            iid = invoice(day, fee, a, b)
            billed += fee
            if kw["credit"] and k == paid - 1:  # part of the last invoice is credited, and is to be billed again
                invoice(min(at, day + 12), -fee * kw["credit"], a, b, "credit note", credits=iid)
                billed -= fee * kw["credit"]
        if kw["late"]:  # issued after the balance date: still unbilled on that day
            a, b = periods[paid]
            invoice(at + 5, fee, a, b)
        if kw.get("overage"):  # usage on top of the fee bills nothing that was contracted
            invoice(at - 20, fee * 0.4, at - 50, at - 21, charge="overage")
        rest, soon = unbilled_after(periods, fee, billed, at, horizon)
        ahead = unbilled_after(periods, fee, billed, at, periods[-1][1])[1]  # for service after the balance date
        truth.setdefault(cur, []).append({"id": cid, "tag": tag, "rest": rest, "soon": soon, "ahead": ahead, **kw})

    d = cm.day
    for i, cur in enumerate(curs):
        years = r.choice([24, 36])
        contract(cur, "annual", d("2025-03-01"), 36, 12, 2)
        contract(cur, "quarterly", d("2026-01-15"), years, 3, 4, credit=0.5 if i == 0 else 0)
        contract(cur, "monthly arrears", d("2026-04-01"), 12, 1, 6, timing="arrears")
        contract(cur, "cancellable", d("2026-02-01"), 24, 12, 1, cancellable="yes", counts=False)
        contract(cur, "not stated", d("2026-02-01"), 24, 12, 1, cancellable="", counts=None)
        if i:
            continue
        contract(cur, "ends on the day", d("2025-11-01"), 12, 12, 1)  # fully billed, its last day is the balance date
        contract(cur, "billed later", d("2025-11-10"), 24, 12, 1, late=1)
        contract(cur, "with usage", d("2026-07-01"), 24, 12, 1, overage=1)
        contract(cur, "cancelled", d("2026-03-01"), 24, 12, 1, status="cancelled", counts=False)
        contract(cur, "ended", d("2024-10-01"), 24, 12, 1, counts=False)  # a year never billed, over before the balance date
        contract(cur, "signed after", d("2026-12-01"), 12, 12, 0, signed=at + 3, counts=False)
        contract(cur, "signed on the day", d("2026-12-01"), 12, 12, 0, signed=at)
        contract(cur, "no signing date", d("2027-01-01"), 12, 12, 0, counts=False)
        for k in range(3 * o.scale):
            contract(cur, "more", d(f"2026-{r.randint(1, 8):02d}-01"), r.choice([12, 24, 36]), 3, 1)
    balances = {}
    for i, cur in enumerate(curs):
        deferred = round(o.unit * r.uniform(2, 6), 2)
        balances[cur] = (None, None) if i == 2 else (deferred, round(deferred * r.uniform(0.6, 0.9), 2) if i == 0 else None)
        for k, mon in enumerate(("2026-08", "2026-09", "2026-10", "2026-11")):
            f = (0.8, 0.9, 1, 1.4)[k]  # November isn't over: its row is a draft
            a, b = balances[cur]
            finance.append({"month": mon, "currency": cur, "revenue": o.money(o.unit, cur), "deferred_revenue": None if a is None else o.money(a * f, cur), "deferred_revenue_12m": None if b is None else o.money(b * f, cur)})
    r.shuffle(invoices)

    F = "rpo.csv"

    def figures(g, cur, arrears=True, twelve=True):
        mine = truth[cur]
        inside = [c for c in mine if c["counts"] and (arrears or c["timing"] == "advance")]
        deferred, soon12 = balances[cur]
        at_ = lambda field: row(field, currency=cur)  # noqa: E731
        if deferred is None:
            g.not_assessed(f"{cur}-none", F, row(currency=cur, regex={"status": "(?i)^not assessed"}), at_("rpo"), "no deferred balance in this currency")
            return
        rest, soon, ahead = (sum(c[k] for c in inside) for k in ("rest", "soon", "ahead"))
        unstated = sum(c["rest"] for c in mine if c["counts"] is None)
        late = sum(c["rest"] for c in mine if c["counts"] and c["timing"] == "arrears")
        apart(deferred + ahead, deferred * 1.4 + ahead)
        g.yes(f"{cur}-as-at", F, row(currency=cur, regex={"as_at": "2026-10-31"}), "November is not over, so its balance is not used")
        g.num(f"{cur}-deferred", F, at_("deferred_revenue"), deferred, "finance's October balance")
        g.num(f"{cur}-unbilled", F, at_("unbilled_non_cancellable"), round(rest, 2), "contract by contract: the fees of the whole term less recurring invoices and credit notes up to 31 October")
        g.num(f"{cur}-rpo", F, at_("rpo"), round(deferred + ahead, 2), "deferred revenue + unbilled non-cancellable value, less what is already delivered: the wiki's definition is revenue not yet recognised")
        if rest - ahead > 0.02 * (deferred + rest):
            g.no(f"{cur}-delivered-in", F, row(currency=cur, rpo=round(deferred + rest, 2)), "service delivered and not billed is recognised already, so it is no obligation", row(currency=cur))
        g.num(f"{cur}-not-stated", F, at_("unbilled_cancellable_not_stated"), round(unstated, 2), "the contract doesn't say whether it can be cancelled: shown apart, not in RPO")
        g.num(f"{cur}-arrears", F, at_("of_which_billed_in_arrears"), round(late, 2), "billed in arrears, shown either way")
        g.no(f"{cur}-cancellable-in", F, row(currency=cur, rpo=round(deferred + ahead + unstated + sum(c["rest"] for c in mine if c["tag"] == "cancellable"), 2)), "cancellable value is not an obligation", row(currency=cur))
        if soon12 is None or not twelve:
            g.not_assessed(f"{cur}-current", F, row(currency=cur, regex={"crpo_status": "(?i)^not assessed"}), at_("crpo"), "finance gives no 12-month part of deferred revenue")
        else:
            g.num(f"{cur}-next-12", F, at_("unbilled_next_12m"), round(soon, 2), "each period's unbilled fee by its days from 1 November 2026 to 31 October 2027")
            g.num(f"{cur}-crpo", F, at_("crpo"), round(soon12 + soon, 2), "the 12-month part of deferred revenue + unbilled fees of the next 12 months")

    W = lambda run, n, x: o.write(BILL, run, n, x)  # noqa: E731
    files = {"invoices": W("rpo", "invoices.csv", invoices), "contracts": W("rpo", "contracts.csv", contracts), "deals": W("rpo", "deals.csv", deals)}
    o.job(BILL, "rpo", {**files, "finance": W("rpo", "finance.csv", finance)})
    g = o.grade("new_rpo", BILL, "rpo")
    for cur in curs:
        figures(g, cur)
    g.yes("no-signing-date-named", F, row(currency=o.cur, regex={"contracts_left_out": next(c["id"] for c in truth[o.cur] if c["tag"] == "no signing date")}), "starts later and nothing says it was signed: named as left out")
    o.job(BILL, "rpo-strict", {**files, "finance": W("rpo-strict", "finance.csv", [{k: v for k, v in f.items() if k != "deferred_revenue_12m"} for f in finance]),
                               "config": W("rpo-strict", "config.json", {"rpo_include_arrears": False})})
    figures(o.grade("new_rpo", BILL, "rpo-strict"), o.cur, arrears=False, twelve=False)
    o.job(BILL, "rpo-bare", files)
    g = o.grade("new_rpo", BILL, "rpo-bare")
    J = "billing_summary.json"
    g.no("no-finance-no-figure", J, {"kind": "json_find", "pointer": "/remaining_performance_obligations/rows", "match": {}, "regex": {"rpo": r"\d"}}, "no finance file, so no deferred revenue and no RPO: never the unbilled part alone",
         ptr("/remaining_performance_obligations"))
    g.yes("no-finance-said", J, {"kind": "any_of", "of": [ptr("/remaining_performance_obligations/status", regex_value="(?i)^not assessed"),
                                                           {"kind": "json_find", "pointer": "/remaining_performance_obligations/rows", "match": {}, "regex": {"status": "(?i)^not assessed"}}]}, "says not assessed")


def commitments(o, r):
    """Usage contracts with a yearly commitment: one book that ends inside the next 12 months, one that runs past them."""
    for run, start in (("rpo-commit", "2025-08-01"), ("rpo-commit-long", "2026-08-01")):
        contracts, invoices, rest = [], [], 0.0
        begin = cm.day(start)
        years = schedule(begin, 24, 12)
        billed = sum(a <= last("2026-10") for a, _ in years) if run.endswith("long") else 1  # the short book's second year is late: not billed yet
        for i in range(3 + o.scale):
            fee = round(o.unit * r.uniform(0.5, 3), -2)
            contracts.append({"contract_id": f"NU{i:02d}", "account": o.names[i], "start_date": Day(begin), "end_date": Day(years[-1][1]), "commitment": o.money(fee), "commitment_period": "annual", "billing_frequency": "annual", "billing_timing": "advance",
                              "pricing_model": "commitment", "payment_terms": "net 30", "currency": o.cur, "cancellable": "no", "status": "active"})
            for k in range(billed):
                a, b = years[k]
                invoices.append({"invoice_id": f"NV{i:02d}{k}", "account": o.names[i], "contract_id": f"NU{i:02d}", "invoice_date": Day(a), "due_date": Day(a + 30), "period_start": Day(a), "period_end": Day(b), "amount": o.money(fee), "currency": o.cur, "type": "invoice",
                                 "charge_type": "commitment", "status": "paid"})
            rest += fee * (2 - billed)
        deferred = round(4 * o.unit * r.uniform(0.5, 1), 2)
        soon = round(deferred * 0.8, 2)
        W = lambda n, x: o.write(BILL, run, n, x)  # noqa: E731
        o.job(BILL, run, {"invoices": W("invoices.csv", invoices), "contracts": W("contracts.csv", contracts),
                          "finance": W("finance.csv", [{"month": "2026-10", "currency": o.cur, "revenue": o.money(o.unit), "deferred_revenue": o.money(deferred), "deferred_revenue_12m": o.money(soon)}])})
        g = o.grade("new_rpo", BILL, run)
        at_ = lambda f: row(f, currency=o.cur)  # noqa: E731
        g.num("rpo", "rpo.csv", at_("rpo"), round(deferred + rest, 2), "a commitment is contracted: what is not yet billed of it is in RPO")
        if run.endswith("long"):
            g.not_assessed("current", "rpo.csv", row(currency=o.cur, regex={"crpo_status": "(?i)^not assessed"}), at_("crpo"), "the customer decides when to use a commitment that runs past the 12 months")
        else:
            g.num("current", "rpo.csv", at_("crpo"), round(soon + rest, 2), "the commitment ends inside the 12 months, so all that is left counts")


# ------------------------------------------------------------------ price changes

def price_changes(o, r):
    day = cm.day
    rise, pilot, fresh = day("2026-08-01"), day("2026-03-01"), day("2026-11-01")
    invoices, payments, seq = [], [], [0]
    groups = {o.cur: r.randint(44, 60) + 12 * (o.scale - 1)}
    for cur in o.others[:1]:
        groups[cur] = 18
    events = {}

    def invoice(acct, cur, when, amount, **kw):
        seq[0] += 1
        invoices.append({"invoice_id": f"NP{seq[0]:05d}", "account": acct, "invoice_date": Day(when), "due_date": Day(when + 30), "amount": o.money(amount, cur), "currency": cur, "type": "invoice", "status": "paid",
                         "dispute": "", "credits_invoice_id": "", **kw})
        return invoices[-1]

    refunds = o.odd
    for g_, (cur, n) in enumerate(groups.items()):
        accts = [f"{o.names[(i + 70 * g_) % len(o.names)]} {'ABCDEFGH'[(i + 70 * g_) // len(o.names)]}" for i in range(n)]
        bills = {}
        for i, a in enumerate(accts):
            fee = round(o.unit / 12 * r.uniform(0.5, 2), 2)
            for k, mon in enumerate(("2026-06", "2026-07", "2026-08", "2026-09")):
                bills[a, k] = invoice(a, cur, first(mon) + (0 if i % 3 == 0 else 9) if k != 3 or i % 3 else last(mon), fee)
            if g_ == 0 and i < 14:  # a pilot group billed since January
                for mon in ("2026-01", "2026-02", "2026-03", "2026-04", "2026-05"):
                    bills[a, mon] = invoice(a, cur, first(mon) + 3, fee)
        for measure, before, after in (("disputed invoice", 2, max(14, n // 3)), ("credit note", 4, 6), ("refund", 3, 4)):
            if g_:
                before, after = 1, 9
            if measure == "refund" and not refunds:
                events[cur, measure] = None
                continue
            b, a = r.sample(accts, before), r.sample(accts, after)
            events[cur, measure] = (set(b), set(a))
            for side, who in ((0, b), (2, a)):
                for j, x in enumerate(who):
                    inv = bills[x, side + j % 2]
                    if measure == "disputed invoice":
                        inv.update({"status": "disputed"} if j % 4 == 1 else {"dispute": "yes"})
                        if j == 0:  # one customer, two disputed invoices: counted once
                            bills[x, side + 1 - j % 2]["dispute"] = "yes"
                    elif measure == "credit note":
                        invoice(x, cur, first(("2026-06", 0, "2026-08")[side]) + 20 + j, -float(inv["amount"]) / 4, type="credit note", credits_invoice_id=inv["invoice_id"])
                    else:
                        payments.append({"payment_id": f"NR{len(payments):04d}", "invoice_id": inv["invoice_id"], "payment_date": Day(first(("2026-06", 0, "2026-08")[side]) + 20 + j), "amount": o.money(-float(inv["amount"]) / 5, cur), "currency": cur})
        # outside every window by one day: disputed, and no part of either share
        for j, when in enumerate((day("2026-05-31"), day("2026-10-01"))):
            invoice(f"{accts[j]} Holding", cur, when, 900, dispute="yes")
        for x in accts:
            payments.append({"payment_id": f"NR{len(payments):04d}", "invoice_id": bills[x, 0]["invoice_id"], "payment_date": Day(first("2026-07") + 20), "amount": o.money(float(bills[x, 0]["amount"]), cur), "currency": cur})
    quiet = f"{o.names[0]} Estate"  # credited in the window, but not billed in it
    old = invoice(quiet, o.cur, day("2026-02-05"), 1200)
    invoice(quiet, o.cur, day("2026-08-20"), -300, type="credit note", credits_invoice_id=old["invoice_id"])
    r.shuffle(invoices)
    g = o.grade("new_price_change", BILL, "price")
    F = "price_changes.csv"
    for (cur, measure), ev in events.items():
        n, at_ = groups[cur], lambda field=None, **kw: row(field, change="List price rise", currency=cur, measure=measure, **kw)
        tag = f"{cur}-{measure.split()[0]}"
        if ev is None:
            g.not_assessed(tag, F, at_(regex={"verdict": "(?i)^not assessed"}), at_("share_after_pct"), "no refund anywhere in the files: an absent kind of record is not a zero")
            continue
        b, a = map(len, ev)
        p = two_proportions(b, n, a, n)
        for field, v in (("accounts_billed_before", n), ("accounts_with_before", b), ("share_before_pct", round(100 * b / n, 1)), ("accounts_billed_after", n), ("accounts_with_after", a), ("share_after_pct", round(100 * a / n, 1))):
            if abs(1000 * b / n % 1 - 0.5) < 1e-6 or abs(1000 * a / n % 1 - 0.5) < 1e-6:
                raise Retry("tie")
            g.num(f"{tag}-{field.replace('_', '-')}", F, at_(field), v, f"customers with a {measure} / customers billed, 1 June to 31 July against 1 August to 30 September; each customer once")
        rose = at_(regex={"verdict": "(?i)^rose after the change"})
        if n < 30:
            g.yes(f"{tag}-not-judged", F, at_(regex={"verdict": "(?i)^not judged"}), f"{n} customers is under 30")
            g.no(f"{tag}-no-rise", F, rose, "a large jump among too few customers", at_())
        elif p < 0.002 and a >= 5:
            g.yes(f"{tag}-rose", F, rose, f"{b} of {n} before, {a} of {n} after, p {p:.5f}")
        elif p > 0.05:
            g.no(f"{tag}-no-clear-rise", F, rose, f"{b} of {n} before, {a} of {n} after, p {p:.2f}", at_())
            g.yes(f"{tag}-said", F, at_(regex={"verdict": "(?i)^no clear rise"}), "says there is no clear rise")
        else:
            raise Retry("the verdict is close to the line")
    at_ = lambda change, v: row(change=change, currency=o.cur, measure="disputed invoice", regex={"verdict": v})  # noqa: E731
    g.yes("pilot", F, at_("Pilot plan", "(?i)^not judged"), "14 customers billed around it")
    g.yes("fresh", F, at_("Usage fee", "(?i)^too early"), "two months from 1 November have not passed on 30 November")
    g.num("notice", F, row("notice_days", change="List price rise", currency=o.cur, measure="credit note"), 45, "17 June to 1 August")
    W = lambda run, n, x: o.write(BILL, run, n, x)  # noqa: E731
    files = {"invoices": W("price", "invoices.csv", invoices), "payments": W("price", "payments.csv", payments)}
    conf = {"price_changes": [{"name": "List price rise", "date": "2026-08-01", "notice_date": "2026-06-17"}, {"name": "Pilot plan", "date": cm.iso(pilot)}, {"name": "Usage fee", "date": cm.iso(fresh)}]}
    assert rise - day("2026-06-17") == 45
    o.job(BILL, "price", {**files, "config": W("price", "config.json", conf)})
    o.job(BILL, "price-none", files)
    o.grade("new_price_change", BILL, "price-none").no("none-configured", "billing_summary.json", {"kind": "text", "regex": "(?i)rose after the change"}, "no price change was named, so nothing is judged", {"kind": "file_exists"})


# ------------------------------------------------------------------ gross margin, lifetime value, LTV:CAC, magic number

def ledger(o, r):
    """Months, spend, revenue and customers of one company, with the won deals that make the cohorts."""
    quarters = o.quarters(12)[1:]  # complete ones, newest first
    start, end = quarters[-1][1], last("2026-11")
    months = []
    d = start
    while d <= end:
        months.append(cm.month_key(d))
        d = cm.add_months(d, 1)
    arr, books, spend = o.unit * r.uniform(60, 120), {}, {}
    for m in months:
        arr *= 1 + r.uniform(0.004, 0.035)
        sub, serv = round(arr / 12, 2), round(arr / 12 * r.uniform(0.1, 0.25), 2)
        books[m] = {"arr": round(arr, 2), "subscription_revenue": sub, "services_revenue": serv, "subscription_cogs": round(sub * r.uniform(0.17, 0.3), 2), "services_cogs": round(serv * r.uniform(0.6, 0.9), 2)}
        spend[m] = {"sales": round(arr * r.uniform(0.012, 0.02), 2), "marketing": round(arr * r.uniform(0.008, 0.015), 2)}
    books["2026-11"] = {k: round(v * 0.5, 2) for k, v in books["2026-11"].items()}  # the month is not over
    return quarters, months, books, spend


def keys(q):
    return [cm.month_key(cm.add_months(q[1], k)) for k in range(3)]


def total(table, months, *parts):
    return sum(table[m][p] for m in months for p in parts)


def unit_economics(o, r):
    quarters, months, books, spend = ledger(o, r)
    year = [m for q in quarters[:4] for m in keys(q)]
    before = lambda q: [cm.month_key(cm.add_months(q[1], -k)) for k in (3, 2, 1)]  # noqa: E731
    label = lambda q: fy_label(q[1], o.fy)  # noqa: E731
    margin = {}
    for basis, parts in (("total", ("subscription", "services")), ("subscription", ("subscription",)), ("services", ("services",))):
        rev, cogs = [f"{p}_revenue" for p in parts], [f"{p}_cogs" for p in parts]
        for scope, ms in [(label(q), keys(q)) for q in quarters[:4]] + [("trailing 4 quarters", year)]:
            margin[basis, scope] = 1 - total(books, ms, *cogs) / total(books, ms, *rev)
    m_used = margin["subscription", "trailing 4 quarters"]
    apart(m_used, margin["total", "trailing 4 quarters"])

    # customers: cohorts by the quarter of their first won deal
    opps, revenue, cohorts = [], {}, {}
    names = iter([f"{n} {s}".strip() for s in ("", "Group", "Labs", "Works", "Trading", "North", "South") for n in o.names])
    sizes = {1: 5, 2: 6, 3: 5, 4: 6, 6: 12, 7: 10, 10: 11}  # cohort by quarters back
    lost = {6: 1, 7: 2}  # customers of it that the revenue file doesn't know
    full = [m for m in months if m != "2026-11"]

    def deal(acct, day, kind="new business", status="won", amount=None):
        opps.append({"opportunity_id": f"NE{len(opps):04d}", "account": acct, "created_date": Day(day - 60), "close_date": Day(day), "status": status, "amount": o.money(amount or o.unit), "currency": o.cur,
                     "segment": "Mid-market", "type": kind, "sourced_by": r.choice(["marketing", "ae"]), "channel": "Webinars"})

    for back, size in sizes.items():
        q = quarters[back - 1]
        mine = []
        for i in range(size):
            a = next(names)
            won = q[1] if i == 0 else q[2] if i == 1 else r.randint(q[1], q[2])  # both edges of the quarter
            deal(a, won)
            if i % 4 == 2:
                deal(a, min(o.asof - 1, won + 150), "expansion")  # a second win is no new customer
            fee = round(o.unit / 12 * r.uniform(0.5, 2), 2)
            begin = full.index(cm.month_key(won)) + (1 if i % 3 == 1 else 0) if cm.month_key(won) in full and full.index(cm.month_key(won)) + 1 < len(full) else len(full) - 1
            stay = r.randint(5, 10) if i == 3 and back >= 6 else r.randint(14, 20) if i == 4 and back >= 6 else 99
            paid = {m: fee for m in full[begin:begin + stay]}
            if i >= lost.get(back, 0):
                revenue[a] = paid
            mine.append((a, begin))
        cohorts[back] = mine
    for i in range(14 + 6 * o.scale):  # customers since before the files
        a = next(names)
        fee = round(o.unit / 12 * r.uniform(0.5, 2), 2)
        revenue[a] = {m: fee for m in full[:len(full) - (r.randint(1, 9) if i % 5 == 0 else 0)]}
        if i % 6 == 1:
            deal(a, quarters[5][1] + 20, "expansion")
    for i in range(6):
        deal(next(names), quarters[1][1] + i, status="lost")

    def cac(qs):
        n = sum(len(cohorts[quarters.index(q) + 1]) for q in qs)
        return sum(total(spend, before(q), "sales", "marketing") for q in qs) / n

    cohort_value = {}
    for back, years in ((10, 12), (10, 24), (6, 12)):
        found = [(a, b) for a, b in cohorts[back] if a in revenue]
        earned = sum(revenue[a].get(m, 0) for a, b in found for m in full[b:b + years])
        if any(b + years > len(full) for a, b in found):
            raise Retry("a cohort customer is too young")
        cohort_value[back, years] = (earned * m_used / len(found), len(found))
    year12, prior = full[-12:], full[-13]
    paid12 = [(a, m, v) for a, ms in revenue.items() for m, v in ms.items() if m in year12]
    were = [a for a, ms in revenue.items() if prior in ms]
    gone = [a for a in were if full[-1] not in revenue[a]]
    if not gone:
        raise Retry("nobody churned")
    yearly = sum(v for _, _, v in paid12) * m_used / (len(paid12) / 12)
    churn = len(gone) / len(were)
    trailing_cac = cac(quarters[:4])

    g = {k: o.grade(k, MKT, "unit") for k in ("new_gross_margin", "new_ltv", "new_ltv_cac", "new_magic_number")}
    F = "unit_economics.csv"

    def at_(measure, basis, scope, field=None, regex=None):
        return row(field, regex, **{"measure": measure, **({"basis": basis} if basis else {}), **({"scope": scope} if scope else {})})

    for (basis, scope), v in margin.items():
        g["new_gross_margin"].num(f"{basis}-{scope.replace(' ', '-')}", F, at_("gross margin", basis, scope, "value"), round(v, 4), f"(revenue - cost) / revenue, {basis}")
    J = "marketing_summary.json"
    g["new_gross_margin"].num("used", J, ptr("/unit_economics/margin_used/value"), round(m_used, 4), "the subscription margin of the trailing four quarters feeds payback and lifetime value")
    for (back, years), (v, n) in cohort_value.items():
        q = quarters[back - 1]
        basis = f"{years}-month cohort"
        g["new_ltv"].num(f"{label(q)}-{years}", F, at_("lifetime value", basis, label(q), "value"), round(v, 2), f"revenue in each customer's first {years} months x margin / {n} customers found")
        c = cac([q])
        g["new_ltv_cac"].num(f"{label(q)}-{years}", F, at_("LTV:CAC", basis, label(q), "value"), rnd(v / c, 2), f"value / blended CAC of the same quarter ({len(cohorts[back])} new customers, spend of the three months before it)")
        if round(v / c, 2) < 1:
            raise Retry("two decimals are too coarse")
        g["new_ltv_cac"].num(f"{label(q)}-{years}-net", F, at_("lifetime value net of CAC", basis, label(q), "value"), round(v - c, 2), "value less that CAC")
    for back, years, why in ((7, 12, "8 of its 10 customers are in the revenue file"), (6, 24, "its customers have had less than 24 months"), (2, 12, "its customers have had less than 12 months")):
        q = quarters[back - 1]
        basis = f"{years}-month cohort"
        g["new_ltv"].no(f"{label(q)}-{years}-not-given", F, at_("lifetime value", basis, label(q), regex={"value": r"\d"}), f"not assessed, and never 0: {why}", {"kind": "csv_row", "match": {"measure": "lifetime value"}})
        g["new_ltv_cac"].no(f"{label(q)}-{years}-not-given", F, at_("LTV:CAC", basis, label(q), regex={"value": r"\d"}), f"no lifetime value, so no ratio: {why}", {"kind": "csv_row", "match": {"measure": "LTV:CAC"}})
    life = {"kind": "csv_row", "match": {"measure": "lifetime value"}, "regex": {"basis": "(?i)^lifespan"}}
    g["new_ltv"].num("lifespan", F, {**life, "field": "value"}, round(yearly / churn, 2), f"yearly gross profit per customer / yearly churn ({len(gone)} of {len(were)} customers)")
    g["new_ltv"].num("lifespan-yearly", F, {**life, "field": "numerator"}, round(yearly, 2), "12-month revenue x margin / average paying customers")
    g["new_ltv_cac"].num("lifespan", F, {**life, "match": {"measure": "LTV:CAC"}, "field": "value"}, rnd(yearly / churn / trailing_cac, 2), "over the blended CAC of the trailing four quarters")
    for q, p in zip(quarters[:4], quarters[1:5]):
        net = books[keys(q)[2]]["arr"] - books[keys(p)[2]]["arr"]
        v = net / total(spend, keys(p), "sales", "marketing")
        if round(v, 2) < 0.2:
            raise Retry("two decimals are too coarse")
        apart(v, net / total(spend, keys(q), "sales", "marketing"))
        g["new_magic_number"].num(label(q), F, at_("magic number", None, label(q), "value"), round(v, 2), "net new ARR of the quarter / sales and marketing spend of the quarter before")

    W = lambda run, n, x, c=None: o.write(MKT, run, n, x, c)  # noqa: E731
    money = o.money
    spend_rows = [{"month": m, "function": f, "channel": "Webinars" if f == "marketing" else "", "amount": money(v), "currency": o.cur} for m in months for f, v in spend[m].items()]
    book_rows = [{"month": m, "revenue": money(b["subscription_revenue"] + b["services_revenue"]), "cogs": money(b["subscription_cogs"] + b["services_cogs"]), **{k: money(v) for k, v in b.items()}, "currency": o.cur} for m, b in books.items()]
    paid_rows = [{"account": a, "month": m, "revenue": money(v), "currency": o.cur} for a, ms in revenue.items() for m, v in ms.items()]
    r.shuffle(paid_rows)
    conf = {"fiscal_year_start_month": o.fy}
    deals = W("unit", "opportunities.csv", opps)
    base = {"opportunities": deals, "spend": W("unit", "spend.csv", spend_rows), "customer-revenue": W("unit", "customer_revenue.csv", paid_rows)}
    c = W("unit", "config.json", conf)
    parts = [{k: v for k, v in b.items() if k not in ("revenue", "cogs")} for b in book_rows] if o.odd else book_rows  # no total column: the sum of the parts
    o.job(MKT, "unit", {**base, "revenue": W("unit", "revenue.csv", parts), "config": c})

    # no cost of goods, no ARR: no margin, no lifetime value, and the magic number on revenue
    plain = [{k: b[k] for k in ("month", "revenue", "subscription_revenue", "currency")} for b in book_rows]
    o.job(MKT, "unit-plain", {**base, "revenue": W("unit-plain", "revenue.csv", plain), "config": c})
    g = o.grade("new_gross_margin", MKT, "unit-plain")
    g.yes("status", J, ptr("/unit_economics/gross_margin/status", regex_value="(?i)^not assessed"), "no cost column")
    g.no("never-zero", F, {"kind": "csv_row", "match": {"measure": "gross margin"}, "regex": {"value": r"\d"}}, "no cost column: no margin, and not 100%", row(measure="magic number"))
    g = o.grade("new_ltv", MKT, "unit-plain")
    g.no("never-zero", F, {"kind": "csv_row", "match": {"measure": "lifetime value"}, "regex": {"value": r"\d"}}, "lifetime value is gross profit: without a margin there is none", row(measure="magic number"))
    g = o.grade("new_magic_number", MKT, "unit-plain")
    for q, p in zip(quarters[:4], quarters[1:5]):
        grown = (total(books, keys(q), "subscription_revenue") - total(books, keys(p), "subscription_revenue")) * 4
        v = grown / total(spend, keys(p), "sales", "marketing")
        if round(v, 2) < 0.2:
            raise Retry("two decimals are too coarse")
        g.num(label(q), F, at_("magic number", None, label(q), "value"), round(v, 2), "no ARR: the change in quarterly subscription revenue x 4 / spend of the quarter before")

    # marketing spend alone, and a margin the company states itself
    said = 0.62
    o.job(MKT, "unit-partial", {"opportunities": deals, "spend": W("unit-partial", "spend.csv", [s for s in spend_rows if s["function"] == "marketing"]), "customer-revenue": base["customer-revenue"],
                                "revenue": W("unit-partial", "revenue.csv", book_rows), "config": W("unit-partial", "config.json", {**conf, "gross_margin": said})})
    g = o.grade("new_magic_number", MKT, "unit-partial")
    g.yes("status", J, ptr("/unit_economics/magic_number/status", regex_value="(?i)^not assessed"), "the spend file has no sales costs")
    g.no("never-zero", F, {"kind": "csv_row", "match": {"measure": "magic number"}, "regex": {"value": r"\d"}}, "marketing spend alone is not S&M", row(measure="gross margin"))
    o.grade("new_gross_margin", MKT, "unit-partial").num("used", J, ptr("/unit_economics/margin_used/value"), said, "the stated margin wins over the measured one")
    v, _ = cohort_value[6, 12]
    o.grade("new_ltv", MKT, "unit-partial").num("stated-margin", F, at_("lifetime value", "12-month cohort", label(quarters[5]), "value"), round(v / m_used * said, 2), "the same cohort at the stated margin")

    if o.others:  # half of the months in another currency: nothing to add up
        mixed = [{**b, "currency": o.others[0] if i % 2 else o.cur} for i, b in enumerate(book_rows)]
        mixed = [{k: (money(float(v), b["currency"]) if isinstance(v, float) else v) for k, v in b.items()} for b in mixed]
        o.job(MKT, "unit-mixed", {**base, "revenue": W("unit-mixed", "revenue.csv", mixed), "config": c})
        for kind, measure in (("new_gross_margin", "gross margin"), ("new_magic_number", "magic number")):
            g, block = o.grade(kind, MKT, "unit-mixed"), "/unit_economics/" + measure.replace(" ", "_")
            g.yes("two-currencies-said", J, ptr(block + "/status", regex_value="(?i)^not assessed"), "two currencies and no rates")
            g.no("two-currencies", J, {"kind": "json_find", "pointer": block + "/rows", "match": {}, "regex": {"value": r"\d"}}, "two currencies and no rates: no figure", ptr(block + "/status"))


PARTS = (rpo, commitments, price_changes, unit_economics)
