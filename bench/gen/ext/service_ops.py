"""Billing and collections, onboarding and support, the complete audit, and entry points no earlier run reached.

Everything here is derived from the company's world (contracts, invoices, won deals, employees, currencies) plus
synthetic records the world does not hold (payments, chases, provisioning, tickets, usage add-on orders). Expected
values come from this module's own model of those records and plain arithmetic over the rows it writes; no skill is
imported, run or copied. Definitions: the wiki pages named in each check's note, else the skill's documented method.

Scope notes
- Contracts with amendments or yearly uplifts stay out of the billing book: downstream.py owns ramps and superseding.
- Rollover is documented as "listed, not applied", so no check asks for a rolled-over balance.
- `service_steps.py` beside this file holds the run-time steps that only exist once a run has produced output
  (approving proposed changes, writing a decisions file from issues.csv, linking skill folders as audit evidence).
"""
import csv
import datetime as dt
import hashlib
import io
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as cm  # noqa: E402

WIKI = Path(__file__).resolve().parents[3] / "skills/revops-complete-audit/references/wiki"
STEPS = "{skills}/../bench/gen/ext/service_steps.py"
NO_CENTS = {"JPY", "KRW"}
FREQ = {"monthly": 1, "quarterly": 3, "annual": 12}
ZONE = {"USD": "America/New_York", "GBP": "Europe/London", "EUR": "Europe/Berlin", "CAD": "America/Toronto",
        "AUD": "Australia/Sydney", "JPY": "Asia/Tokyo", "CHF": "Europe/Zurich", "PLN": "Europe/Warsaw"}
TOL = 0.005
ANY = {"kind": "csv_row", "match": {}}


# ---------------------------------------------------------------- small helpers

class Out:
    """Collects one skill area's checks and jobs."""

    def __init__(self):
        self.jobs, self.checks, self.ids = [], [], set()

    def add(self, cid, skill, ftype, file, locate, *, run="main", cls=None, expect=None, requires=None, hard=False,
            note=""):
        expect = {"hit": True} if expect is None else expect
        if cls is None:
            cls = "numeric" if "value" in expect else "recall" if expect.get("hit", True) else "decoy"
        cid = re.sub(r"[^A-Za-z0-9_.:-]+", "-", cid)
        if cid in self.ids:
            raise ValueError(f"duplicate check id {cid}")
        self.ids.add(cid)
        c = {"id": cid, "skill": skill, "run": run, "class": cls, "finding_type": ftype, "output_file": file,
             "locate": locate, "expect": expect}
        if requires:
            c["requires"] = requires
        if hard:
            c["hard"] = True
        if note:
            c["note"] = note
        self.checks.append(c)

    def yes(self, cid, skill, ftype, file, locate, **kw):
        self.add(cid, skill, ftype, file, locate, **kw)

    def no(self, cid, skill, ftype, file, locate, requires, **kw):
        self.add(cid, skill, ftype, file, locate, expect={"hit": False}, requires=requires, **kw)

    def num(self, cid, skill, ftype, file, locate, value, **kw):
        self.add(cid, skill, ftype, file, locate, expect={"value": round(float(value), 4), "rel_tol": TOL}, **kw)

    def job(self, skill, run, steps, phase=4):
        self.jobs.append({"skill": skill, "run": run, "phase": phase, "steps": steps})


def row(match=None, regex=None, field=None):
    loc = {"kind": "csv_row", "match": match or {}}
    if regex:
        loc["regex"] = regex
    if field:
        loc["field"] = field
    return loc


def find(pointer, match=None, regex=None, field=None):
    loc = {"kind": "json_find", "pointer": pointer, "match": match or {}}
    if regex:
        loc["regex"] = regex
    if field:
        loc["field"] = field
    return loc


def val(pointer, **kw):
    return {"kind": "json_value", "pointer": pointer, **kw}


def has(pointer, value):
    return {"kind": "json_contains", "pointer": pointer, "value": value}


def exit_ok(code=0):
    return {"kind": "exit_code", "code": code}


