"""Cohort 3, revops-cpq end to end: a company price book with costs and currencies, 8 to 14 quotes the standard export
never makes (ramps, part years, tiers, targets, approvals, invoices...), every script of the skill, and the round trip
quote -> document -> signature -> contract extract -> order row.

Expected amounts come from cpq_oracle.py only. Inputs go to <company>/cpq/x/ (the harness never scans that folder).
One job per quote, named x-<quote>; `STEP` helpers below build the argv. Wiki pages behind the checks are in W.
"""
from __future__ import annotations

import csv
import io
import json
import shutil
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import common
from ext import cpq_oracle as O

W = {"area": "areas/cpq-quoting.md", "desk": "areas/deal-desk.md", "matrix": "templates/discount-approval-matrix.md",
     "order": "failure-modes/quote-order-mismatch.md", "side": "failure-modes/side-terms-outside-deal-desk.md",
     "authority": "failure-modes/unclear-discount-authority.md",
     "custom": "failure-modes/custom-deal-without-feasibility-check.md",
     "launch": "failure-modes/product-launched-before-quoting-ready.md",
     "allot": "cases/public-allot-configurable-quotes.md",
     "twodesk": "cases/operator-deal-desk-and-custom-product-desk.md"}
CPQ, PAPER = "{skills}/revops-cpq/scripts/", "{skills}/revops-contract-extract/scripts/"
X = "{data}/cpq/x/"
PRICED = "quote/priced_quote.json"
PRODUCT_COLS = ["sku", "name", "family", "description", "list_price", "unit", "billing", "active", "currency", "cost"]
RULE_COLS = ["name", "kind", "skus", "families", "priority", "active", "starts_on", "ends_on", "config"]
FX = {"USD": "1", "EUR": "0.9", "GBP": "0.78", "CAD": "1.36", "AUD": "1.5", "CHF": "0.88", "SEK": "10.4", "NOK": "10.7",
      "DKK": "6.8", "JPY": "150", "KRW": "1350", "MXN": "18", "PLN": "3.9", "SGD": "1.34", "BRL": "5.4", "INR": "84",
      "NZD": "1.65", "CZK": "22.5", "ILS": "3.6", "AED": "3.67", "ZAR": "18", "HKD": "7.8"}
# Street and city in the way each country writes them; invented streets, real city names.
PLACES = {"USD": ("US", "410 Juniper Example Ave, Suite 300, Denver, CO 80202", "Inc."),
          "CAD": ("CA", "1200, rue de l'Exemple Ouest, bureau 410, Montréal (Québec) H3B 4W8", "Ltée"),
          "CHF": ("CH", "Beispielstrasse 21, 8001 Zürich", "AG"), "SEK": ("SE", "Exempelgatan 12, 411 24 Göteborg", "AB"),
          "NOK": ("NO", "Eksempelveien 8, 7011 Trondheim", "AS"), "DKK": ("DK", "Prøvegade 14, 2. sal, 8000 Aarhus C", "A/S"),
          "JPY": ("JP", "2-4-1 Example-cho, Minato-ku, Tokyo 105-0001", "K.K."),
          "KRW": ("KR", "87 Example-daero, Gangnam-gu, Seoul 06164", "Co., Ltd."),
          "EUR": ("DE", "Musterweg 5, 80331 München", "GmbH"), "GBP": ("GB", "9 Example Wharf, Leeds LS1 4AP", "Ltd"),
          "AUD": ("AU", "Level 6, 88 Example St, Brisbane QLD 4000", "Pty Ltd"),
          "MXN": ("MX", "Calle Ejemplo 120, Col. Centro, 06000 Ciudad de México", "S.A. de C.V."),
          "BRL": ("BR", "Rua do Exemplo, 455, 3º andar, São Paulo - SP, 01310-000", "Ltda."),
          "INR": ("IN", "4th Floor, 12 Example Road, Bengaluru 560001", "Pvt Ltd"),
          "SGD": ("SG", "71 Example Quay, #08-02, Singapore 018982", "Pte. Ltd."),
          "NZD": ("NZ", "Level 2, 14 Example Quay, Wellington 6011", "Ltd"),
          "PLN": ("PL", "ul. Przykladowa 7, 00-001 Warszawa", "Sp. z o.o.")}
