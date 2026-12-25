"""Eval data for revops-billing-collections: contracts, invoices, payments, usage, chases and finance figures for
each company, built from its won deals, with the expected answers worked out from the skill's method page.

Contracts come from a sample of each company's won deals (same deal ids, accounts, terms and products). Invoices,
payments, usage and the collections log come from this module's own random stream. Everything is billed cleanly by
construction (flat schedules, one-time fees on their own invoice, usage overage in arrears at the overage rate,
payments inside the terms or a few weeks late), then known problems are planted on top and every section is worked
out again over the whole file.

As of 2026-11-30, a month end: November is still open, so DSO, commitment burn and the finance check stop at
October (method.md, "Days sales outstanding").
"""

import datetime as dt
import os
import random
from fractions import Fraction

SKILL = "revops-billing-collections"
DIR = "billing-collections"
CODE = "BC"
USAGE_COS = ("quillmesh", "brackenfold")
KINDS = ["Not chased", "No owner", "Failed payment", "Disputed", "Unbilled usage", "Underbilled usage",
         "Billed above usage", "Commitment used up", "Early renewal", "Slow burn", "Schedule underbilled",
         "Schedule overbilled", "Short last period", "Billing not set up", "Possible double billing", "Won, not invoiced",
         "Late first invoice", "Reconciliation gap", "Usage terms missing", "Long payment terms", "DSO above median"]

# Per company: sample size, payment delay against the due date (days), share of monthly contract invoices paid by
# card on the day, self-serve card accounts, and the plants. AR plants are extra services invoices on a sampled
# contract, dated so that the days past due land exactly where wanted.
PLAN = {
    "quillmesh": {"n": 30, "delay": (-20, 6), "card": 0.7, "selfserve": 10, "failed": 2, "double": True,
                  "usage": {"used_up": 2, "early": 1, "slow": 1, "payg": 1}, "disputed_overage": True,
                  "ar": ["edge_chase", "partial"], "fee": [1200, 2400, 3600]},
    "tallowfin": {"n": 70, "delay": (-10, 15), "ar": ["stale_chase", "edge_owner", "edge_bucket", "disputed"],
                  "long_terms": (1, 45), "late_first": [45, 30, 31], "not_set_up": True, "starts_later": True,
                  "overbilled": "annual", "gap": ("2026-08", Fraction(12, 100)), "fee": [9600, 12000, 18000]},
    "corvaneth": {"n": 60, "delay": (8, 28), "ar": ["old_no_chase", "edge_bucket", "disputed"],
                  "long_terms": (0.5, (60, 90)), "late_first": [52, 30, 31], "underbilled": "year2", "starts_later": True,
                  "gap": ("2026-05", Fraction(-9, 100)), "fee": [12000, 25000, 30000]},
    "brackenfold": {"n": 28, "delay": (-5, 20), "usage": {"used_up": 1, "early": 1, "slow": 1, "billed_above": 1,
                                                           "terms_missing": 1},
                    "ar": ["mid_chase_stale", "owner_61", "partial"], "underbilled": "quarterly", "late_first": [35],
                    "fee": [3000, 4500, 7500]},
    "pebbleward": {"n": 36, "delay": (-15, 5), "card": 0.7, "selfserve": 12, "failed": 3, "double": True,
                   "underbilled": "monthly", "overbilled": "monthly_card", "not_set_up": True, "starts_later": True,
                   "ar": ["mid_no_chase", "partial"], "fee": [600, 900, 1500]},
    "sorrelhaze": {"n": 99, "delay": (-5, 25), "ar": ["edge_chase", "disputed"], "late_first": ["services40"],
                   "not_set_up": True, "starts_later": True, "gap": ("2026-09", Fraction(15, 100)),
                   "fee": [4500, 6000, 9000]},
}

# AR plants: (label, days past due, invoice owner?, chase: None | days before the as-of date, chase owner?, extra)
AR = {
    "edge_chase": [("31 days past due, never chased", 31, True, None, False, ""),
                   ("30 days past due, never chased (edge: not yet over 30)", 30, True, None, False, "")],
    "stale_chase": [("75 days past due, last chased 40 days ago", 75, True, 40, True, "")],
    "edge_owner": [("61 days past due, chased by an automated reminder, no owner", 61, False, 6, False, ""),
                   ("60 days past due, no owner (edge: not yet over 60)", 60, False, 6, False, "")],
    "edge_bucket": [("90 days past due, owned and chased (edge: still 61-90)", 90, True, 5, True, ""),
                    ("91 days past due, owned and chased (edge: first day of 91+)", 91, True, 5, True, "")],
    "disputed": [("40 days past due, disputed, owned and chased", 40, True, 8, True, "disputed")],
    "old_no_chase": [("120 days past due, owned, never chased", 120, True, None, False, "")],
    "mid_chase_stale": [("45 days past due, last chased 20 days ago", 45, True, 20, True, "")],
    "owner_61": [("61 days past due, chased by an automated reminder, no owner", 61, False, 6, False, "")],
    "mid_no_chase": [("50 days past due, owned, never chased", 50, True, None, False, "")],
    "partial": [("10 days past due, 40% paid", 10, True, None, False, "partial")],
}


def command(spec, base, slug):
    d = f"{base}/{DIR}"
    return (f"python3 skills/{SKILL}/scripts/billing_collections.py --invoices {d}/invoices.csv "
            f"--payments {d}/payments.csv --contracts {d}/contracts.csv "
            + (f"--usage {d}/usage.csv " if slug in USAGE_COS else "")
            + f"--deals {d}/deals.csv --chases {d}/chases.csv --finance {d}/finance.csv --as-of 2026-11-30 "
            f"--out out/evals/{slug}/{DIR}")


def money(c):
    return f"{c / 100:.2f}"


def month_of(d):
    return f"{d.year}-{d.month:02d}"


def first_of(d):
    return d.replace(day=1)


def write(world, out, key, mk):
    B = Build(world, mk)
    B.make()
    B.write_files(os.path.join(out, DIR))
    B.plant(out, key)