def csv_text(columns, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(columns)
    for r in rows:
        w.writerow(["" if r.get(c) is None else r.get(c) for c in columns])
    return buf.getvalue()


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")


def write_json(path, obj):
    write(path, json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


def pick_index(slug, n):
    """A stable number per company, to vary which rarer plants and styles it gets."""
    return int(hashlib.sha256(slug.encode()).hexdigest()[:8], 16) % n


class Style:
    """How this company's finance and support exports write dates and money: one style per company."""

    def __init__(self, world):
        c = world["company"]
        self.kind = ("iso", "us", "long", "iso")[pick_index(c["slug"], 4)]
        self.money_kind = ("plain", "commas", "plain")[pick_index(c["slug"] + "m", 3)]

    def date(self, dn):
        if dn is None:
            return ""
        y, m, d = cm.ymd(dn)
        if self.kind == "us":
            return f"{m:02d}/{d:02d}/{y}"
        if self.kind == "long":
            return f"{d} {dt.date(y, m, d):%b} {y}"
        return f"{y:04d}-{m:02d}-{d:02d}"

    def money(self, x, currency):
        if x is None:
            return ""
        digits = 0 if currency in NO_CENTS else 2
        return f"{x:,.{digits}f}" if self.money_kind == "commas" else f"{x:.{digits}f}"


def rnd(x, currency):
    return float(round(x, 0 if currency in NO_CENTS else 2))


def wday(dn):
    return (dn + 3) % 7  # 1970-01-01 was a Thursday; Monday is 0


def add_bdays(dn, n, off=()):
    while n > 0:
        dn += 1
        if wday(dn) < 5 and dn not in off:
            n -= 1
    return dn


def bdays_between(a, b, off=()):
    """Working days d with a < d <= b (time-to-provision.md)."""
    return sum(1 for d in range(a + 1, b + 1) if wday(d) < 5 and d not in off)


# ---------------------------------------------------------------- billing and collections

BC = "billing-collections"
W_AR = "wiki: failure-modes/overdue-invoices-not-chased.md"
W_DSO = "wiki: metrics/days-sales-outstanding.md"
W_UB = "wiki: metrics/unbilled-usage-rate.md"
W_BURN = "wiki: metrics/commitment-burn-rate.md"
W_BBR = "wiki: metrics/bookings-billings-revenue.md"
W_BOOK = "wiki: failure-modes/booked-deal-differs-from-contract.md"
METRIC = {"usage": "API calls", "hybrid": "credits", "subscription": "automation runs", "services": "support minutes",
          "transactional": "orders processed", "hardware_service": "device readings"}
INV_COLS = ["invoice_id", "account", "contract_id", "invoice_date", "due_date", "period_start", "period_end", "amount",
            "currency", "type", "charge_type", "status", "payment_method", "credits_invoice_id", "owner", "dispute",
            "notes"]
CON_COLS = ["contract_id", "account", "deal_id", "start_date", "end_date", "term_months", "annual_value", "commitment",
            "commitment_period", "unit_rate", "overage_rate", "billing_frequency", "billing_timing", "payment_terms",
            "currency", "cancellable", "rollover", "pricing_model"]


class Book:
    """The billing book: contracts, invoices, payments, chases, usage and deals as plain records (day numbers)."""

    def __init__(self, world):
        self.w, c = world, world["company"]
        self.slug, self.seed = c["slug"], c["seed"]
        self.as_of = cm.day(c["as_of"])
        self.home = c["home_currency"]
        self.fx = c.get("fx_to_home") or {self.home: 1.0}
        self.names = {a["id"]: a["name"] for a in world["accounts"]}
        self.contracts, self.invoices, self.payments, self.chases, self.usage, self.deals = {}, [], [], [], [], []
        self.n = self.paid_rows = self.made = 0
        finance = [e["name"] for e in world["employees"] if e["role"] in ("finance", "csm", "revops") and
                   not e["departure_date"]]
        self.collectors = sorted(finance) or ["Accounts receivable"]

    def rng(self, purpose):
        return cm.stream(self.seed, f"{self.slug}/service_ops/{purpose}")

    def customer(self):
        """(id, name) of an account with no contract in the CRM; a small company runs out, then invented ones follow."""
        if self.spare_accounts:
            a = self.spare_accounts.pop()
            return a, self.names[a]
        self.made += 1
        r = self.rng(f"customer/{self.made}")
        taken = set(self.names.values())
        while True:
            name = cm.company_name(r)
            if name not in taken:
                break
        self.names[f"AX{self.made:04d}"] = name
        return f"AX{self.made:04d}", name

    def inv(self, k, date, amount, *, kind="recurring", type_="invoice", status=None, start=None, end=None, terms=None,
            method="bank transfer", ref=None, iid=None, account=None, currency=None):
        self.n += 1
        terms = (k["terms"] if k else 0) if terms is None else terms
        r = {"id": iid or f"BI{self.n:05d}", "contract": k["id"] if k else None,
             "account": account or k["account"], "date": date, "due": date + terms, "start": start, "end": end,
             "amount": amount, "currency": currency or k["currency"], "type": type_, "charge": kind,
             "status": status or "open", "method": method, "ref": ref, "owner": self.collectors[self.n % len(self.collectors)],
             "dispute": "", "notes": "", "dup": False}
        self.invoices.append(r)
        return r

    def pay(self, inv, date=None, amount=None):
        date = min(inv["due"] - 4 if date is None else date, self.as_of)
        self.paid_rows += 1
        self.payments.append({"id": f"PM{self.paid_rows:05d}", "invoice": inv["id"], "date": max(date, inv["date"]),
                              "amount": inv["amount"] if amount is None else amount, "currency": inv["currency"],
                              "method": inv["method"]})

    def unpay(self, inv):
        self.payments = [p for p in self.payments if p["invoice"] != inv["id"]]
        inv["status"] = "open"

    def chase(self, inv, date, owner=None, action="call"):
        self.chases.append({"invoice": inv["id"], "date": date, "action": action, "owner": owner or ""})

    # ---- my own arithmetic (method.md "AR ageing", "Days sales outstanding")
    def open_at(self, inv, day):
        if inv["type"] != "invoice" or inv["status"] == "void" or inv["date"] > day or (
                inv["status"] == "written off" and day >= self.as_of):
            return 0.0
        paid = sum(p["amount"] for p in self.payments if p["invoice"] == inv["id"] and p["date"] <= day)
        credit = sum(-c["amount"] for c in self.invoices if c["ref"] == inv["id"] and c["date"] <= day)
        return max(0.0, rnd(inv["amount"] - paid - credit, inv["currency"]))

    def at_purchase(self, inv):
        return inv["method"] == "card" and any(p["invoice"] == inv["id"] and p["date"] == inv["date"] for p in self.payments)

    def of(self, k, kinds=("recurring", "commitment")):
        return [i for i in self.invoices if i["contract"] == k["id"] and i["charge"] in kinds and i["status"] != "void"]


def schedule(k, as_of, until=None):
    """[(period start, period end, amount)] due by as_of: started (advance) or ended (arrears); all when until is None."""
    out, step, n = [], k["every"], 0
    while True:
        s = cm.add_months(k["start"], n * step)
        if s > k["end"]:
            return out
        e = min(cm.add_months(k["start"], (n + 1) * step) - 1, k["end"])
        due = s if k["timing"] == "advance" else e + 1
        if until is None or due <= until:
            out.append((s, e, rnd(k["annual"] * step / 12, k["currency"])))
        n += 1


def world_contracts(b):
    """Contracts the billing tool holds: live in the last year, billed plainly (no amendment, no yearly uplift)."""
    w, A = b.w, b.as_of
    amended = {a["contract_id"] for a in w["amendments"]}
    won = {o["id"]: o for o in w["opportunities"] if o["status"] == "won"}
    by = defaultdict(list)
    for i in w["invoices"]:
        if i["contract_id"] and i["invoice_date"] <= w["company"]["as_of"]:
            by[i["contract_id"]].append(i)
    taken, rows = set(), []
    for k in w["contracts"]:
        if k["id"] in amended or not k["annual_value"] or k["billing_frequency"] not in FREQ or k["end_date"] < cm.iso(A - 330):
            continue
        rec = {"id": k["id"], "account_id": k["account_id"], "account": b.names[k["account_id"]],
               "start": cm.day(k["start_date"]), "end": cm.day(k["end_date"]), "term": k["term_months"],
               "annual": k["annual_value"], "freq": k["billing_frequency"], "every": FREQ[k["billing_frequency"]],
               "timing": "advance", "terms": 45 if k["payment_terms"] == "Net 45" else 30, "currency": k["currency"],
               "cancellable": "no", "deal": won.get(k["opportunity_id"]), "role": None}
        if rec["end"] != cm.add_months(rec["start"], rec["term"]) - 1 or rec["start"] > A + 75:
            continue
        got = [i for i in by[k["id"]] if i["charge_type"] == "recurring"]
        plan = schedule(rec, A, A)
        regular = [i for i in got if i["type"] == "invoice"]
        credits = {i["credits_invoice_id"]: i for i in got if i["type"] == "credit_note"}
        net = sum(i["amount"] for i in got)
        want = sum(p[2] for p in plan)
        doubled = len(regular) == len(plan) + 1 and not credits and all(
            abs(i["amount"] - plan[0][2]) < 1 for i in regular)
        if not (abs(net - want) <= 1 or doubled) or any(abs(i["amount"] - plan[0][2]) > 1 for i in regular):
            continue
        rows.append((rec, regular, credits))
    rows.sort(key=lambda r: (r[0]["end"] < A, r[0]["id"]))
    for rec, regular, credits in rows[:260]:
        taken.add(rec["id"])
        b.contracts[rec["id"]] = rec
        rec["regular"] = []
        for i in sorted(regular, key=lambda i: (i["invoice_date"], i["id"])):
            inv = b.inv(rec, cm.day(i["invoice_date"]), rnd(i["amount"], rec["currency"]), start=cm.day(i["period_start"]),
                        end=cm.day(i["period_end"]), iid=i["id"])
            cr = credits.get(i["id"])
            if cr:
                b.inv(rec, cm.day(cr["invoice_date"]), -inv["amount"], type_="credit note", ref=inv["id"], iid=cr["id"],
                      status="applied")
            elif i["status"] == "paid" and inv["due"] + (i["days_late"] or 0) <= A:
                inv["status"] = "paid"
                b.pay(inv, inv["due"] + (i["days_late"] or 0))
            elif A - inv["due"] > 20:  # the world leaves it unpaid: someone is working it
                b.chase(inv, A - 6, inv["owner"], "call to accounts payable")
            rec["regular"].append(inv)
    return list(b.contracts.values())


def new_contract(b, cid, start, *, freq="annual", timing="advance", term=12, annual=None, terms=30, every=None,
                 currency=None, deal=True, bill=True, paid=True):
    """An order the CRM snapshot does not hold (signed on paper, or an add-on), on a real customer account."""
    r = b.rng("contract/" + cid)
    base = [k for k in b.contracts.values() if k["deal"]] or list(b.contracts.values())
    like = r.choice(base) if base else None
    acc, _ = b.customer()
    currency = currency or (like["currency"] if like else b.home)
    annual = annual or rnd(round((like["annual"] if like else 24000.0) * r.uniform(0.5, 1.1), -2) or 1200.0, currency)
    k = {"id": cid, "account_id": acc, "account": b.names[acc], "start": start, "end": cm.add_months(start, term) - 1,
         "term": term, "annual": annual, "freq": freq, "every": every or FREQ[freq], "timing": timing, "terms": terms,
         "currency": currency, "cancellable": "no", "deal": None, "role": None, "regular": []}
    if deal:
        k["deal"] = {"id": "D-" + cid, "close_date": cm.iso(start - r.randint(3, 20)), "amount": annual, "type": "new",
                     "currency": currency}
    b.contracts[cid] = k
    if bill:
        for s, e, amt in schedule(k, b.as_of, b.as_of):
            inv = b.inv(k, s if timing == "advance" else e + 1, amt, start=s, end=e)
            k["regular"].append(inv)
            if paid and inv["due"] <= b.as_of:
                inv["status"] = "paid"
                b.pay(inv)
    return k


def build_billing(world, root):
    o, b = Out(), Book(world)
    A = b.as_of
    used = {k["account_id"] for k in world["contracts"]}
    spare = sorted(a["id"] for a in world["accounts"] if a["id"] not in used and not a.get("duplicate_of"))
    counts = defaultdict(int)
    for n in b.names.values():
        counts[n] += 1
    b.spare_accounts = [a for a in spare if counts[b.names[a]] == 1]
    b.rng("spare").shuffle(b.spare_accounts)
    base = world_contracts(b)
    pool = [k for k in base if k["end"] >= A and k["start"] <= A]
    b.rng("pool").shuffle(pool)
    single = defaultdict(int)
    for k in b.w["contracts"]:
        single[k["account_id"]] += 1
    extra = [0]

    def take(test, fallback):
        for k in pool:
            if k["role"] is None and test(k):
                return k
        extra[0] += 1
        return fallback(f"KX{extra[0]:04d}")

    plain = lambda k: len(k["regular"]) == len(schedule(k, A, A)) and not any(  # noqa: E731
        c["ref"] in {i["id"] for i in k["regular"]} for c in b.invoices if c["ref"])
    natural = {"double": [], "rebill": []}
    for k in base:  # what the world already holds: the deal desk's double invoices and credit-and-rebill corrections
        if len(k["regular"]) == len(schedule(k, A, A)) + 1:
            natural["rebill" if any(c["contract"] == k["id"] and c["ref"] for c in b.invoices) else "double"].append(k)
            k["role"] = "world"

    plg = world["company"]["motion"] in ("plg", "hybrid")
    roles = {}

    def ar(name, lo, hi, terms=30):
        """A contract whose latest invoice is lo..hi days past due today, reopened."""
        dpd = lambda k: A - k["regular"][-1]["due"] if k["regular"] else -999  # noqa: E731
        k = take(lambda k: plain(k) and k["every"] > 1 and lo <= dpd(k) <= hi,
                 lambda cid: new_contract(b, cid, A - terms - (lo + hi) // 2, terms=terms, deal=False))
        k["role"] = name
        inv = k["regular"][-1]
        b.unpay(inv)
        b.chases = [c for c in b.chases if c["invoice"] != inv["id"]]
        roles[name] = (k, inv)
        return k, inv

    # --- collections
    ar("never_chased", 34, 88)
    _, i = ar("chase_gone_cold", 50, 120)
    b.chase(i, A - 34, i["owner"], "reminder email")
    _, i = ar("only_pre_due_reminder", 36, 80)
    b.chase(i, i["due"] - 3, i["owner"], "courtesy reminder before the due date")
    _, i = ar("chased_this_week", 34, 110)
    b.chase(i, A - 5, i["owner"], "call")
    ar("inside_30_days", 8, 29)
    _, i = ar("partly_paid", 34, 100)
    part = rnd(i["amount"] * 0.4, i["currency"])
    b.pay(i, i["due"] + 9, part)
    i["status"] = "partially paid"
    b.chase(i, A - 8, i["owner"], "agreed second instalment date")
    _, i = ar("settled_but_marked_open", 34, 120)
    half = rnd(i["amount"] / 2, i["currency"])
    b.pay(i, i["due"] - 2, half)
    b.pay(i, i["due"] + 6, rnd(i["amount"] - half, i["currency"]))
    _, i = ar("nobody_owns_it", 64, 170)
    i["owner"] = ""
    b.chase(i, A - 4, "", "automated reminder")
    _, i = ar("owner_on_the_chase_log", 64, 170)
    i["owner"] = ""
    b.chase(i, A - 4, b.collectors[0], "call")
    _, i = ar("in_dispute", 34, 110)
    i["dispute"], i["status"] = "quantity delivered is contested", "disputed"
    b.chase(i, A - 3, i["owner"], "sent to the account's success manager")
    _, i = ar("card_declined", 5, 28)
    i["status"], i["method"] = "failed", "card"
    _, i = ar("written_off", 95, 220)
    i["status"] = "written off"
    k = new_contract(b, "KX9090", A - 78, terms=90, deal=False)
    k["role"] = "net_90"
    roles["net_90"] = (k, k["regular"][-1])
    k = take(lambda k: plain(k) and k["every"] > 1 and k["regular"], lambda cid: new_contract(b, cid, A - 100))
    k["role"] = "voided_copy"
    v = b.inv(k, k["regular"][-1]["date"], k["regular"][-1]["amount"], start=k["regular"][-1]["start"],
              end=k["regular"][-1]["end"], status="void")
    roles["voided_copy"] = (k, v)

    # --- billed against the contract schedule
    k = take(lambda k: plain(k) and k["freq"] in ("quarterly", "monthly") and len(k["regular"]) >= 3,
             lambda cid: new_contract(b, cid, cm.add_months(cm.month_start(A), -10), freq="quarterly"))
    k["role"], miss = "missed_period", k["regular"][-2]
    b.invoices.remove(miss)
    b.payments = [p for p in b.payments if p["invoice"] != miss["id"]]
    b.chases = [c for c in b.chases if c["invoice"] != miss["id"]]
    k["regular"].remove(miss)
    roles["missed_period"] = (k, miss)
    k = new_contract(b, "KX9101", cm.add_months(cm.month_start(A), -3), bill=False)
    k["role"] = "never_set_up"
    roles["never_set_up"] = (k, None)
    k = take(lambda k: plain(k) and k["freq"] == "annual" and k["regular"] and A - k["regular"][-1]["date"] > 60,
             lambda cid: new_contract(b, cid, A - 120))
    k["role"], first = "billed_twice", k["regular"][-1]
    d = b.inv(k, first["date"] + 2, first["amount"], start=first["start"], end=first["end"])
    b.pay(d, d["due"] + 3)
    d["status"] = "paid"
    roles["billed_twice"] = (k, d)
    k = take(lambda k: plain(k) and k["regular"] and 40 < A - k["regular"][-1]["date"],
             lambda cid: new_contract(b, cid, A - 150))
    k["role"], first = "credited_and_rebilled", k["regular"][-1]
    b.unpay(first)
    b.chases = [c for c in b.chases if c["invoice"] != first["id"]]
    b.inv(k, first["date"] + 6, -first["amount"], type_="credit note", ref=first["id"], status="applied")
    again = b.inv(k, first["date"] + 7, first["amount"], start=first["start"], end=first["end"])
    b.pay(again, min(A, again["due"]))
    again["status"] = "paid"
    roles["credited_and_rebilled"] = (k, again)
    k = new_contract(b, "KX9102", cm.add_months(cm.month_start(A), -5), freq="quarterly", timing="arrears", deal=False)
    k["role"] = "billed_in_arrears"
    roles["billed_in_arrears"] = (k, None)
    k = new_contract(b, "KX9103", cm.add_months(cm.month_start(A), -14), freq="annual", term=36, every=36, deal=False)
    k["role"], k["freq"] = "prepaid_three_years", "upfront"
    roles["prepaid_three_years"] = (k, None)
    k = new_contract(b, "KX9104", cm.add_months(cm.month_start(A), -2), freq="monthly", timing="arrears")
    k["role"] = "monthly_arrears_first_invoice"
    roles["monthly_arrears_first_invoice"] = (k, None)
    k = take(lambda k: plain(k) and k["regular"], lambda cid: new_contract(b, cid, A - 90))
    k["role"] = "setup_fee_beside_subscription"
    s = b.inv(k, k["regular"][-1]["date"] + 1, rnd(k["annual"] * 0.08, k["currency"]), kind="one_time")
    b.pay(s)
    s["status"] = "paid"
    roles[k["role"]] = (k, s)
    start = cm.add_months(cm.month_start(A), -4)
    k = new_contract(b, "KX9105", start)
    k["role"], first = "first_invoice_late", k["regular"][0]
    late = 47
    b.unpay(first)
    first["date"], first["due"] = start + late, start + late + 30
    b.pay(first, first["due"] - 1)
    first["status"] = "paid"
    roles["first_invoice_late"] = (k, first)
    k = new_contract(b, "KX9106", start + 4)
    k["role"], first = "first_invoice_inside_30_days", k["regular"][0]
    b.unpay(first)
    first["date"], first["due"] = start + 4 + 27, start + 4 + 57
    b.pay(first, first["due"] - 1)
    first["status"] = "paid"
    roles["first_invoice_inside_30_days"] = (k, first)
    k = new_contract(b, "KX9107", cm.add_months(cm.month_start(A), 2), term=24)
    k["role"] = "starts_in_january"
    k["deal"]["close_date"] = cm.iso(A - 52)
    roles["starts_in_january"] = (k, None)
    k = new_contract(b, "KX9108", cm.add_months(cm.month_start(A), -7), term=36, deal=False)
    k["role"], k["cancellable"] = "cancellable_three_years", "yes"
    roles["cancellable_three_years"] = (k, None)
    k = new_contract(b, "KX9109", cm.add_months(cm.month_start(A), -7), term=36, deal=False)
    k["role"] = "committed_three_years"
    roles["committed_three_years"] = (k, None)

    # --- the same customer on a self-serve plan and a contract
    if plg:
        for name, cid, months in (("self_serve_kept_running", "KX9110", (-3, -2, -1)),
                                  ("self_serve_stopped_in_time", "KX9111", (-9, -8, -7))):
            k = new_contract(b, cid, cm.add_months(cm.month_start(A), -5), deal=False)
            k["role"] = name
            fee = rnd(k["annual"] / 60, k["currency"])
            for m in months:
                s = cm.add_months(cm.month_start(A), m)
                i = b.inv(None, s + 1, fee, account=k["account"], currency=k["currency"], method="card", start=s,
                          end=cm.add_months(s, 1) - 1, terms=0)
                b.pay(i, i["date"])
                i["status"] = "paid"
            roles[name] = (k, None)

    usage = usage_orders(b, world)
    dup = next((i for k in base if k["role"] is None and k["regular"] for i in k["regular"][-1:]), None)
    if dup:
        dup["dup"] = True
    facts = write_billing(b, o, world, root, roles, usage, natural, dup)
    return o, b, facts


def usage_orders(b, world):
    """Metered add-on orders with a commitment, a monthly minimum or pay as you go; monthly in arrears."""
    A = b.as_of
    heavy = world["company"]["model"] in ("usage", "hybrid")
    m0 = cm.month_start(A)
    month = lambda n: cm.add_months(m0, n)  # noqa: E731
    cur = sorted({k["currency"] for k in b.contracts.values()}) or [b.home]
    med = {c: statistics.median([k["annual"] for k in b.contracts.values() if k["currency"] == c] or [24000.0]) for c in cur}
    metric = METRIC[world["company"]["model"]]
    steady = [.07, .08, .08, .09, .10, .10, .11, .11, .12, .22, .17]         # crosses the commitment in October
    early = [.08, .09, .10, .11, .12, .12, .13, .15, .16, .17, .17]          # crosses in September
    flat = [.07] * 11
    spec = [  # name, start offset in months, commitment period, share of commitment used per month, planted fault
        ("october_never_invoiced", -10, "term", early, ("skip", "2026-10")),
        ("overage_at_the_committed_rate", -10, "term", early, ("low", "2026-10")),
        ("overage_billed_right", -10, "term", early, None),
        ("inside_commitment", -10, "term", flat, None),
        ("pay_as_you_go", -10, None, flat, None),
        ("pay_as_you_go_month_missed", -10, None, flat, ("skip", "2026-08")),
        ("monthly_minimum_spike", -10, "monthly", [.8, .7, .9, .6, .8, .7, 1.4, .5, .6, .9, .7], ("skip", "2026-07")),
        ("monthly_minimum_billed", -10, "monthly", [.8, .7, .9, .6, .8, .7, 1.4, .5, .6, .9, .7], None),
        ("overage_rate_missing", -10, "term", early, None),
        ("yearly_commitment_reset", -17, "annual", [.09] * 11 + [.13] + [.08] * 6, None),
        ("burning_fast", -5, "term", [.10, .12, .13, .14, .15, .15], None),
        ("barely_used", -10, "term", [.03] * 11, None),
        ("credit_after_the_invoice", -10, "term", early, ("credit", "2026-10")),
        ("billed_above_the_meter", -10, "term", steady, ("high", "2026-10")),
        ("no_period_on_the_invoice", -10, "term", steady, ("noperiod", "2026-10")),
    ]
    if not heavy:
        keep = {"october_never_invoiced", "inside_commitment", "pay_as_you_go", "overage_at_the_committed_rate",
                "monthly_minimum_spike", "yearly_commitment_reset", "barely_used", "overage_billed_right"}
        spec = [s for s in spec if s[0] in keep]
    out = {}
    for n, (name, off, period, shares, fault) in enumerate(spec):
        r = b.rng("usage/" + name)
        currency = cur[n % len(cur)]
        start = month(off)
        term = 24 if period == "annual" else 12
        commit = rnd(max(round(med[currency] * r.uniform(0.2, 0.5), -2), 600.0), currency)
        if period == "monthly":
            commit = rnd(round(commit / 10, -1), currency)
        acc, _ = b.customer()
        units_full = 120000 if period != "monthly" else 12000
        rate = float(f"{commit / units_full:.3g}")
        over = float(f"{rate * 1.4:.3g}")
        k = {"id": f"UO{n + 1:03d}", "account_id": acc, "account": b.names[acc], "start": start,
             "end": cm.add_months(start, term) - 1, "term": term, "annual": None, "commit": 0 if period is None else commit,
             "period": period, "rate": rate, "over": None if name == "overage_rate_missing" else over, "freq": "monthly"
             if period in (None, "monthly") else "annual", "every": 1 if period in (None, "monthly") else 12,
             "timing": "advance", "terms": 30, "currency": currency, "cancellable": "no", "deal": None, "role": name,
             "regular": [], "usage": True, "name": name, "fault": fault, "months": []}
        b.contracts[k["id"]] = k
        if period:
            plan = dict(k, annual=commit * 12 if period == "monthly" else commit)
            for s, e, amt in schedule(plan, A, A):
                i = b.inv(k, s, amt, kind="commitment", start=s, end=e)
                if i["due"] <= A:
                    b.pay(i)
                    i["status"] = "paid"
        drawn = 0.0
        for j, share in enumerate(shares):
            ms = cm.add_months(start, j)
            units = int(round(units_full * share / 10)) * 10 + r.randint(0, 9)
            b.usage.append({"contract": k["id"], "month": cm.month_key(ms), "metric": metric, "quantity": units})
            if period == "monthly" or (period == "annual" and j == 12):
                drawn = 0.0
            value = units * rate
            if period is None:
                billable, expect = units, value
            else:
                left = max(0.0, k["commit"] - drawn)
                billable = max(0.0, (value - left) / rate)
                expect = billable * over
            drawn += value
            rec = {"month": cm.month_key(ms), "start": ms, "units": units, "billable": billable, "expect": expect,
                   "invoiced": 0.0, "closed": cm.add_months(ms, 1) - 1 + 15 <= A}
            k["months"].append(rec)
            if billable <= 0 or not rec["closed"] or k["over"] is None:
                continue
            kind = fault[0] if fault and fault[1] == rec["month"] else None
            if kind == "skip":
                continue
            amt = rnd(billable * rate if kind == "low" else expect * 1.3 if kind == "high" else expect, currency)
            when = cm.add_months(ms, 1) + 4
            i = b.inv(k, when, amt, kind="usage", start=None if kind == "noperiod" else ms,
                      end=None if kind == "noperiod" else cm.add_months(ms, 1) - 1)
            rec["invoiced"] = amt
            if i["due"] <= A:
                b.pay(i)
                i["status"] = "paid"
            if kind == "credit":
                back = rnd(amt * 0.35, currency)
                b.inv(k, when + 12, -back, kind="usage", type_="credit note", ref=i["id"], status="applied", start=ms,
                      end=cm.add_months(ms, 1) - 1)
                rec["invoiced"] = rnd(amt - back, currency)
        k["drawn"] = drawn
        out[name] = k
    return out


STATUS = {"open": "Open", "paid": "Paid", "partially paid": "Partially paid", "failed": "Failed", "disputed": "Disputed",
          "void": "Void", "written off": "Written off", "applied": "Applied"}
CHARGE = {"recurring": ("subscription", "recurring", "Subscription"), "commitment": ("commitment", "commitment", "Commitment"),
          "usage": ("overage", "usage", "Usage"), "one_time": ("implementation", "setup", "One-time")}


def bucket(dpd):
    return "Current" if dpd <= 0 else "1-30" if dpd <= 30 else "31-60" if dpd <= 60 else "61-90" if dpd <= 90 else "91+"


def month_totals(b, cur, months):
    out = dict.fromkeys(months, 0.0)
    for i in b.invoices:
        m = cm.month_key(i["date"])
        if i["currency"] == cur and i["status"] != "void" and m in out:
            out[m] += i["amount"]
    return out


def dso(b, cur, month_start):
    """(AR, simple, countback) at the end of a month; None where the method does not say (no billing to count back)."""
    end = cm.add_months(month_start, 1) - 1
    live = [i for i in b.invoices if i["currency"] == cur and i["status"] != "void" and not b.at_purchase(i)]
    ar = sum(b.open_at(i, end) for i in live)
    billed = lambda ms: sum(i["amount"] for i in live if cm.month_start(i["date"]) == ms)  # noqa: E731
    first = billed(month_start)
    if first <= 0 or ar <= 0:
        return ar, None, None
    simple, left, days, ms = ar / first * (end - month_start + 1), ar, 0.0, month_start
    for _ in range(24):
        got, n = billed(ms), cm.add_months(ms, 1) - ms
        if got <= 0:
            return ar, simple, None
        if left <= got:
            return ar, simple, days + left / got * n
        left, days, ms = left - got, days + n, cm.add_months(ms, -1)
    return ar, simple, None


def write_billing(b, o, world, root, roles, usage, natural, dup):
    A, st, f = b.as_of, Style(world), root / BC
    v = pick_index(b.slug + "v", 3)
    rows = []
    for i in b.invoices:
        r = {"invoice_id": i["id"], "account": i["account"], "contract_id": i["contract"] or "",
             "invoice_date": st.date(i["date"]), "due_date": st.date(i["due"]), "period_start": st.date(i["start"]),
             "period_end": st.date(i["end"]), "amount": st.money(i["amount"], i["currency"]), "currency": i["currency"],
             "type": i["type"], "charge_type": CHARGE[i["charge"]][v], "status": STATUS[i["status"]],
             "payment_method": i["method"] if i["type"] == "invoice" else "", "credits_invoice_id": i["ref"] or "",
             "owner": i["owner"] if i["type"] == "invoice" else "", "dispute": i["dispute"], "notes": i["notes"]}
        rows.append((i["date"], i["id"], r))
        if i["dup"]:
            rows.append((i["date"], i["id"], dict(r)))
    acc = b.customer()[1]
    clash = {"invoice_id": "BX70001", "account": acc, "invoice_date": st.date(A - 61), "due_date": st.date(A - 31 - 8),
             "currency": b.home, "type": "invoice", "charge_type": CHARGE["one_time"][v], "status": "Open",
             "owner": b.collectors[0]}
    rows += [(A - 61, "BX70001", {**clash, "amount": st.money(a, b.home)}) for a in (4100.0, 1400.0)]
    rows.sort(key=lambda r: (r[0], r[1]))
    write(f / "invoices.csv", csv_text(INV_COLS, [r[2] for r in rows]))
    words = {"monthly": "Monthly", "quarterly": "Quarterly", "annual": "Annual", "upfront": "Upfront"}
    cons = []
    for k in sorted(b.contracts.values(), key=lambda k: k["id"]):
        u = k.get("usage")
        cons.append({"contract_id": k["id"], "account": k["account"], "deal_id": k["deal"]["id"] if k["deal"] else "",
                     "start_date": st.date(k["start"]), "end_date": st.date(k["end"]), "term_months": k["term"],
                     "annual_value": "" if u else st.money(k["annual"], k["currency"]),
                     "commitment": (k["commit"] or ("0" if k["id"][-1] in "13579" else "")) if u else "",
                     "commitment_period": (k["period"] or "") if u else "", "unit_rate": k["rate"] if u else "",
                     "overage_rate": (k["over"] or "") if u else "", "billing_frequency": words[k["freq"]],
                     "billing_timing": k["timing"], "payment_terms": f"Net {k['terms']}", "currency": k["currency"],
                     "cancellable": k["cancellable"], "rollover": ("yes" if k["name"] == "barely_used" else "no") if u else "",
                     "pricing_model": "usage" if u else "subscription"})
    write(f / "contracts.csv", csv_text(CON_COLS, cons))
    write(f / "usage.csv", csv_text(["contract_id", "month", "metric", "quantity"],
                                    [{"contract_id": x["contract"], **x} for x in b.usage]))
    write(f / "payments.csv", csv_text(["payment_id", "invoice_id", "payment_date", "amount", "currency", "payment_method"], [
        {"payment_id": p["id"], "invoice_id": p["invoice"], "payment_date": st.date(p["date"]),
         "amount": st.money(p["amount"], p["currency"]), "currency": p["currency"], "payment_method": p["method"]}
        for p in b.payments]))
    write(f / "chases.csv", csv_text(["invoice_id", "date", "action", "owner"], [
        {"invoice_id": c["invoice"], "date": st.date(c["date"]), "action": c["action"], "owner": c["owner"]}
        for c in sorted(b.chases, key=lambda c: (c["date"], c["invoice"]))]))
    deals = [{"deal_id": k["deal"]["id"], "account": k["account"], "contract_id": k["id"],
              "close_date": st.date(cm.day(k["deal"]["close_date"])), "start_date": st.date(k["start"]),
              "amount": st.money(k["deal"]["amount"], k["deal"]["currency"]), "currency": k["deal"]["currency"],
              "status": "Closed Won", "type": k["deal"]["type"], "_m": k["deal"]["close_date"][:7], "_a": k["deal"]["amount"]}
             for k in sorted(b.contracts.values(), key=lambda k: k["id"]) if k["deal"]]
    write(f / "deals.csv", csv_text(["deal_id", "account", "contract_id", "close_date", "start_date", "amount", "currency",
                                     "status", "type"], deals))
    # finance's own books: deferred revenue moves by billings less revenue, plus the change in unbilled receivables
    m0 = cm.month_start(A)
    starts = [cm.add_months(m0, n) for n in range(-7, 0)]
    months = [cm.month_key(s) for s in starts]
    fin, gap = [], {}
    curs = sorted({i["currency"] for i in b.invoices})
    for cur in curs:
        t = month_totals(b, cur, months)
        if min(t.values()) <= 0:
            continue
        rev = sum(t.values()) / len(t)
        deferred, unbilled = rev * 14, rev * 0.2
        for n, m in enumerate(months):
            new = rev * (0.2 + 0.01 * (n % 3))
            revenue = rev * (1 + 0.01 * n)
            if n:
                deferred += t[m] - revenue + (new - unbilled)
            if n == 3:
                deferred += t[m] * 0.07      # a deferral booked twice and never reversed
                gap[cur] = (m, t[m] * 0.07)
            if n == 5:
                deferred += t[m] * 0.01      # rounding-sized: inside the 2% tolerance
            unbilled = new
            fin.append({"month": m, "currency": cur, "revenue": f"{revenue:.2f}", "deferred_revenue": f"{deferred:.2f}",
                        "unbilled_receivables": f"{unbilled:.2f}"})
    if fin:
        write(f / "finance.csv", csv_text(["month", "currency", "revenue", "deferred_revenue", "unbilled_receivables"], fin))
    extra = [a for n in ("payments", "deals", "chases") + (("finance",) if fin else ()) for a in (f"--{n}", f"./{n}.csv")]
    write_json(f / "args.json", {"extra_args": extra})

    # ------------------------------------------------ checks
    FI, AR, UB, CB, BURN, FIRST, RPO, S = ("findings.csv", "ar_ageing.csv", "usage_billing.csv", "contract_billing.csv",
                                          "commitment_burn.csv", "first_invoice.csv", "rpo_inputs.csv", "billing_summary.json")
    yes, no, num = (lambda fn: lambda cid, ft, file, loc, *a, **kw: fn("bc-" + cid, BC, ft, file, loc, *a, **kw))(o.yes), \
        (lambda fn: lambda cid, ft, file, loc, *a, **kw: fn("bc-" + cid, BC, ft, file, loc, *a, **kw))(o.no), \
        (lambda fn: lambda cid, ft, file, loc, *a, **kw: fn("bc-" + cid, BC, ft, file, loc, *a, **kw))(o.num)
    kind = lambda k, sid, more="": row({"kind": k}, {"subject": rf"^{re.escape(sid)}\b.*{more}"})  # noqa: E731
    unchased = {"never_chased": False, "chase_gone_cold": False, "only_pre_due_reminder": True}
    for name, hard in unchased.items():
        i = roles[name][1]
        yes(name, "not_chased", FI, kind("Not chased", i["id"]), hard=hard, note=f"{W_AR}; {name}: {A - i['due']} days past due")
    for name in ("chased_this_week", "inside_30_days", "partly_paid", "settled_but_marked_open", "owner_on_the_chase_log",
                 "net_90", "voided_copy", "written_off"):
        i = roles[name][1]
        no(name, "not_chased", FI, kind("Not chased", i["id"]), kind("Not chased", roles["never_chased"][1]["id"]),
           hard=name in ("partly_paid", "settled_but_marked_open"), note=f"{W_AR}; {name}")
    first = next((c for c in b.invoices if c["ref"] and c["contract"] == roles["credited_and_rebilled"][0]["id"]), None)
    no("credited-not-open", "not_chased", AR, row({"invoice_id": first["ref"]}, {"open_balance": r"^[0-9.]*[1-9]"}), ANY,
       note=f"{W_AR}; the invoice was credited in full")
    i = roles["partly_paid"][1]
    num("partly-paid-balance", "ar_open_balance", AR, row({"invoice_id": i["id"]}, field="open_balance"), b.open_at(i, A),
        note=f"{W_AR}; {i['amount']} less one part payment")
    yes("no-owner", "no_owner", FI, kind("No owner", roles["nobody_owns_it"][1]["id"]), note=W_AR)
    no("owner-in-log", "no_owner", FI, kind("No owner", roles["owner_on_the_chase_log"][1]["id"]),
       kind("No owner", roles["nobody_owns_it"][1]["id"]), hard=True, note=f"{W_AR}; the chase log names the owner")
    yes("disputed", "disputed_invoice", FI, kind("Disputed", roles["in_dispute"][1]["id"]), note=W_AR)
    yes("failed", "failed_payment", FI, kind("Failed payment", roles["card_declined"][1]["id"]), note=W_AR)
    for name, ftype, label in (("never_chased", "disputed_invoice", "Disputed"), ("partly_paid", "failed_payment", "Failed payment")):
        real = roles["in_dispute" if label == "Disputed" else "card_declined"][1]["id"]
        no(f"not-{ftype}", ftype, FI, kind(label, roles[name][1]["id"]), kind(label, real), note=f"{W_AR}; only overdue")
    k, i = roles["net_90"]
    no("net-90-not-overdue", "net_90_overdue", AR, row({"invoice_id": i["id"]}, {"days_past_due": r"^[1-9]"}), ANY,
       note=f"{W_AR}; issued {A - i['date']} days ago on net 90")
    yes("net-90-terms", "long_payment_terms", FI, row({"kind": "Long payment terms"}, {"subject": rf"^{k['id']}\b"}),
        note="documented: over net 30")
    no("net-30-terms", "long_payment_terms", FI, row({"kind": "Long payment terms"}, {"subject": r"^KX9101\b"}), ANY)
    for name in ("never_chased", "nobody_owns_it", "inside_30_days"):
        i = roles[name][1]
        yes("bucket-" + name, "ar_bucket", AR, row({"invoice_id": i["id"], "bucket": bucket(A - i["due"])}),
            note=f"{W_AR}; due {cm.iso(i['due'])}, as of {cm.iso(A)}")
    open_rows = [(i, b.open_at(i, A)) for i in b.invoices if i["type"] == "invoice"]
    for cur in curs:
        mine = [(i, x) for i, x in open_rows if i["currency"] == cur and x > 0]
        if not mine:
            continue
        num(f"ar-{cur}", "ar_total", S, val(f"/ageing/totals/{cur}/open"), sum(x for _, x in mine),
            note=f"{W_DSO}; amount less payments and credits, {len(mine)} open invoices, {cur} only")
        for bk in ("Current", "1-30", "31-60", "61-90", "91+"):
            x = sum(x for i, x in mine if bucket(A - i["due"]) == bk)
            if x:
                num(f"ar-{cur}-{bk}", "ar_bucket_total", S, val(f"/ageing/totals/{cur}/buckets/{bk}"), x, note=W_AR)
        oct_ = cm.add_months(m0, -1)
        ar, simple, count = dso(b, cur, oct_)
        at = {"month_end": cm.iso(m0 - 1), "currency": cur}
        if simple:
            num(f"dso-ar-{cur}", "dso_ar", "dso.csv", row(at, field="ar"), ar, note=W_DSO)
            if simple > 15:  # printed to a tenth or a whole day
                yes(f"dso-simple-{cur}", "dso_simple", "dso.csv", row(at, {"dso_simple": near(simple)}), cls="recall",
                    note=f"{W_DSO}; {simple:.2f} days")
        if count:
            yes(f"dso-countback-{cur}", "dso_countback", "dso.csv", row(at, {"dso_countback": near(count)}), cls="recall",
                note=f"{W_DSO}; {count:.2f} days")
    k, miss = roles["missed_period"]
    yes("missed-period", "schedule_underbilled", FI, kind("Schedule underbilled", k["id"]), note=W_BOOK)
    yes("missed-period-named", "schedule_underbilled", CB,
        row({"contract_id": k["id"]}, {"missing_periods": re.escape(cm.iso(miss["start"]))}), note=f"{W_BOOK}; documented: names the period")
    num("missed-period-amount", "schedule_difference", CB, row({"contract_id": k["id"]}, field="difference"), -miss["amount"],
        note=W_BOOK)
    yes("never-set-up", "billing_not_set_up", FI, kind("Billing not set up", "KX9101"), note=W_BOOK)
    no("set-up", "billing_not_set_up", FI, kind("Billing not set up", "KX9106"), kind("Billing not set up", "KX9101"), note=W_BOOK)
    yes("billed-twice", "schedule_overbilled", FI, kind("Schedule overbilled", roles["billed_twice"][0]["id"]), note=W_BOOK)
    for n, k in enumerate(natural["double"][:4]):
        yes(f"world-double-{n}", "schedule_overbilled", FI, kind("Schedule overbilled", k["id"]),
            note=f"{W_BOOK}; the deal desk's planted double invoice, seen from billing")
    for n, k in enumerate(natural["rebill"][:4] + [roles["credited_and_rebilled"][0]]):
        yes(f"rebill-{n}", "schedule_overbilled", CB, row({"contract_id": k["id"], "flag": "Matches"}), cls="decoy",
            note=f"{W_BOOK}; invoice, credit note and rebill net to the schedule")
    for name, hard in {"billed_in_arrears": True, "prepaid_three_years": False, "setup_fee_beside_subscription": True,
                       "monthly_arrears_first_invoice": True}.items():
        yes("sched-" + name, "schedule_matches", CB, row({"contract_id": roles[name][0]["id"], "flag": "Matches"}), cls="decoy",
            hard=hard, note=f"{W_BOOK}; {name}")
    plain = [k for k in b.contracts.values() if k["role"] is None and k["regular"] and k["start"] <= A][:6]
    for n, k in enumerate(plain):
        yes(f"sched-ok-{n}", "schedule_matches", CB, row({"contract_id": k["id"], "flag": "Matches"}), cls="decoy",
            note=f"{W_BOOK}; {k['freq']}, {len(k['regular'])} invoices as scheduled")
    yes("sched-later", "schedule_matches", CB, row({"contract_id": "KX9107", "flag": "Starts later"}), cls="decoy", note=W_BOOK)
    # first invoice
    yes("first-late", "late_first_invoice", FI, kind("Late first invoice", "D-KX9105"), note=f"{W_AR}; 47 days after the start")
    num("first-late-days", "days_to_first_invoice", FIRST, row({"deal_id": "D-KX9105"}, field="days_to_first_invoice"), 47,
        note=W_AR)
    yes("first-never", "won_not_invoiced", FI, kind("Won, not invoiced", "D-KX9101"), note=W_AR)
    for cid in ("KX9106", "KX9107"):
        no("first-has-" + cid, "won_not_invoiced", FI, kind("Won, not invoiced", "D-" + cid), kind("Won, not invoiced", "D-KX9101"),
           hard=cid == "KX9107", note=f"{W_AR}; {roles_of(roles, cid)}")
    for cid, want, hard in (("KX9106", "On time", False), ("KX9107", "Starts later", False), ("KX9104", "On time", True)):
        yes("first-" + cid, "late_first_invoice", FIRST, row({"deal_id": "D-" + cid, "flag": want}), cls="decoy", hard=hard,
            note=f"{W_AR}; {roles_of(roles, cid)}")
    # double billing on two motions
    if "self_serve_kept_running" in roles:
        a, z = roles["self_serve_kept_running"][0], roles["self_serve_stopped_in_time"][0]
        loc = lambda k: row({"kind": "Possible double billing"}, {"subject": re.escape(k["account"])})  # noqa: E731
        yes("self-serve-double", "double_billing", FI, loc(a), note="wiki: BIL-Q10, failure-modes/self-serve-and-sales-split.md")
        no("self-serve-stopped", "double_billing", FI, loc(z), loc(a), note="the card plan ended before the contract began")
    # usage
    m10 = "2026-10"
    flag = lambda u, m, fl, c="recall", ft="usage_flag", **kw: yes(  # noqa: E731
        f"use-{u}-{m}", ft, UB, row({"contract_id": usage[u]["id"], "month": m, "flag": fl}), cls=c,
        **{"note": f"{W_UB}; {u}", **kw}) if u in usage else None
    flag("october_never_invoiced", m10, "Unbilled usage", ft="unbilled_usage")
    flag("pay_as_you_go_month_missed", "2026-08", "Unbilled usage", ft="unbilled_usage")
    flag("monthly_minimum_spike", "2026-07", "Unbilled usage", ft="unbilled_usage", hard=True)
    flag("overage_at_the_committed_rate", m10, "Underbilled usage", ft="underbilled_usage", hard=True)
    flag("credit_after_the_invoice", m10, "Underbilled usage", ft="underbilled_usage", hard=True)
    flag("billed_above_the_meter", m10, "Billed above usage", ft="billed_above_usage")
    flag("overage_billed_right", m10, "Billed", "decoy", "unbilled_usage")
    flag("overage_billed_right", "2026-11", "Not yet due", "decoy", "unbilled_usage")
    flag("inside_commitment", m10, "Within commitment", "decoy", "unbilled_usage")
    flag("pay_as_you_go", "2026-08", "Billed", "decoy", "unbilled_usage")
    flag("pay_as_you_go", "2026-11", "Not yet due", "decoy", "unbilled_usage")
    flag("monthly_minimum_billed", "2026-07", "Billed", "decoy", "unbilled_usage", hard=True)
    flag("monthly_minimum_billed", m10, "Within commitment", "decoy", "unbilled_usage")
    flag("yearly_commitment_reset", "2026-05", "Billed", "decoy", "unbilled_usage", hard=True)
    flag("yearly_commitment_reset", "2026-06", "Within commitment", "decoy", "unbilled_usage", hard=True)
    flag("no_period_on_the_invoice", m10, "Billed", "decoy", "unbilled_usage", hard=True)
    for name, k in usage.items():
        if k["fault"] and k["fault"][0] in ("skip", "low"):
            m = next(m for m in k["months"] if m["month"] == k["fault"][1])
            num(f"use-{name}-billable", "billable_usage", UB, row({"contract_id": k["id"], "month": m["month"]}, field="billable"),
                m["expect"], note=f"{W_UB}; {m['units']} units, {m['billable']:.0f} billable")
            num(f"use-{name}-unbilled", "unbilled_amount", UB, row({"contract_id": k["id"], "month": m["month"]}, field="unbilled"),
                m["expect"] - m["invoiced"], note=W_UB)
    k = usage.get("overage_rate_missing")
    if k:
        yes("terms-missing", "usage_terms_missing", FI, row({"kind": "Usage terms missing"}, {"subject": rf"^{k['id']}\b"}),
            note="wiki: areas/billing-collections.md")
        yes("not-priced-at-a-guess", "usage_not_assessed", UB,
            row({"contract_id": k["id"], "month": m10}, {"flag": r"(?i)^not assessed"}), cls="decoy", hard=True, note=W_UB)
    no("terms-complete", "usage_terms_missing", FI,
       row({"kind": "Usage terms missing"}, {"subject": rf"^{usage['inside_commitment']['id']}\b"}), ANY)
    for cur in curs:
        closed = [m for k in usage.values() if k["currency"] == cur and k["over"] for m in k["months"]
                  if m["closed"] and m["billable"] > 0]
        if closed:
            tol = lambda m: max(1.0, TOL * m["expect"])  # noqa: E731
            num(f"use-rate-billable-{cur}", "unbilled_rate_inputs", S, val(f"/usage/rate/{cur}/billable"),
                sum(m["expect"] for m in closed), note=W_UB)
            lost = sum(m["expect"] - m["invoiced"] for m in closed if m["invoiced"] < m["expect"] - tol(m))
            if lost:
                num(f"use-rate-unbilled-{cur}", "unbilled_rate_inputs", S, val(f"/usage/rate/{cur}/unbilled"), lost, note=W_UB)
    burn = {"october_never_invoiced": "Commitment used up", "burning_fast": "Early renewal", "barely_used": "Slow burn",
            "inside_commitment": "On pace", "yearly_commitment_reset": "On pace", "pay_as_you_go": "Pay as you go"}
    for name, want in burn.items():
        if name in usage:
            yes("burn-" + name, "commitment_burn", BURN, row({"contract_id": usage[name]["id"], "flag": want}),
                cls="decoy" if want in ("On pace", "Pay as you go") else "recall", hard=name == "yearly_commitment_reset",
                note=f"{W_BURN}; {name}")
    # the three books
    for cur, (m, x) in gap.items():
        at = {"grain": "month", "period": m, "currency": cur}
        yes(f"gap-{cur}", "reconciliation_gap", FI, row({"kind": "Reconciliation gap", "currency": cur}, {"subject": rf"^{m}\b"}),
            note=W_BBR)
        bt = month_totals(b, cur, [months[5], m])
        num(f"billings-{cur}", "billings_total", "bookings_billings_revenue.csv", row(at, field="billings_total"), bt[m], note=W_BBR)
        no(f"gap-small-{cur}", "reconciliation_gap", FI,
           row({"kind": "Reconciliation gap", "currency": cur}, {"subject": rf"^{months[5]}\b"}),
           row({"kind": "Reconciliation gap", "currency": cur}, {"subject": rf"^{m}\b"}), note=f"{W_BBR}; 1% off, tolerance 2%")
    if deals:
        by = defaultdict(float)
        for d in deals:
            if "2026-06" <= d["_m"] <= "2026-10":  # whole months before the as-of date
                by[d["currency"], d["_m"]] += d["_a"]
        for (cur, m), x in sorted(by.items(), key=lambda t: -t[1])[:2]:
            num(f"bookings-{cur}-{m}", "bookings_total", "bookings_billings_revenue.csv",
                row({"grain": "month", "period": m, "currency": cur}, field="bookings_total"), x, note=W_BBR)
    for cid, name in (("KX9109", "committed_three_years"), ("KX9108", "cancellable_three_years")):
        k = b.contracts[cid]
        plan = schedule(k, A)
        left = sum(p[2] for p in plan) - sum(i["amount"] for i in k["regular"])
        num("rpo-" + name, "unbilled_contracted", RPO, row({"contract_id": cid}, field="unbilled_contracted"), left,
            note="wiki: failure-modes/rpo-read-as-forecast.md")
    yes("rpo-in", "rpo_scope", RPO, row({"contract_id": "KX9109", "in_rpo_input": "yes"}))
    yes("rpo-out", "rpo_scope", RPO, row({"contract_id": "KX9108", "in_rpo_input": "no"}), cls="decoy",
        note="cancellable: outside remaining performance obligations")
    yes("same-id-clash", "conflicting_invoice_id", S, {"kind": "text", "regex": "BX70001"}, cls="messy",
        note="two different rows, one id: documented as left out and named")
    no("same-id-clash-not-open", "conflicting_invoice_id", AR, row({"invoice_id": "BX70001"}), ANY, cls="messy")
    yes("exit", "clean_exit", S, exit_ok(), cls="robust")
    return {"gap": gap}


def near(x):
    """A regex for x printed to a tenth or to a whole number, allowing one step of rounding either way."""
    vals = {f"{x + d:.1f}" for d in (-0.05, 0, 0.05)}
    vals |= {v[:-2] for v in vals if v.endswith(".0")} | {f"{x:.0f}", f"{x:.0f}.0", f"{x:.2f}"}
    return "^(" + "|".join(sorted(re.escape(v) for v in vals)) + ")$"


def roles_of(roles, cid):
    return next((n for n, (k, _) in roles.items() if k["id"] == cid), cid)


def build(world, data_dir):
    from ext import service_audit, service_runs, service_support
    data_dir = Path(data_dir)
    billing, book, facts = build_billing(world, data_dir)
    parts = [billing, service_support.build_support(world, data_dir, book),
             service_audit.build_audit(world, data_dir, book, facts)]
    parts.append(service_runs.build_runs(world, data_dir, book, [c for p in parts for c in p.checks]))
    return {"jobs": [j for p in parts for j in p.jobs], "checks": [c for p in parts for c in p.checks]}


# ---------------------------------------------------------------- wiki pages this module's checks stand on

DATA_PAGES = {   # pages cited by the checks that read data (billing, onboarding and support, forecast calls, skill outputs as evidence)
    "areas/billing-collections.md": ["usage_terms_missing"],
    "areas/onboarding-implementation.md": ["kickoff_before_access", "kickoff_late"],
        "failure-modes/booked-deal-differs-from-contract.md": ["billing_not_set_up", "finding_from_skill_output", "healthy_evidence_not_diagnosed",
        "schedule_difference", "schedule_matches", "schedule_overbilled", "schedule_underbilled"],
    "failure-modes/conflicting-metric-definitions.md": ["finding_from_skill_output"],
        "failure-modes/context-lost-at-cs-handoff.md": ["csm_not_before_close", "finding_from_skill_output", "handoff_field_named",
        "handoff_incomplete", "no_handoff_record"],
    "failure-modes/forecast-call-on-stale-data.md": ["cutoff_changed_after"],
    "failure-modes/forecast-without-category-rules.md": ["commit_rule_break"],
    "failure-modes/manual-provisioning-after-close.md": ["finding_from_skill_output"],
    "failure-modes/onboarding-without-success-criteria.md": ["exit_without_first_value", "finding_from_skill_output", "no_success_criteria"],
        "failure-modes/overdue-invoices-not-chased.md": ["ar_bucket", "ar_bucket_total", "ar_open_balance", "days_to_first_invoice",
        "disputed_invoice", "failed_payment", "finding_from_skill_output", "healthy_evidence_not_diagnosed", "late_first_invoice", "net_90_overdue",
        "no_owner", "not_chased", "won_not_invoiced"],
    "failure-modes/quote-order-mismatch.md": ["finding_from_skill_output", "healthy_evidence_not_diagnosed"],
    "failure-modes/renewals-worked-late.md": ["finding_from_skill_output"],
    "failure-modes/reviews-without-actions.md": ["call_action_status"],
    "failure-modes/rpo-read-as-forecast.md": ["unbilled_contracted"],
    "failure-modes/self-serve-and-sales-split.md": ["double_billing"],
    "failure-modes/side-terms-outside-deal-desk.md": ["finding_from_skill_output"],
    "failure-modes/sla-breaches-not-tracked.md": ["finding_from_skill_output"],
    "failure-modes/stale-pipeline.md": ["finding_from_skill_output"],
    "failure-modes/unbilled-usage.md": ["finding_from_skill_output", "healthy_evidence_not_diagnosed"],
    "failure-modes/unclear-discount-authority.md": ["finding_from_skill_output"],
    "failure-modes/unreliable-loss-reasons.md": ["finding_from_skill_output"],
        "failure-modes/untiered-support-load.md": ["finding_from_skill_output", "healthy_evidence_not_diagnosed", "ticket_share_over_revenue",
        "tickets_without_account", "top_tier_not_faster"],
    "failure-modes/usage-forecast-as-bookings.md": ["finding_from_skill_output"],
    "metrics/bookings-billings-revenue.md": ["billings_total", "bookings_total", "reconciliation_gap"],
    "metrics/commitment-burn-rate.md": ["commitment_burn"],
    "metrics/crm-update-cutoff-compliance.md": ["cutoff_deals_assessed", "cutoff_not_updated"],
    "metrics/days-sales-outstanding.md": ["ar_total", "dso_ar", "dso_countback", "dso_simple"],
    "metrics/first-response-time.md": ["first_response_median", "hours_late"],
    "metrics/onboarding-duration.md": ["onboarding_past_target"],
    "metrics/sla-compliance-rate.md": ["sla_below_goal", "sla_breach", "sla_compliance", "sla_escalation", "tickets_due"],
    "metrics/tickets-per-account-by-tier.md": ["tickets_per_account"],
    "metrics/time-to-provision.md": ["provisioned_late", "time_to_provision_days"],
    "metrics/time-to-value.md": ["first_value_is_go_live", "first_value_overdue", "time_to_value_days"],
        "metrics/unbilled-usage-rate.md": ["billable_usage", "billed_above_usage", "unbilled_amount", "unbilled_rate_inputs", "unbilled_usage",
        "underbilled_usage", "usage_not_assessed"],
    "metrics/won-without-provisioning.md": ["metering_not_confirmed", "won_without_provisioning", "wwp_denominator"],
    "templates/closed-won-handoff-package.md": ["csm_not_before_close", "handoff_field_named", "handoff_incomplete", "no_handoff_record"],
}


def _covered():
    from ext import service_catalog
    pages = service_catalog.covered()
    for page, types in DATA_PAGES.items():
        pages[page] |= set(types)
    return {page: sorted(types) for page, types in sorted(pages.items())}


WIKI_COVERED = _covered()   # {wiki page path under references/wiki: finding types}