LEGAL = {"ab", "ag", "as", "a/s", "bv", "co", "corp", "gmbh", "group", "inc", "kk", "k.k", "limited", "llc", "ltd", "nv", "oy", "plc",
         "pty", "sa", "sarl", "sas", "se", "spa", "srl", "ltda", "kft"}
EXPANSION = ["CAD", "CHF", "SEK", "JPY", "NOK", "KRW", "DKK", "GBP"]
STARTS = ["2026-12-15", "2027-01-01", "2027-01-31", "2027-02-01", "2027-03-15", "2027-05-01", "2027-06-01", "2027-08-31"]
FREQ_WORDS = {"monthly": "monthly", "quarterly": "quarterly", "semiannual": "every six months", "annual": "annual",
              "upfront": "upfront"}


def dec(x):
    return O.text(x)


def nice(x, currency):
    """A price a price book would hold: three figures, no smaller than the currency's minor unit allows."""
    x = Decimal(str(x))
    if x <= 0:
        raise ValueError("price")
    step = max(Decimal(1).scaleb(x.adjusted() - 2), Decimal(1).scaleb(-O.digits(currency)))
    return (x / step).quantize(Decimal(1)) * step


def rule(name, kind, config, skus=(), families=(), priority=0, active=True, starts_on="", ends_on=""):
    return {"name": name, "kind": kind, "skus": list(skus), "families": list(families), "priority": priority,
            "active": active, "starts_on": starts_on, "ends_on": ends_on, "config": config}


# what a customer reads in "use case": plain purposes, some with counts or words that also occur in clauses
USE_CASES = ("Shared reporting for the operations team", "Shift planning across 14 sites", "Month-end close for the finance team",
             "Demand forecasting for the regional warehouses", "Service desk for internal requests", "Scheduling for 3 clinics",
             "Maintenance records for field crews", "Customer cancellation and churn dashboards", "Onboarding of new branch staff",
             "Round-the-clock pump monitoring", "Quality checks on the packing lines", "Store performance reporting for 250 stores")