class Build:
    def __init__(self, world, mk):
        self.w, self.mk = world, mk
        self.spec = world["spec"]
        self.slug = self.spec["slug"]
        self.p = PLAN[self.slug]
        self.cur = self.spec["currency"]
        self.rng = random.Random(f"{self.slug}:billing-collections:{world['seed']}")
        self.AS = mk.AS_OF
        self.usage_co = self.slug in USAGE_COS
        self.prods = {p[0]: p for p in self.spec["products"]}
        self.contracts, self.deals, self.invoices, self.chases, self.usage = [], [], [], [], {}

    # ---------------------------------------------------------------- helpers
    def acc(self, aid):
        return self.w["acc_by_id"][aid]["name"]

    def add_inv(self, c, deal, date, ps, pe, amount_c, charge, terms=None, method=None, owner=None, units="", rate=""):
        terms = c["terms"] if terms is None else terms
        inv = {"account": c["account"] if c else deal["account"] if deal else "", "contract": c["id"] if c else "",
               "deal": deal["id"] if deal else "", "date": date, "due": date + dt.timedelta(days=terms),
               "ps": ps, "pe": pe, "amount": amount_c, "charge": charge, "status": "", "method": method or "",
               "units": units, "rate": rate, "owner": owner if owner is not None else (deal["owner"] if deal else ""),
               "dispute": "", "notes": "", "pays": [], "natural": True, "c": c}
        self.invoices.append(inv)
        return inv

    def periods(self, c):
        """Period starts of a contract's schedule that have started by the as-of date."""
        out, k = [], 0
        while True:
            ps = self.mk.add_months(c["start"], k * c["freq"])
            if ps > self.AS or ps > c["end"]:
                return out
            out.append(ps)
            k += 1

    # ---------------------------------------------------------------- sample and contracts
    def make(self):
        w, mk, rng, p = self.w, self.mk, self.rng, self.p
        skip = set(w["protected"]) | set(w.get("zero_amount") or ())
        for k in ("dup_deal", "orphan_deal", "dup_id"):
            v = w.get(k)
            if isinstance(v, dict):
                skip |= {v.get("of"), v.get("id")}
            elif v:
                skip.add(v)
        won = [o for o in w["opps"] if o["status"] == "won" and o["id"] not in skip and o["account"] in w["acc_by_id"]
               and o["amount"] > 0]
        self.used_accounts = set()
        if self.usage_co:
            pool = [o for o in won if mk.D(2025, 12, 5) <= o["closed"] <= mk.D(2026, 7, 25) and o["term"] == 12
                    and any(self.prods[x][3] == "usage" for x, _ in o["lines"])]
        else:
            pool = [o for o in won if mk.D(2025, 6, 1) <= o["closed"] <= mk.D(2026, 10, 10)]
        pool = sorted(pool, key=lambda o: o["id"])
        # picked first, so the sample can't take them: a deal never invoiced, and one that starts after the as-of date
        self.not_set_up = self.starts_later = None
        plant_deals = []
        if p.get("not_set_up"):
            cand = sorted([o for o in won if o["recurring_net"] > 0 and mk.D(2026, 6, 1) <= o["closed"] <= mk.D(2026, 9, 25)],
                          key=lambda o: o["id"])
            plant_deals.append(("not_set_up", rng.choice(cand)))
        if p.get("starts_later"):
            cand = sorted([o for o in won if o["recurring_net"] > 0 and o["closed"] >= mk.D(2026, 9, 1)
                           and o not in [x for _, x in plant_deals]], key=lambda o: o["id"])
            plant_deals.append(("starts_later", rng.choice(cand)))
        pool = [o for o in pool if o not in [x for _, x in plant_deals]]
        sample = sorted(rng.sample(pool, min(p["n"], len(pool))), key=lambda o: (o["closed"], o["id"]))
        if p.get("underbilled") == "year2" and not any(self._year2_ok(o) for o in sample):
            extra = sorted([o for o in won if o["term"] >= 24 and o not in sample
                            and mk.D(2024, 12, 1) <= o["closed"] <= mk.D(2025, 10, 15)], key=lambda o: o["id"])
            sample = sorted(sample + [rng.choice(extra)], key=lambda o: (o["closed"], o["id"]))
        for o in sample:
            self.add_deal(o)
        for kind, o in plant_deals:
            if kind == "not_set_up":
                self.not_set_up = self.add_deal(o, freq=12, invoice=False)
            else:
                self.starts_later = self.add_deal(o, start=mk.D(2027, 1, 1), invoice=False)
        self.usage_plants()
        self.selfserve()
        self.schedule_plants()
        self.late_first()
        self.ar_plants()
        self.assign_ids()
        self.pay()
        self.ar_plant_payments()
        self.routine_chases()

    def _year2_ok(self, o):
        start = self._start(o)
        return o["term"] >= 24 and self.mk.D(2025, 12, 1) <= self.mk.add_months(start, 12) <= self.mk.D(2026, 10, 31)

    def _start(self, o):
        if self.usage_co:
            return self.mk.add_months(first_of(o["closed"]), 1)
        r = random.Random(f"{self.slug}:billing-collections:start:{o['id']}")
        s = o["closed"] + dt.timedelta(days=r.randint(1, 10))
        return s if s.day <= 28 else self.mk.add_months(first_of(s), 1)

    def add_deal(self, o, freq=None, start=None, invoice=True):
        mk, rng, p = self.mk, self.rng, self.p
        d = 1 - Fraction(str(o["discount"])) / 100
        start = start or self._start(o)
        acc = self.acc(o["account"])
        self.used_accounts.add(acc)
        owner = mk.rep_name(self.w, o["owner"])
        end = mk.add_months(start, o["term"]) - dt.timedelta(days=1)
        deal = {"id": o["id"], "account": acc, "close": o["closed"], "start": start, "amount": o["amount"],
                "owner": owner, "contracts": [], "term": o["term"]}
        self.deals.append(deal)
        sub_list = sum(self.prods[x][2] * q for x, q in o["lines"] if self.prods[x][3] == "recurring")
        use_lines = [(x, q) for x, q in o["lines"] if self.prods[x][3] == "usage"]
        one_list = sum(self.prods[x][2] * q for x, q in o["lines"] if self.prods[x][3] == "one_time")
        if not self.usage_co and use_lines:
            sub_list += sum(self.prods[x][2] * q for x, q in use_lines)
            use_lines = []
        pay = rng.choices([x for x, _ in self.spec["payment"]], [wt for _, wt in self.spec["payment"]])[0]
        f = freq or {"monthly": 1, "quarterly": 3, "annual_upfront": 12, "net_30": 12}[pay]
        terms = 30
        lt = p.get("long_terms")
        if lt and (lt[0] < 1 and rng.random() < lt[0]):
            terms = rng.choice(lt[1])
        method = "bank transfer"
        if p.get("card") and f == 1:
            method = "card" if rng.random() < p["card"] else "direct debit"
        num = o["id"][2:]
        base = {"account": acc, "deal": o["id"], "start": start, "end": end, "term": o["term"], "terms": terms,
                "method": method, "owner": owner}
        if sub_list:
            av = int(round(sub_list * d / 12)) * 12
            c = dict(base, id=f"C-{num}", kind="sub", annual_value=av, freq=f, fee=av * f // 12 * 100)
            self.contracts.append(c)
            deal["contracts"].append(c)
        if use_lines:
            x, q = use_lines[0]
            if self.slug == "quillmesh":
                rate = int(round(self.prods[x][2] * 100 * d))           # cents per million events
                units = max(12, int(round(q / 4)) * 4)
                metric = "million events"
            else:
                rate = int(round(self.prods[x][2] / 10 * d))           # cents per shipment (list is per thousand)
                units = q * 1000
                metric = "shipments"
            uf = 12 if rng.random() < 0.5 or self.slug == "quillmesh" else 3
            commit = units * rate
            c = dict(base, id=f"U-{num}", kind="usage", commitment=commit, commit_units=units, rate=rate,
                     overage=int(round(rate * 1.25)), freq=uf, fee=commit * uf // 12, metric=metric,
                     base_units=units / 12, terms=30, method="bank transfer")
            self.contracts.append(c)
            deal["contracts"].append(c)
        deal["one_time"] = int(round(one_list * d)) * 100 if one_list else 0
        if not deal["contracts"]:
            deal["services_only"] = True
        if invoice:
            self.bill_deal(deal)
        return deal

    def bill_deal(self, deal):
        for c in deal["contracts"]:
            for ps in self.periods(c):
                pe = min(self.mk.add_months(ps, c["freq"]) - dt.timedelta(days=1), c["end"])
                self.add_inv(c, deal, ps, ps, pe, c["fee"], "subscription" if c["kind"] == "sub" else "commitment",
                             method=c["method"])
        if deal["one_time"] and deal["start"] <= self.AS:
            host = deal["contracts"][0] if deal["contracts"] else None
            inv = self.add_inv(host, deal, deal["start"], deal["start"], deal["start"], deal["one_time"], "services",
                               terms=host["terms"] if host else 30, method="bank transfer")
            inv["notes"] = "one-time services"

    # ---------------------------------------------------------------- usage
    def usage_plants(self):
        if not self.usage_co:
            return
        mk, rng = self.mk, self.rng
        oct31 = mk.D(2026, 10, 31)
        U = [c for c in self.contracts if c["kind"] == "usage"]
        want = self.p["usage"]
        roles = {}
        by_start = sorted(U, key=lambda c: (c["start"], c["id"]))
        for c in by_start:
            if c["start"] <= mk.D(2026, 2, 1) and sum(r == "used_up" for r in roles.values()) < want.get("used_up", 0):
                roles[c["id"]] = "used_up"
        for c in by_start:
            if c["id"] in roles:
                continue
            if mk.D(2026, 4, 1) <= c["start"] <= mk.D(2026, 7, 1) and "early" not in roles.values() and want.get("early"):
                roles[c["id"]] = "early"
        for c in by_start:
            if c["id"] in roles:
                continue
            if mk.D(2026, 3, 1) <= c["start"] <= mk.D(2026, 6, 1) and "payg" not in roles.values() and want.get("payg"):
                roles[c["id"]] = "payg"
        for c in by_start:
            if c["id"] in roles:
                continue
            if "slow" not in roles.values() and want.get("slow"):
                roles[c["id"]] = "slow"
        for c in U:
            roles.setdefault(c["id"], "on_pace")
        assert sum(r == "used_up" for r in roles.values()) == want.get("used_up", 0), roles
        factor = {"used_up": 1.8, "early": 1.4, "slow": 0.5, "on_pace": 0.93, "payg": 1.0}
        self.burn = {}
        for c in U:
            c["role"] = roles[c["id"]]
            if c["role"] == "payg":
                c.update(kind="payg", commitment=None, freq=None)
            for attempt in range(80):
                months, m = [], c["start"]
                while m <= oct31 and m <= c["end"]:
                    months.append(m)
                    m = mk.add_months(m, 1)
                f = factor[c["role"]]
                units = [max(1, int(round(c["base_units"] * f * rng.uniform(0.9, 1.1)))) for _ in months]
                c["months"] = list(zip(months, units))
                if c["kind"] == "payg":
                    break
                b = self.burn_of(c)
                if b["flag"] == {"used_up": "Commitment used up", "early": "Early renewal", "slow": "Slow burn",
                                 "on_pace": "On pace"}[c["role"]] and not b["edge"]:
                    if c["role"] != "used_up" or sum(1 for x in self.bill_units(c) if x[1] > 0) >= 2:
                        break
            else:
                raise RuntimeError(f"no clean usage pattern for {c['id']} ({c['role']})")
            if c["kind"] != "payg":
                self.burn[c["id"]] = self.burn_of(c)
        if want.get("terms_missing"):
            slow = next(c for c in U if c["role"] == "slow")
            slow["terms_missing"] = True
        # usage invoices, monthly in arrears on the 3rd
        self.usage_plan = {}
        deal_of = {d["id"]: d for d in self.deals}
        used = [c for c in U if c["role"] == "used_up"]
        for c in U:
            if c["kind"] == "payg":       # pay as you go: no commitment invoices
                self.invoices = [i for i in self.invoices if i["contract"] != c["id"]]
        for c in U:
            deal = deal_of[c["deal"]]
            over = [m for m, bu in self.bill_units(c) if bu > 0]
            for m, bu in self.bill_units(c):
                if bu <= 0:
                    continue
                rate = c["rate"] if c["kind"] == "payg" else c["overage"]
                note = "Billed"
                if used and c is used[0] and m == over[0]:
                    # first overage month of the first used-up contract: never invoiced
                    self.usage_plan[(c["id"], month_of(m))] = ("Unbilled usage", bu, 0)
                    continue
                if self.slug == "quillmesh" and len(used) > 1 and c is used[1] and m == over[-2]:
                    rate = c["rate"]              # overage billed at the committed rate
                    note = "Underbilled usage"
                inv_date = mk.add_months(m, 1) + dt.timedelta(days=2)
                self.add_inv(c, deal, inv_date, m, mk.add_months(m, 1) - dt.timedelta(days=1), bu * rate,
                             "usage" if c["kind"] == "payg" else "overage", units=bu, rate=money(rate),
                             method="bank transfer")
                self.usage_plan[(c["id"], month_of(m))] = (note, bu, bu * rate)
        if self.p.get("disputed_overage"):
            inv = [i for i in self.invoices if i["contract"] == used[0]["id"] and i["charge"] == "overage"][-1]
            inv["status"] = "disputed"
            inv["dispute"] = "customer questions the overage volume"
            inv["natural"] = False
            self.disputed_overage = inv
        if want.get("billed_above"):
            c = next(c for c in U if c["role"] == "on_pace" and len(c["months"]) >= 4)
            m, u = c["months"][1]
            bu = max(1, u // 10)
            inv = self.add_inv(c, deal_of[c["deal"]], mk.add_months(m, 1) + dt.timedelta(days=2), m,
                               mk.add_months(m, 1) - dt.timedelta(days=1), bu * c["overage"], "overage", units=bu,
                               rate=money(c["overage"]), method="bank transfer")
            self.usage_plan[(c["id"], month_of(m))] = ("Billed above usage", 0, bu * c["overage"])
            self.billed_above = (c, m)
        # every usage month: contract_id, month, metric, quantity
        for c in U:
            self.usage[c["id"]] = c["months"]

    def bill_units(self, c):
        """(month, billable units) per usage month: within the commitment for the term, then overage."""
        out, consumed = [], 0
        for m, u in c["months"]:
            if c["kind"] == "payg":
                out.append((m, u))
                continue
            value, left = u * c["rate"], c["commitment"] - consumed
            if left >= value:
                bu = 0
            elif left <= 0:
                bu = u
            else:
                assert (value - left) % c["rate"] == 0
                bu = (value - left) // c["rate"]
            consumed += value
            out.append((m, bu))
        return out

    def burn_of(self, c):
        mk = self.mk
        cto = mk.D(2026, 10, 31)
        consumed = sum(u * c["rate"] for m, u in c["months"])
        elapsed = (cto - c["start"]).days + 1
        total = (c["end"] - c["start"]).days + 1
        ratio = Fraction(consumed, c["commitment"]) / Fraction(elapsed, total)
        last3 = sum(u * c["rate"] for m, u in c["months"] if m >= mk.D(2026, 8, 1))
        daily = Fraction(last3, 92)
        edge = abs(ratio - Fraction(12, 10)) < Fraction(3, 100) or abs(ratio - Fraction(8, 10)) < Fraction(3, 100)
        runout = None
        if consumed >= c["commitment"]:
            flag = "Commitment used up"
            edge = edge or consumed < c["commitment"] * Fraction(102, 100)
        else:
            edge = edge or consumed > c["commitment"] * Fraction(98, 100)
            days_left = Fraction(c["commitment"] - consumed) / daily
            runout = cto + dt.timedelta(days=float(days_left))
            early_days = (c["end"] - runout).days
            edge = edge or abs(early_days - 30) <= 5
            if ratio >= Fraction(12, 10) or early_days > 30:
                flag = "Early renewal"
            elif ratio <= Fraction(8, 10):
                flag = "Slow burn"
            else:
                flag = "On pace"
        r2 = float(ratio)
        tie = abs(r2 * 100 - int(r2 * 100) - 0.5) < 1e-4
        return {"flag": flag, "consumed": consumed, "ratio": round(r2, 2), "ratio_tie": tie, "edge": edge,
                "runout": runout}

    # ---------------------------------------------------------------- self-serve card accounts
    def selfserve(self):
        p, mk, rng = self.p, self.mk, self.rng
        self.ss_accounts, self.double, self.double_decoy, self.failed = [], None, None, []
        if not p.get("selfserve"):
            return
        names = sorted({a["name"] for a in self.w["accounts"]} - self.used_accounts)
        picks = rng.sample(names, p["selfserve"])
        price = 20 if self.slug == "quillmesh" else 8
        for i, name in enumerate(picks):
            first = rng.randint(1, 6)
            last = 11 if i < p["failed"] + 4 else rng.randint(first + 2, 11)
            amt = price * rng.randint(3, 15) * 100
            for mo in range(first, last + 1):
                d = mk.D(2026, mo, 1)
                if i < p["failed"] and mo == 11:
                    d = mk.D(2026, 11, 1 + 9 * (i % 2))
                inv = self.add_inv(None, None, d, first_of(d), mk.add_months(first_of(d), 1) - dt.timedelta(days=1),
                                   amt, "subscription", terms=0, method="card", owner="")
                inv["account"] = name
                if i < p["failed"] and mo == 11:
                    inv["status"] = "failed"
                    inv["natural"] = False
                    self.failed.append(inv)
            self.ss_accounts.append(name)
        if p.get("double"):
            subs = [c for c in self.contracts if c["kind"] in ("sub",) and mk.D(2026, 3, 1) <= c["start"] <= mk.D(2026, 8, 31)
                    and any(i["contract"] == c["id"] for i in self.invoices)]
            if self.slug == "quillmesh":
                payg_deals = {c["deal"] for c in self.contracts if c["kind"] == "payg"}
                subs = [c for c in subs if c["deal"] in payg_deals]
            c = subs[0]
            amt = price * 8 * 100
            for mo in range(1, c["start"].month + 3):
                d = mk.D(2026, mo, 1)
                inv = self.add_inv(None, None, d, d, mk.add_months(d, 1) - dt.timedelta(days=1), amt, "subscription",
                                   terms=0, method="card", owner="")
                inv["account"] = c["account"]
            self.double = c
            cand = [x for x in self.contracts if x["kind"] == "sub" and x["start"] >= mk.D(2026, 5, 1)
                    and x["account"] != c["account"] and x["start"] <= self.AS
                    and any(i["contract"] == x["id"] for i in self.invoices)
                    and sum(y["account"] == x["account"] for y in self.contracts if y["kind"] == "sub") == 1]
            x = cand[0]
            for mo in range(1, x["start"].month - 1):
                d = mk.D(2026, mo, 1)
                inv = self.add_inv(None, None, d, d, mk.add_months(d, 1) - dt.timedelta(days=1), amt, "subscription",
                                   terms=0, method="card", owner="")
                inv["account"] = x["account"]
            self.double_decoy = x

    # ---------------------------------------------------------------- schedule plants
    def schedule_plants(self):
        p, mk = self.p, self.mk
        self.dropped = self.duplicate = None
        kind = p.get("underbilled")
        if kind:
            if kind == "year2":
                c = next(c for c in self.contracts if c["kind"] == "sub" and c["term"] >= 24 and
                         mk.D(2025, 12, 1) <= mk.add_months(c["start"], 12) <= mk.D(2026, 10, 31))
                ps = mk.add_months(c["start"], 12)
            else:
                f = {"quarterly": 3, "monthly": 1}[kind]
                cs = [c for c in self.contracts if c["kind"] in ("sub", "usage") and c["freq"] == f
                      and c.get("role") in (None, "on_pace") and c is not getattr(self, "double", None)
                      and len([x for x in self.periods(c) if x <= self.AS - dt.timedelta(days=20)]) >= 3
                      and c is not self.double_decoy and not self._has_plant_usage(c)]
                c = cs[0]
                ps = [x for x in self.periods(c) if x <= self.AS - dt.timedelta(days=20)][-2]
            inv = next(i for i in self.invoices if i["contract"] == c["id"] and i["ps"] == ps
                       and i["charge"] in ("subscription", "commitment"))
            self.invoices.remove(inv)
            self.dropped = (c, ps)
        kind = p.get("overbilled")
        if kind:
            if kind == "annual":
                cs = sorted([c for c in self.contracts if c["kind"] == "sub" and c["freq"] == 12 and c["terms"] == 30
                             and self.periods(c) and self.periods(c)[-1] >= mk.D(2026, 3, 1)],
                            key=lambda c: (-self.periods(c)[-1].toordinal(), c["id"]))
            else:
                cs = [c for c in self.contracts if c["kind"] == "sub" and c["freq"] == 1 and c["method"] == "card"
                      and c is not self.double and c is not self.double_decoy and c is not (self.dropped or [None])[0]
                      and len(self.periods(c)) >= 3]
            c = cs[0]
            src = [i for i in self.invoices if i["contract"] == c["id"] and i["charge"] == "subscription"]
            src = src[-1] if kind == "annual" else src[-2]
            dup = dict(src, pays=[], date=max(src["date"] + dt.timedelta(days=5), mk.D(2026, 11, 2)) if kind == "annual"
                       else src["date"] + dt.timedelta(days=1))
            dup["due"] = dup["date"] + dt.timedelta(days=c["terms"])
            if kind == "annual":
                dup["natural"] = False          # sent twice; the customer pays one, the copy stays open
            self.invoices.append(dup)
            self.duplicate = (c, src, dup)

    def _has_plant_usage(self, c):
        return any(k[0] == c["id"] and v[0] != "Billed" for k, v in getattr(self, "usage_plan", {}).items())

    # ---------------------------------------------------------------- late first invoices
    def late_first(self):
        mk = self.mk
        self.late = []
        busy = {x["deal"] for x in (self.double, self.double_decoy) if x}
        busy |= {self.dropped[0]["deal"]} if self.dropped else set()
        busy |= {self.duplicate[0]["deal"]} if self.duplicate else set()
        for L in self.p.get("late_first", []):
            if L == "services40":
                cand = [d for d in self.deals if d.get("services_only") and d["start"] <= self.AS - dt.timedelta(days=60)
                        and d["id"] not in busy]
                L = 40
            else:
                cand = [d for d in self.deals if d["contracts"] and d["start"] <= self.AS - dt.timedelta(days=60)
                        and d["id"] not in busy and d is not self.not_set_up and d is not self.starts_later
                        and all(c["freq"] in (3, 12) and c.get("role") in (None, "on_pace") for c in d["contracts"])
                        and not any(c["id"] in busy or self._has_plant_usage(c) for c in d["contracts"])]
            d = cand[len(self.late) * 3 % len(cand)]
            busy.add(d["id"])
            ids = {c["id"] for c in d["contracts"]}
            mine = [i for i in self.invoices if i["deal"] == d["id"] and i["date"] == d["start"]
                    and (i["contract"] in ids or not i["contract"])]
            assert mine
            for i in mine:
                i["date"] = d["start"] + dt.timedelta(days=L)
                i["due"] = i["date"] + dt.timedelta(days=(i["due"] - d["start"]).days)
            self.late.append((d, L))

    # ---------------------------------------------------------------- AR plants
    def ar_plants(self):
        mk, rng = self.mk, self.rng
        self.ar = []
        hosts = [c for c in self.contracts if c["kind"] == "sub" and c["start"] <= mk.D(2026, 3, 1)
                 and c is not self.double and c is not self.double_decoy]
        if len(hosts) < 3:
            hosts += [c for c in self.contracts if c["kind"] == "usage" and c["start"] <= mk.D(2026, 3, 1)]
        if self.p.get("long_terms") and self.p["long_terms"][0] == 1:
            lt = hosts[0]
            lt["terms"] = self.p["long_terms"][1]
            for i in self.invoices:
                if i["contract"] == lt["id"]:
                    i["due"] = i["date"] + dt.timedelta(days=lt["terms"])
            self.long_host = lt
        deal_of = {d["id"]: d for d in self.deals}
        k = 0
        for tag in self.p["ar"]:
            for label, dpd, owned, chase, chase_owned, extra in AR[tag]:
                c = hosts[(3 + 2 * k) % len(hosts)]
                k += 1
                due = self.AS - dt.timedelta(days=dpd)
                date = due - dt.timedelta(days=c["terms"])
                first = min(i["date"] for i in self.invoices if i["contract"] == c["id"])
                assert first < date, (c["id"], first, date)
                amt = rng.choice(self.p["fee"]) * 100
                inv = self.add_inv(c, deal_of[c["deal"]], date, date, date, amt, "services",
                                   owner=deal_of[c["deal"]]["owner"] if owned else "", method="bank transfer")
                inv["notes"] = rng.choice(["additional training days", "change request", "extra integration work"])
                inv["natural"] = False
                if extra == "disputed":
                    inv["status"] = "disputed"
                    inv["dispute"] = "work not accepted yet"
                if chase is not None:
                    self.chases.append({"inv": inv, "date": self.AS - dt.timedelta(days=chase),
                                        "action": "dispute logged" if extra == "disputed" else
                                        ("call" if chase_owned else "reminder email (automated)"),
                                        "owner": inv["owner"] if chase_owned else ""})
                self.ar.append((tag, label, inv, extra))

    def routine_chases(self):
        """Routine reminders on a few invoices that are open and a little late, three days ago, so every company has a
        collections log (without one, Not chased is not assessed)."""
        late = [i for i in self.invoices if i["natural"] and i["status"] in ("open", "failed")
                and 3 <= (self.AS - i["due"]).days <= 30]
        late += [i for i in self.failed if i not in late]
        for i in late[:4]:
            self.chases.append({"inv": i, "date": self.AS - dt.timedelta(days=3),
                                "action": "card retry" if i["status"] == "failed" else "reminder email (automated)",
                                "owner": i["owner"]})
        assert self.chases, "no collections log"

    def ar_plant_payments(self):
        for tag, label, inv, extra in self.ar:
            if extra == "partial":
                inv["pays"] = [(self.AS - dt.timedelta(days=4), inv["amount"] * 40 // 100)]
                inv["status"] = "open"

    # ---------------------------------------------------------------- ids and payments
    def assign_ids(self):
        self.invoices.sort(key=lambda i: (i["date"], i["account"], i["contract"], i["charge"], i["amount"]))
        for n, i in enumerate(self.invoices, 1):
            i["id"] = f"INV-{n + 40000:05d}"

    def pay(self):
        lo, hi = self.p["delay"]
        r = random.Random(f"{self.slug}:billing-collections:pay:{self.w['seed']}")
        for i in self.invoices:
            delay = r.randint(lo, hi)
            if not i["natural"]:
                continue
            if i["method"] == "card":
                i["pays"] = [(i["date"], i["amount"])]
            else:
                d = max(i["date"], i["due"] + dt.timedelta(days=delay))
                if d <= self.AS:
                    i["pays"] = [(d, i["amount"])]
        for i in self.invoices:
            if not i["status"]:
                i["status"] = "paid" if sum(a for _, a in i["pays"]) >= i["amount"] else "open"

    # ---------------------------------------------------------------- files
    def write_files(self, d):
        mk, cur = self.mk, self.cur
        W = mk.write_csv
        iso = mk.iso
        W(os.path.join(d, "contracts.csv"),
          ["contract_id", "account", "deal_id", "start_date", "end_date", "term_months", "annual_value", "commitment",
           "commitment_period", "unit_rate", "overage_rate", "billing_frequency", "payment_terms", "currency",
           "cancellable", "rollover", "pricing_model"],
          [{"contract_id": c["id"], "account": c["account"], "deal_id": c["deal"], "start_date": iso(c["start"]),
            "end_date": iso(c["end"]), "term_months": c["term"],
            "annual_value": c.get("annual_value", "") if c["kind"] == "sub" else "",
            "commitment": money(c["commitment"]) if c["kind"] == "usage" else "",
            "commitment_period": "term" if c["kind"] == "usage" else "",
            "unit_rate": money(c["rate"]) if c["kind"] in ("usage", "payg") else "",
            "overage_rate": money(c["overage"]) if c["kind"] == "usage" and not c.get("terms_missing") else "",
            "billing_frequency": {1: "monthly", 3: "quarterly", 12: "annual"}[c["freq"]] if c["freq"] else "",
            "payment_terms": f"Net {c['terms']}", "currency": cur, "cancellable": "no",
            "rollover": "none" if c["kind"] == "usage" and not c.get("terms_missing") else "",
            "pricing_model": {"sub": "subscription", "usage": "usage commitment", "payg": "pay as you go"}[c["kind"]]}
           for c in self.contracts])
        W(os.path.join(d, "deals.csv"),
          ["deal_id", "account", "contract_id", "close_date", "start_date", "amount", "currency", "status", "type"],
          [{"deal_id": x["id"], "account": x["account"], "contract_id": x["contracts"][0]["id"] if x["contracts"] else "",
            "close_date": iso(x["close"]), "start_date": iso(x["start"]), "amount": x["amount"], "currency": cur,
            "status": "Closed Won", "type": "New business"} for x in self.deals])
        W(os.path.join(d, "invoices.csv"),
          ["invoice_id", "account", "contract_id", "deal_id", "invoice_date", "due_date", "period_start", "period_end",
           "amount", "currency", "type", "charge_type", "status", "payment_method", "credits_invoice_id", "units",
           "unit_rate", "owner", "dispute", "notes"],
          [{"invoice_id": i["id"], "account": i["account"], "contract_id": i["contract"], "deal_id": i["deal"],
            "invoice_date": iso(i["date"]), "due_date": iso(i["due"]), "period_start": iso(i["ps"]),
            "period_end": iso(i["pe"]), "amount": money(i["amount"]), "currency": cur, "type": "invoice",
            "charge_type": i["charge"], "status": i["status"], "payment_method": i["method"], "credits_invoice_id": "",
            "units": i["units"], "unit_rate": i["rate"], "owner": i["owner"], "dispute": i["dispute"],
            "notes": i["notes"]} for i in self.invoices])
        pays = []
        for i in self.invoices:
            for dte, a in i["pays"]:
                pays.append((dte, i["id"], a, i["method"] or "bank transfer"))
        pays.sort()
        W(os.path.join(d, "payments.csv"), ["payment_id", "invoice_id", "payment_date", "amount", "currency",
                                            "payment_method"],
          [{"payment_id": f"PAY-{n + 70000:05d}", "invoice_id": iid, "payment_date": iso(dte), "amount": money(a),
            "currency": cur, "payment_method": m} for n, (dte, iid, a, m) in enumerate(pays, 1)])
        W(os.path.join(d, "chases.csv"), ["invoice_id", "date", "action", "owner"],
          [{"invoice_id": c["inv"]["id"], "date": iso(c["date"]), "action": c["action"], "owner": c["owner"]}
           for c in sorted(self.chases, key=lambda c: (c["date"], c["inv"]["id"]))])
        if self.usage_co:
            rows = []
            for c in self.contracts:
                for m, u in self.usage.get(c["id"], []):
                    rows.append({"contract_id": c["id"], "month": month_of(m), "metric": c["metric"], "quantity": u})
            rows.sort(key=lambda r: (r["month"], r["contract_id"]))
            W(os.path.join(d, "usage.csv"), ["contract_id", "month", "metric", "quantity"], rows)
        self.finance(d)

    def finance(self, d):
        """Finance's monthly figures, tied to the billings so that billings = revenue + change in deferred, except
        for one planted month where finance reports revenue that does not tie."""
        mk = self.mk
        bill = {}
        for i in self.invoices:
            bill[month_of(i["date"])] = bill.get(month_of(i["date"]), 0) + i["amount"]
        start = min(k for k in bill if k >= "2025-12")
        months, m = [], mk.D(int(start[:4]), int(start[5:]), 1)
        while m <= mk.D(2026, 10, 1):
            months.append(month_of(m))
            m = mk.add_months(m, 1)
        mean = sum(bill.get(x, 0) for x in months) // len(months)
        r = random.Random(f"{self.slug}:billing-collections:finance:{self.w['seed']}")
        deferred = mean * 6
        rows, self.gap = [], None
        gap = self.p.get("gap")
        for k, x in enumerate(months):
            rev = int(mean * r.uniform(0.75, 1.05))
            if k:
                deferred = deferred + bill.get(x, 0) - rev
            assert deferred > 0
            shown = rev
            if gap and x == gap[0]:
                delta = int(bill.get(x, 0) * gap[1])
                shown = rev + delta
                self.gap = (x, -delta, bill.get(x, 0))
            rows.append({"month": x, "currency": self.cur, "revenue": money(shown), "deferred_revenue": money(deferred),
                         "unbilled_receivables": "0.00"})
        self.billings = bill
        self.fin_months = months
        mk.write_csv(os.path.join(d, "finance.csv"), ["month", "currency", "revenue", "deferred_revenue",
                                                      "unbilled_receivables"], rows)

    # ---------------------------------------------------------------- expected answers
    def paid_by(self, i, day):
        return sum(a for dte, a in i["pays"] if dte <= day)

    def ar_expected(self):
        AS = self.AS
        rows = []
        for i in self.invoices:
            open_c = max(0, i["amount"] - self.paid_by(i, AS))
            if open_c <= 0:
                continue
            dpd = (AS - i["due"]).days
            bucket = "Current" if dpd <= 0 else "1-30" if dpd <= 30 else "31-60" if dpd <= 60 else \
                "61-90" if dpd <= 90 else "91+"
            ch = [c for c in self.chases if c["inv"] is i]
            for c in ch:
                assert dpd <= 30 or (c["date"] != i["due"] and not 9 <= (AS - c["date"]).days <= 19)
            flags = []
            if i["status"] == "failed":
                flags.append("Failed payment")
            if i["status"] == "disputed" or i["dispute"]:
                flags.append("Disputed")
            if dpd > 30:
                since_due = any(c["date"] > i["due"] for c in ch)
                recent = any((AS - c["date"]).days <= 8 for c in ch)
                if not (since_due and recent):
                    flags.append("Not chased")
            if dpd > 60 and not (i["owner"] or any(c["owner"] for c in ch)):
                flags.append("No owner")
            assert len(flags) <= 1, (i["id"], flags)
            rows.append({"invoice_id": i["id"], "open_balance": money(open_c), "days_past_due": dpd, "bucket": bucket,
                         "flags": flags[0] if flags else "", "_inv": i})
        return rows

    def schedule_expected(self):
        rows = []
        for c in self.contracts:
            if not c["freq"]:
                continue
            billed = sum(i["amount"] for i in self.invoices if i["contract"] == c["id"]
                         and i["charge"] in ("subscription", "commitment"))
            if c["start"] > self.AS:
                rows.append({"contract_id": c["id"], "flag": "Starts later", "periods_due": "?",
                             "scheduled_to_date": "?", "recurring_billed": "?"})
                continue
            n = len(self.periods(c))
            sched = n * c["fee"]
            tol = max(100, sched // 200)
            flag = "Billing not set up" if billed == 0 else "Schedule underbilled" if billed < sched - tol else \
                "Schedule overbilled" if billed > sched + tol else "Matches"
            rows.append({"contract_id": c["id"], "flag": flag, "periods_due": n, "scheduled_to_date": money(sched),
                         "recurring_billed": money(billed)})
        return rows

    def first_expected(self):
        rows = []
        for d in self.deals:
            ids = {c["id"] for c in d["contracts"]}
            mine = sorted((i["date"], i["id"]) for i in self.invoices if i["deal"] == d["id"] or i["contract"] in ids)
            bs = max(d["close"], d["start"])
            if any(c["kind"] == "payg" for c in d["contracts"]):
                rows.append({"deal_id": d["id"], "flag": "?", "days_to_first_invoice": "?", "first_invoice_id": "?"})
                continue
            if bs > self.AS:
                rows.append({"deal_id": d["id"], "flag": "Starts later", "days_to_first_invoice": "",
                             "first_invoice_id": ""})
                continue
            if not mine:
                assert (self.AS - bs).days > 30
                rows.append({"deal_id": d["id"], "flag": "Won, not invoiced", "days_to_first_invoice": "",
                             "first_invoice_id": ""})
                continue
            first = mine[0][0]
            tie = sum(1 for x in mine if x[0] == first) > 1
            days = (first - bs).days
            assert days >= 0
            rows.append({"deal_id": d["id"], "flag": "Late first invoice" if days > 30 else "On time",
                         "days_to_first_invoice": days, "first_invoice_id": "?" if tie else mine[0][1]})
        return rows

    def dso(self):
        """Countback and simple DSO at 2026-10-31, card invoices paid on their issue day left out."""
        mk = self.mk
        inc = [i for i in self.invoices if not (i["method"] == "card" and i["pays"] and i["pays"][0][0] == i["date"]
                                                and self.paid_by(i, i["date"]) >= i["amount"])]
        D = mk.D(2026, 10, 31)
        ar = sum(max(0, i["amount"] - self.paid_by(i, D)) for i in inc if i["date"] <= D)
        billed = {}
        for i in inc:
            billed[month_of(i["date"])] = billed.get(month_of(i["date"]), 0) + i["amount"]
        left, cb, m = Fraction(ar), Fraction(0), mk.D(2026, 10, 1)
        for _ in range(24):
            b = billed.get(month_of(m), 0)
            ndays = (mk.add_months(m, 1) - m).days
            if b == 0:
                return None
            if left >= b:
                cb += ndays
                left -= b
            else:
                cb += left / b * ndays
                break
            m = mk.add_months(m, -1)
        simple = Fraction(ar, billed["2026-10"]) * 31
        trailing = sum(1 for i in inc if mk.D(2026, 8, 1) <= i["date"] <= D)
        return {"ar": ar, "countback": float(cb), "simple": float(simple), "trailing": trailing}

    # ---------------------------------------------------------------- the key
    def plant(self, out, key):
        mk, slug, f, S = self.mk, self.slug, DIR + "/", SKILL
        counts = dict.fromkeys(KINDS, 0)
        pid = lambda s: f"{slug}-{CODE}-{s}"

        def table(name, file, on, columns, rows):
            path = f"expected_billing_collections_{name}.csv"
            mk.write_csv(os.path.join(out, path), [on] + columns, [{k: r[k] for k in [on] + columns} for r in rows])
            return {"type": "csv_table", "file": f + file, "expected": path, "key": on, "columns": columns}

        # AR ageing
        ar = self.ar_expected()
        for r in ar:
            if r["flags"]:
                counts[r["flags"]] += 1
        plants = [(t, lab, inv) for t, lab, inv, _ in self.ar]
        key.plant(pid("ageing"), S, "every open invoice in its ageing bucket, with its collection flag",
                  f"{len(ar)} invoices are open on 2026-11-30. Planted: " + "; ".join(f"{inv['id']} {lab}"
                                                                                  for _, lab, inv in plants)
                  + (f"; {len(self.failed)} failed card payments" if self.failed else "")
                  + (f"; overage invoice {self.disputed_overage['id']} disputed" if self.p.get("disputed_overage") else "")
                  + ". Every other open invoice is under 31 days past due and carries no flag.",
                  [table("ar_ageing", "ar_ageing.csv", "invoice_id", ["open_balance", "days_past_due", "bucket",
                                                                       "flags"], ar)],
                  [inv["id"] for _, _, inv in plants] + [i["id"] for i in self.failed])
        edges = [(lab, inv) for t, lab, inv in plants if "edge" in lab]
        if edges:
            want = {r["invoice_id"]: r for r in ar}
            key.plant(pid("ageing-edges"), S, "invoices set on a day boundary of the ageing rules",
                      "Over 30 days past due before Not chased, over 60 before No owner, 91 days for the 91+ bucket: "
                      + "; ".join(f"{inv['id']} {lab}" for lab, inv in edges) + ".",
                      [{"type": "csv_rows", "file": f + "ar_ageing.csv", "key": "invoice_id", "ids": [inv["id"]],
                        "where": {"bucket": want[inv["id"]]["bucket"], "flags": want[inv["id"]]["flags"]}}
                       for _, inv in edges], [inv["id"] for _, inv in edges])

        # schedule
        sched = self.schedule_expected()
        for r in sched:
            if r["flag"] in counts:
                counts[r["flag"]] += 1
        bits = []
        if self.dropped:
            bits.append(f"{self.dropped[0]['id']} has no invoice for the period starting {mk.iso(self.dropped[1])}")
        if self.duplicate:
            bits.append(f"{self.duplicate[0]['id']} was invoiced twice for one period ({self.duplicate[1]['id']} and "
                        f"{self.duplicate[2]['id']})")
        if self.not_set_up:
            bits.append(f"{self.not_set_up['contracts'][0]['id']} (deal {self.not_set_up['id']}, started "
                        f"{mk.iso(self.not_set_up['start'])}) has never been invoiced")
        if self.starts_later:
            bits.append(f"{self.starts_later['contracts'][0]['id']} starts 2027-01-01")
        key.plant(pid("schedule"), S, "recurring invoices against each contract's schedule",
                  f"{len(sched)} contracts with a schedule (pay-as-you-go has none). "
                  + ("; ".join(bits) + ". " if bits else "")
                  + "Every other contract is billed in full, in advance; one-time fees and usage invoices are not "
                  "counted.", [table("contract_billing", "contract_billing.csv", "contract_id",
                                     ["flag", "periods_due", "scheduled_to_date", "recurring_billed"], sched)],
                  [x for x in ([self.dropped[0]["id"]] if self.dropped else [])
                   + ([self.duplicate[0]["id"]] if self.duplicate else [])
                   + ([self.not_set_up["contracts"][0]["id"]] if self.not_set_up else [])
                   + ([self.starts_later["contracts"][0]["id"]] if self.starts_later else [])])

        # first invoice
        fi = self.first_expected()
        for r in fi:
            if r["flag"] in counts:
                counts[r["flag"]] += 1
        bits = [f"{d['id']} first invoiced {L} days after billing could start" + (" (edge: not over 30)" if L == 30
                                                                                  else "")
                for d, L in self.late]
        if self.not_set_up:
            bits.append(f"{self.not_set_up['id']} never invoiced")
        if self.starts_later:
            bits.append(f"{self.starts_later['id']} starts later")
        key.plant(pid("first-invoice"), S, "closed won to first invoice for every won deal",
                  f"{len(fi)} won deals. " + ("; ".join(bits) + ". " if bits else "")
                  + "The rest are invoiced on the day billing can start.",
                  [table("first_invoice", "first_invoice.csv", "deal_id",
                         ["flag", "days_to_first_invoice", "first_invoice_id"], fi)],
                  [d["id"] for d, _ in self.late] + ([self.not_set_up["id"]] if self.not_set_up else [])
                  + ([self.starts_later["id"]] if self.starts_later else []))

        # usage and burn
        if self.usage_co:
            U = [c for c in self.contracts if c["kind"] in ("usage", "payg")]
            rows = []
            for c in U:
                if c["kind"] == "payg":
                    rows.append({"contract_id": c["id"], "flag": "Pay as you go", "commitment": "?", "consumed": "?",
                                 "burn_ratio": "?", "counted_to": "?"})
                    continue
                b = self.burn[c["id"]]
                counts_key = {"Commitment used up": "Commitment used up", "Early renewal": "Early renewal",
                              "Slow burn": "Slow burn"}.get(b["flag"])
                if counts_key:
                    counts[counts_key] += 1
                rows.append({"contract_id": c["id"], "flag": b["flag"], "commitment": money(c["commitment"]),
                             "consumed": money(b["consumed"]), "burn_ratio": "?" if b["ratio_tie"] else b["ratio"],
                             "counted_to": "2026-10-31"})
            roles = {}
            for c in U:
                roles.setdefault(c["role"], []).append(c["id"])
            key.plant(pid("burn"), S, "commitment burn per usage contract, counted to the last closed month",
                      f"{len(rows)} usage contracts, counted to 2026-10-31 because November is still open. "
                      + "; ".join(f"{k.replace('_', ' ')}: {', '.join(v)}" for k, v in sorted(roles.items())) + ".",
                      [table("commitment_burn", "commitment_burn.csv", "contract_id",
                             ["flag", "commitment", "consumed", "burn_ratio", "counted_to"], rows)],
                      [c["id"] for c in U if c["role"] != "on_pace"])
            checks, recs, bits = [], [], []
            for (cid, m), (flag, bu, inv) in sorted(self.usage_plan.items()):
                checks.append({"type": "csv_rows", "file": f + "usage_billing.csv", "key": "contract_id", "ids": [cid],
                               "where": {"month": m, "flag": flag}})
                if flag in counts:
                    counts[flag] += 1
                if flag != "Billed":
                    recs.append(f"{cid} {m}")
                    bits.append(f"{cid} {m} {flag.lower()}")
            for flag in ("Unbilled usage", "Underbilled usage", "Billed above usage"):
                checks.append({"type": "csv_count", "file": f + "usage_billing.csv", "where": {"flag": flag},
                               "count": counts[flag]})
            key.plant(pid("usage"), S, "usage billed against metered usage at the contract rates",
                      f"Overage is billed monthly in arrears at the overage rate. Planted: {'; '.join(bits)}. Every other "
                      f"month with billable usage ({sum(v[0] == 'Billed' for v in self.usage_plan.values())}) is billed in "
                      "full.", checks, recs)
            if any(c.get("terms_missing") for c in U):
                c = next(c for c in U if c.get("terms_missing"))
                counts["Usage terms missing"] += 1
                key.plant(pid("terms"), S, "a usage contract without its overage rate and rollover rule",
                          f"{c['id']} has a commitment but no overage rate and no rollover rule. It stays inside its "
                          "commitment, so its months are still judged.",
                          [{"type": "json", "file": f + "billing_summary.json", "path": "usage_terms_missing",
                            "op": "contains", "value": c["id"]}], [c["id"]])

        # double billing
        if self.double:
            c, x = self.double, self.double_decoy
            counts["Possible double billing"] += 1
            key.plant(pid("double"), S, "a self-serve plan still charged after the move to a contract",
                      f"{c['account']} kept paying its self-serve card plan for the first months of contract {c['id']} "
                      f"(from {mk.iso(c['start'])}). Decoy: {x['account']} stopped its self-serve plan two months "
                      f"before contract {x['id']} began.",
                      [{"type": "json_list", "file": f + "billing_summary.json", "path": "double_billing",
                        "match": {"account": c["account"]}, "field": "contract_id", "op": "eq", "value": c["id"]}],
                      [c["id"], x["id"]])

        # long payment terms
        long_c = sorted({i["contract"] for i in self.invoices if i["contract"] and (i["due"] - i["date"]).days > 30})
        counts["Long payment terms"] = len(long_c)
        if long_c:
            terms = {c["id"]: c["terms"] for c in self.contracts}
            key.plant(pid("terms-long"), S, "invoices on terms longer than net 30",
                      f"{len(long_c)} contract(s) on net {', net '.join(sorted({str(terms[x]) for x in long_c}))}: "
                      + ", ".join(long_c) + ".",
                      [{"type": "json_list", "file": f + "billing_summary.json", "path": "long_payment_terms",
                        "match": {"contract_id": x}, "field": "terms_days", "op": "eq", "value": terms[x]}
                       for x in long_c], long_c)

        # reconciliation
        if self.gap:
            m, g, b = self.gap
            counts["Reconciliation gap"] = 1
            key.plant(pid("recon"), S, "a month where billings don't tie to finance's revenue and deferred revenue",
                      f"In {m} finance's revenue is off by {abs(g) / 100:,.2f} against billings of {b / 100:,.2f} "
                      f"({abs(g) * 100 / b:.0f}%). Every other month ties exactly (billings = revenue + change in "
                      "deferred revenue).",
                      [{"type": "csv_rows", "file": f + "bookings_billings_revenue.csv", "key": "period", "ids": [m],
                        "where": {"grain": "month", "currency": self.cur, "flag": "Reconciliation gap"}}], [m])

        # DSO
        dso = self.dso()
        dso_checked = dso and dso["trailing"] >= 10
        if dso_checked:
            above = dso["countback"] > 59
            if abs(dso["countback"] - 59) >= 3:
                counts["DSO above median"] = int(above)
            else:
                counts["DSO above median"] = None
            key.plant(pid("dso"), S, "DSO at the last closed month end, countback and simple",
                      f"At 2026-10-31 AR is {dso['ar'] / 100:,.2f}; countback DSO {dso['countback']:.1f} days, simple "
                      f"{dso['simple']:.1f} (card payments taken on the day left out). "
                      + ("Above the vendor median of 59, so DSO above median fires." if above else
                         "Under the vendor median of 59."),
                      [{"type": "csv_values", "file": f + "dso.csv",
                        "where": {"month_end": "2026-10-31", "currency": self.cur},
                        "expect": {"dso_countback": round(dso["countback"], 2), "dso_simple": round(dso["simple"], 2)},
                        "tol": 0.1}])
        else:
            counts["DSO above median"] = None
        if dso and (dso["trailing"] >= 12 or (dso["trailing"] < 10 and not any(i["method"] == "card" for i in self.invoices))):
            word = "ok" if dso["trailing"] >= 10 else "small sample"
            key.plant(pid("dso-sample"), S, "the DSO sample size at the last closed month end",
                      f"{dso['trailing']} invoices issued 2026-08 to 2026-10 count toward DSO, so the 2026-10-31 row reads "
                      f"\"{word}\" (fewer than 10 is a small sample).",
                      [{"type": "csv_rows", "file": f + "dso.csv", "key": "month_end", "ids": ["2026-10-31"],
                        "where": {"currency": self.cur, "sample": word}}])

        # finding counts, every kind (0 included)
        checks = [{"type": "csv_count", "file": f + "findings.csv", "where": {"kind": k}, "count": v}
                  for k, v in counts.items() if v is not None]
        key.plant(pid("findings"), S, "how many findings of each kind fire",
                  ", ".join(f"{k} {v}" for k, v in counts.items() if v) + ". No other kind should fire"
                  + ("" if counts["DSO above median"] is not None else " (DSO above median not checked)") + ".",
                  checks)