class Desk:
    """One company's inputs, jobs and checks."""

    def __init__(self, world, data_dir):
        c = world["company"]
        self.world, self.c, self.slug = world, c, c["slug"]
        self.dir = Path(data_dir) / "cpq" / "x"
        if self.dir.exists():
            shutil.rmtree(self.dir)
        self.dir.mkdir(parents=True)
        self.jobs, self.checks, self.n = [], [], {}
        self.home = c["home_currency"]
        self.as_of = c["as_of"]
        self.pick = self.rng("plan")
        self.currencies = list(dict.fromkeys([self.home] + [x for x in c["currencies"] if x in FX]))
        room = [x for x in EXPANSION if x not in self.currencies]
        self.expansion = room[self.pick.randrange(len(room))]
        self.currencies.append(self.expansion)
        self.catalogue()
        self.rulebooks()
        self.people()

    def rng(self, purpose):
        return common.stream(self.c["seed"], f"{self.slug}/cpq/{purpose}")

    # ---------------------------------------------------------------- inputs

    def write(self, name, text):
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="")

    def write_json(self, name, obj):
        self.write(name, json.dumps(obj, indent=1, ensure_ascii=False) + "\n")

    def write_csv(self, name, cols, rows):
        buf = io.StringIO(newline="")
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([("true" if v else "false") if isinstance(v, bool) else json.dumps(v, sort_keys=True)
                        if isinstance(v, dict) else ";".join(v) if isinstance(v, list) else "" if v is None else v
                        for v in (r.get(k, "") for k in cols)])
        self.write(name, buf.getvalue())

    def catalogue(self):
        """The world's products by role, extended with a cost, an add-on, a metered product and a row per currency."""
        live = [p for p in self.world["products"] if p["active"] and p.get("list_price")]
        rng = self.rng("catalogue")

        def first(test):
            return next((p for p in live if test(p)), None)
        plats = sorted((p for p in live if p["family"] == "platform" and p["billing"] == "recurring"),
                       key=lambda p: p["list_price"])
        base = plats[0] if plats else first(lambda p: p["billing"] == "recurring") or live[0]
        price = Decimal(str(base["list_price"]))
        pro = next((p for p in plats if p["list_price"] > base["list_price"]), None)
        seat = first(lambda p: p["family"] == "seats" and p["billing"] == "recurring")
        sup = first(lambda p: p["family"] == "support")
        ones = [p for p in live if p["billing"] == "one_time"]
        use = first(lambda p: p["billing"] == "usage")
        metered = {"usage": ("METER", "Metered units"), "hardware_service": ("VISIT-HOURS", "Remote diagnostic hours"),
                   "services": ("CALL-OUT", "Call-out hours"), "transactional": ("ORDERS", "Processed orders")}
        meter = metered.get(self.c["model"], ("API-CALLS", "API calls"))
        # role: (product or None, fallback sku, name, family, billing, unit, price, cost share)
        roles = {"plat": (base, "PLAT-CORE", "Core platform", "platform", "recurring", "year", price, 24),
                 "pro": (pro, "PLAT-PLUS", "Plus platform", "platform", "recurring", "year", price * 2, 22),
                 "seat": (seat, "SEAT", "User seat", "seats", "recurring", "user", max(price / 90, Decimal(12)), 20),
                 "sup": (sup, "SUP-PREM", "Premium support", "support", "recurring", "year", price * Decimal("0.35"), 36),
                 "addon": (None, "SSO-AUDIT", "Single sign-on and audit log", "addons", "recurring", "year",
                           price * Decimal("0.12"), 15),
                 "onb": (ones[0] if ones else None, "ONBOARD", "Onboarding", "services", "one_time", "project",
                         price * Decimal("0.25"), 70),
                 "train": (ones[1] if len(ones) > 1 else None, "TRAIN", "Training day", "services", "one_time", "day",
                           price * Decimal("0.1"), 60),
                 "use": (use, meter[0], meter[1], "usage", "usage", "unit", Decimal(str(rng.choice(["0.5", "1.2", "2.4"]))),
                         45)}
        home_fx = Decimal(FX.get(self.home, "1"))
        if self.home in ("JPY", "KRW") and not use:   # a metered unit at 0.5 would round to a list price of 0
            roles["use"] = (*roles["use"][:6], roles["use"][6] * nice(home_fx, self.home), 45)
        self.rows, self.sku, self.price = [], {}, {}
        for role, (p, sku, name, family, billing, unit, amount, share) in roles.items():
            if p:
                sku, name, family, billing, unit = p["sku"], p["name"], p["family"], p["billing"], p["unit"]
                amount = Decimal(str(p["list_price"]))
            self.sku[role] = sku
            for cur in self.currencies:
                got = amount if cur == self.home and p else nice(amount / home_fx * Decimal(FX[cur]), cur)
                self.price[(role, cur)] = got
                self.rows.append({"sku": sku, "name": name, "family": family, "description": f"{name} ({family})",
                                  "list_price": dec(got), "unit": unit, "billing": billing, "active": True,
                                  "currency": cur, "cost": dec(got * share / 100)})
        self.role = {v: k for k, v in self.sku.items()}
        if len(self.role) != len(self.sku):
            raise ValueError(f"{self.slug}: two roles share a SKU")
        self.write_csv("products.csv", PRODUCT_COLS, self.rows)

    def rulebooks(self):
        """One company rule set, with add-on rule files per policy area (the desk turns them on as a file)."""
        r, s = self.rng("rules"), self.sku
        self.uplift = str(r.choice(["3", "4", "5", "7"]))
        self.t1, self.t2 = r.choice([(50, 200), (100, 250), (40, 150)])
        tiers = []
        for cur in self.currencies:
            p = self.price[("seat", cur)]
            tiers.append(rule(f"Volume price {cur}", "volume_tier", {
                "currency": cur, "mode": "volume", "tiers": [
                    {"from": "1", "unit_price": dec(p)},
                    {"from": str(self.t1), "unit_price": dec(O.rnd(p * Decimal("0.92"), O.digits(cur)))},
                    {"from": str(self.t2), "unit_price": dec(O.rnd(p * Decimal("0.74"), O.digits(cur)))}]},
                skus=[s["seat"]], priority=10))
        base = tiers + [
            rule("Two-year term", "term_discount", {"min_months": 24, "discount_percent": "2"}, families=[self.fam("plat")]),
            rule("Three-year term", "term_discount", {"min_months": 36, "discount_percent": "5"}, families=[self.fam("plat")]),
            rule("Yearly uplift", "year_uplift", {"percent": self.uplift}),
            rule("Rep discount limit", "discount_limit", {"max_percent": "20", "approvers": [
                {"up_to": "25", "approver": "Sales manager"}, {"up_to": "40", "approver": "VP Sales"},
                {"up_to": "100", "approver": "CFO"}]}),
            rule("Services discount limit", "discount_limit", {"max_percent": "10", "approvers": [
                {"up_to": "20", "approver": "Sales manager"}, {"up_to": "100", "approver": "CFO"}]},
                families=[self.fam("onb")]),
            rule("Seat minimum", "minimum", {"min_quantity": "5"}, skus=[s["seat"]]),
            rule("Autumn promotion", "term_discount", {"min_months": 12, "discount_percent": "15"},
                 families=[self.fam("plat")], priority=5, starts_on="2025-09-01", ends_on="2025-11-30")]
        meter = []
        for cur in self.currencies:
            p = self.price[("use", cur)]
            if p.scaleb(4) % 1 == 0:
                q = O.rnd(p * Decimal("0.9"), 4), O.rnd(p * Decimal("0.82"), 4)
                meter.append(rule(f"Commitment bands {cur}", "volume_tier", {"currency": cur, "mode": "graduated", "tiers": [
                    {"from": "1", "unit_price": dec(p)}, {"from": "10001", "unit_price": dec(q[0])},
                    {"from": "50001", "unit_price": dec(q[1])}]}, skus=[s["use"]], priority=10))
        spend = [rule(f"Spend ladder {cur}", "spend_discount", {"currency": cur, "tiers": [
            {"from": dec(self.price[("plat", cur)]), "discount_percent": "3"},
            {"from": dec(self.price[("plat", cur)] * 2), "discount_percent": "6"}]}) for cur in self.currencies]
        self.books = {
            "base": base, "usage": base + meter,
            "spend": base + spend + [
                rule("Platform with support", "bundle", {"skus": [s["plat"], s["sup"]], "discount_percent": "9",
                                                         "includes": [{"sku": s["onb"], "quantity": "1"}]}),
                rule("Starter pack", "package", {"items": [{"sku": s["plat"], "quantity": "1"},
                                                           {"sku": s["seat"], "quantity": "10"}], "discount_percent": "4"}),
                rule("Move up", "upgrade", {"from_sku": s["plat"], "to_sku": s["pro"], "credit_percent": "90"})],
            "terms": base + [
                rule("Margin floor", "margin_floor", {"min_percent": "55", "approver": "CFO"},
                     families=sorted({self.fam("plat"), self.fam("sup")})),
                rule("Standard payment terms", "payment_terms", {"max_net_days": 30, "frequencies": ["annual", "quarterly",
                     "semiannual", "upfront"], "timing": ["advance"], "approver": "CFO"}),
                rule("No discount on monthly plans", "discount_limit", {"max_percent": "0",
                     "applies_when": {"billing_frequency": ["monthly"]}}, skus=[s["sup"]]),
                rule("Small business limit", "discount_limit", {"max_percent": "10", "approvers": [
                    {"up_to": "100", "approver": "Sales manager"}],
                    "applies_when": {"customer": {"segment": ["smb"]}}}, skus=[s["plat"]]),
                rule("Enterprise prepay", "term_discount", {"min_months": 12, "discount_percent": "4", "applies_when": {
                    "customer": {"segment": ["enterprise"]}, "billing_frequency": ["upfront", "annual"]}},
                    skus=[s["addon"]])],
            "config": base + [
                rule("Add-ons need a platform", "requires", {"any_of": [s["plat"], s["pro"]],
                     "reason": "add-ons run inside a platform"}, skus=[s["addon"]]),
                rule("One platform only", "excludes", {"skus": [s["pro"]],
                     "reason": "the two platforms cannot run in one workspace"}, skus=[s["plat"]]),
                rule("Seats in tens", "quantity_rule", {"min": "10", "max": "5000", "multiple_of": "10"}, skus=[s["seat"]])]}
        for name, rules in self.books.items():
            self.write_csv(f"rules_{name}.csv", RULE_COLS, rules)
        tool = Path(__file__).with_name("cpq_tool.py")
        self.write("desk_tool.py", tool.read_text(encoding="utf-8"))

    def fam(self, role):
        return next(r["family"] for r in self.rows if r["sku"] == self.sku[role])

    def people(self):
        staff = [e for e in self.world["employees"] if not e.get("departure_date")]
        seller = next((e for e in staff if e.get("role") == "ae"), None) or staff[0]
        self.seller = {"role": "provider", "name": seller["name"], "email": seller["email"], "title": seller["title"]}
        by_account = {}
        for p in self.world["contacts"]:
            if p.get("email") and not p.get("left_date"):
                by_account.setdefault(p["account_id"], p)
        pool = [(a, by_account[a["id"]]) for a in self.world["accounts"] if a["id"] in by_account]
        self.rng("customers").shuffle(pool)
        self.pool = pool
        self.manager = next((e["name"] for e in staff if e.get("role") == "sales_manager"), "Iben Sorrel")
        self.vp = next((e["name"] for e in staff if e.get("role") in ("cro", "vp_sales")), "Marek Tolland")

    # ---------------------------------------------------------------- quotes

    def quote(self, qid, story, currency=None, template="order_form", **over):
        """A quote file body. Lines use roles ('plat'); they become SKUs here. `story` is the desk's own note on the deal:
        it stays here, as the use case prints on the customer's order form."""
        cur = currency or self.home
        i = len(self.n)
        self.n[qid] = i
        account, contact = self.pool[i % len(self.pool)]
        country, street, suffix = PLACES.get(cur, PLACES["EUR"])
        legal = account["name"].split()[-1].strip(".").lower() in LEGAL
        name = account["name"] if legal else f"{account['name']} {suffix}"
        person = f"{contact['first_name']} {contact['last_name']}"
        q = {"name": f"Order form: {name}", "template": template, "currency": cur, "term_months": 12,
             "start_on": STARTS[(i + self.pick_start) % len(STARTS)],
             "customer": {"name": name, "billing_address": street, "company_number": f"REG-{40210 + 37 * i}",
                          "registered_address": street, "tax_id": f"EX-TAX-{88120 + 91 * i}", "phone": f"555-01{10 + i:02d}",
                          "billing_contact": person, "billing_email": f"ap@{account['domain']}" if account.get("domain")
                          else f"ap{i}@customer.example", "po_number": f"PO-{7300 + i}"},
             "values": {"seller_name": self.c["name"], "seller_address": PLACES.get(self.home, PLACES["USD"])[1],
                        "order_number": f"X-{self.slug[:4].upper()}-{i + 1:03d}", "offer_expires": "2027-11-30",
                        "agreement_date": "2026-11-16", "use_case": USE_CASES[(i + self.pick_start) % len(USE_CASES)], "permitted_users": "Named users on this order",
                        "entities_covered": f"{name} only", "data_region": country, "payment_method": "Bank transfer",
                        "seller_legal_name": self.c["name"], "remittance_details": "Bank details are printed on each invoice",
                        "payment_terms": "Net 30", "billing_frequency": "Annually in advance"},
             "signatories": [{"role": "client", "name": person, "email": contact["email"],
                              "title": contact.get("title") or "Director"}, dict(self.seller)]}
        q.update(over)
        if q.get("billing"):
            q["values"].pop("payment_terms")
            q["values"].pop("billing_frequency")
        for block in ([q] if "lines" in q else q["years"]):
            block["lines"] = [self.line(ln) for ln in block["lines"]]
        return q

    def line(self, ln):
        ln = dict(ln)
        role = ln.pop("role", None)
        if role:
            ln["sku"] = self.sku[role]
        if ln.get("upgrade_from", {}).get("sku") in self.sku:
            ln["upgrade_from"] = {**ln["upgrade_from"], "sku": self.sku[ln["upgrade_from"]["sku"]]}
        return {k: dec(v) if isinstance(v, Decimal) else v for k, v in ln.items()}

    def years(self, *lines):
        return [{"key": f"year_{i + 1}", "label": f"Year {i + 1}", "lines": ls} for i, ls in enumerate(lines)]

    def price_step(self, book, quote_path, out="quote", extra=(), name="price", stdout="price.json", ok=(0,), cat="products.csv"):
        rules = book if "/" in book else f"{X}rules_{book}.csv"
        return {"name": name, "argv": ["node", CPQ + "price.ts", "--catalogue", cat if "/" in cat else X + cat, "--rules",
                                       rules, "--quote", quote_path, *extra, "--out", "{run}/" + out],
                "stdout": stdout, "ok": list(ok)}

    def tool(self, name, *args, ok=(0,), stdout=None):
        s = {"name": name, "argv": ["python3", X + "desk_tool.py", *args], "ok": list(ok)}
        return {**s, "stdout": stdout} if stdout else s

    def node(self, name, script, *args, ok=(0,), stdout=None):
        s = {"name": name, "argv": ["node", (script if script.startswith("{") else CPQ + script), *args], "ok": list(ok)}
        return {**s, "stdout": stdout} if stdout else s

    def job(self, run, steps, skill="cpq", phase=4):
        self.jobs.append({"skill": skill, "run": run, "phase": phase, "steps": steps})

    def priced(self, qid, q, book):
        return O.price_quote(self.rows, self.books[book], q)

    # ---------------------------------------------------------------- checks

    def check(self, run, tag, cls, finding, file, loc, expect=True, wiki="area", note="", requires=None, skill="cpq",
              hard=False):
        c = {"id": f"{run[2:]}-{tag}", "skill": skill, "run": run, "class": cls, "finding_type": finding,
             "output_file": file, "locate": loc, "expect": {"hit": expect} if isinstance(expect, bool) else expect,
             "note": (note + " " if note else "") + f"[wiki {W[wiki]}]"}
        if requires:
            c["requires"] = requires
        if hard:
            c["hard"] = True
        self.checks.append(c)

    def value(self, run, tag, finding, file, pointer, value, exact=True, cls="numeric", **kw):
        """An exact amount (a *_minor string or a percentage) that is also read as a number."""
        loc = {"kind": "json_value", "pointer": pointer}
        if exact:
            loc["equals"] = value
        self.check(run, tag, cls, finding, file, loc, {"value": float(value), "rel_tol": 0.005}, **kw)

    def status(self, run, want, finding, cls, note="", wiki="area", **kw):
        self.check(run, "status", cls, finding, PRICED, {"kind": "json_value", "pointer": "/status", "equals": want},
                   note=note, wiki=wiki, **kw)

    def money(self, run, q, p, finding, extra_lines=()):
        cur = p["currency"]
        ex = p["exact"]
        self.value(run, "tcv", f"{finding}_tcv", PRICED, "/priced/totals/tcv_minor", O.minor(p["tcv"], cur), ex)
        self.value(run, "acv", f"{finding}_acv", PRICED, "/priced/totals/acv_minor", O.minor(p["acv"], cur), ex)
        if p["one_time"]:
            self.value(run, "onetime", "one_time_total", PRICED, "/priced/totals/one_time_minor", O.minor(p["one_time"], cur), ex)
        if p["effective"] is not None and q["template"] != "amendment":
            self.value(run, "eff", "effective_discount", PRICED, "/priced/totals/effective_discount_percent",
                       p["effective"], ex, wiki="matrix")
        if p["margin"]["percent"] is not None:
            self.value(run, "margin", "margin_percent", PRICED, "/priced/margin/margin_percent", p["margin"]["percent"], ex,
                       wiki="allot")
        if len(p["years"]) > 1:
            for i, y in enumerate(p["years"]):
                self.value(run, f"net-y{i + 1}", "year_net", PRICED, f"/priced/years/{i}/net_minor", O.minor(y["net"], cur), ex)
        if p["schedule"]:
            self.schedule(run, q, p)

    def schedule(self, run, q, p):
        inv, ex = p["schedule"], p["exact"]
        arrears = q["billing"].get("timing") == "arrears"
        inside = any(x["inside"] for x in inv)  # R7: the count is not promised, so rows are found by date, not position
        if not inside:
            self.value(run, "invoices", "invoice_count", "price.json", "/invoices", str(len(inv)), wiki="order")
        self.value(run, "inv-sum", "invoice_sum_is_tcv", "schedule_sum.json", "/sum_minor", O.minor(p["tcv"], p["currency"]),
                   ex, wiki="order", note="the invoices add up to the TCV exactly")
        for tag, i in (("first", 0), ("last", len(inv) - 1)):
            row = inv[i]
            on = sorted({row["on"].isoformat(), row["on_alt"].isoformat()})
            find = {"kind": "json_find", "pointer": "/invoice_schedule", "match": {}, "regex": {"invoice_on": f"^({'|'.join(on)})$"}}
            self.check(run, f"inv-{tag}-on", "recall", "invoice_date", PRICED, find, wiki="order",
                       note="arrears: the last day of the period or the day after both accepted" if arrears else "")
            amount = {**find, "field": "/amount_minor"}
            if ex and row["exact"]:
                amount["match"] = {"amount_minor": row["minor"]}
            self.check(run, f"inv-{tag}", "numeric", f"invoice_{tag}_amount", PRICED, amount,
                       {"value": float(row["minor"]), "rel_tol": 0.005}, wiki="order")
            if ex and not row["exact"]:
                self.check(run, f"inv-{tag}-cut", "recall", "invoice_cut_from_year_total", PRICED,
                           {**find, "match": {"amount_minor": row["minor"]}}, wiki="order",
                           note="method.md: 'each contract year's recurring total is spread', then each amount is cut")
            if not arrears:
                self.check(run, f"inv-{tag}-due", "recall", "invoice_due_date", PRICED,
                           {**find, "match": {"due_on": row["due"].isoformat()}}, wiki="order")

    def pending(self, run, p, left=None, wiki="matrix"):
        """Every entry that must wait (with its approver), and no entry beyond them."""
        left = p["approvals"] if left is None else left
        ftype = {"discount": "discount_approval", "net_vs_list": "discount_approval_from_price", "margin": "margin_approval",
                 "payment_terms": "payment_terms_approval", "special_term": "special_term_approval",
                 "custom_line": "custom_line_approval", "legal_wording": "legal_wording_approval"}
        for i, a in enumerate(left):
            loc = {"kind": "json_find", "pointer": "/approvals_pending", "match": {"year": a["year"], "basis": a["basis"]},
                   "field": "/shown_percent"}
            if a["basis"] == "special_term":
                loc["regex"] = {"sku": "^special_term:[0-9a-f]{12}$"}
            elif a["basis"] == "legal_wording":
                loc = {"kind": "json_find", "pointer": "/approvals_pending", "match": {"year": "all", "sku": "legal_wording"}}
            else:
                loc["match"]["sku"] = a["sku"]
            if a["approver"]:
                loc["match_ci"] = {"approver": a["approver"]}
            if p["exact"] and a["basis"] != "legal_wording":
                loc["match"]["shown_percent"] = a["shown"]
            w = {"special_term": "side", "legal_wording": "side", "custom_line": "custom", "margin": "allot"}.get(a["basis"], wiki)
            self.check(run, f"pend{i + 1}", "recall", ftype[a["basis"]], PRICED, loc, wiki=w,
                       note=f"{a['sku']} {a['year']} waits for {a['approver']}")
        self.check(run, "pend-none", "decoy", "approval_not_needed", PRICED,
                   {"kind": "json_value", "pointer": f"/approvals_pending/{len(left)}"}, False, wiki=wiki,
                   requires={"kind": "json_value", "pointer": "/status"}, note=f"only {len(left)} may wait")

    def add(self, qid, q, book, finding, cls="recall", steps=(), note="", wiki="area", extra=(), money=True, policy=None):
        """The usual job: price, add the schedule up, then `steps`."""
        run = "x-" + qid
        self.write_json(f"quotes/{qid}.json", q)
        p = self.priced(qid, q, book)
        path = f"{X}quotes/{qid}.json"
        all_steps = [self.price_step(book, path, extra=extra)]
        if p["schedule"] and not p["problems"]:
            all_steps.append(self.tool("add-up", "add-up", "--schedule", "{run}/quote/invoice_schedule.csv", "--out",
                                       "{run}/schedule_sum.json"))
        self.job(run, all_steps + list(steps))
        self.status(run, p["status"], finding, cls, note, wiki)
        if money and not p["problems"]:
            self.money(run, q, p, finding)
        if not p["problems"]:
            self.pending(run, p)
        return run, p

    def paper(self, q, folder="document"):
        """Steps: the document, then both signatures in step order."""
        day = date.fromisoformat(self.as_of) + timedelta(days=2)
        client, provider = q["signatories"][0], q["signatories"][1]
        return [self.node("document", "document.ts", "--quote", "{run}/quote/priced_quote.json", "--out", "{run}/" + folder,
                          stdout="document_out.json"),
                self.sign("sign-client", client, f"{day}T09:20:00Z", "sign1.json", folder=folder),
                self.sign("sign-provider", provider, f"{day + timedelta(days=1)}T14:05:00Z", "sign2.json", folder=folder)]

    def sign(self, name, who, now, stdout, ok=(0,), folder="document", out="signed", extra=(), **over):
        who = {**who, **over}
        return self.node(name, "sign.ts", "--document", "{run}/" + folder, "--role", who["role"], "--name", who["name"],
                         "--email", who["email"], "--now", now, *extra, "--out", "{run}/" + out, ok=ok, stdout=stdout)

    def build(self):
        from ext import cpq_scenarios
        self.pick_start = self.pick.randrange(len(STARTS))
        cpq_scenarios.run(self)
        return {"jobs": self.jobs, "checks": self.checks}


def build(world, data_dir):
    return Desk(world, data_dir).build()
