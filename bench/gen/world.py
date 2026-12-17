#!/usr/bin/env python3
"""Generate bench/worlds/<slug>/world.json (schema revops-bench.world.v1) for the roster companies.

  python3 bench/gen/world.py --all            # every roster company, then bench/worlds/fingerprints.json
  python3 bench/gen/world.py --only lumenquay # one company (fingerprints.json updated for it)
  options: --no-validate (skip schema + FK validation), --out DIR (default bench/worlds)

Deterministic: per-company seed = sha256(f"{master_seed}:{slug}"), named random streams per component,
no wall clock, sorted iteration. Same command twice gives byte-identical files.

Conventions the exporters rely on (also in bench/schema/CHANGES.md):
- opportunity.amount, deal_terms.line_items, contract.annual_value and invoices share the deal's currency;
  products and price_changes are one price book in the company home currency, and line-item list prices are
  that book converted at fx_to_home on the quote (2 decimals).
- Truth values that aggregate money across deals (claims, forecast_calls, targets, arr_movements) are in the
  home currency: amount * fx_to_home[currency], rounded to 2 decimals.
"""
import argparse
import json
import math
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from common import (AS_OF, add_months, canon, company_name, day, display_first, fiscal_quarter, fiscal_quarter_bounds, iso,  # noqa
                    lognorm, month_key, month_start, person, pick_weighted, poisson, r2, round_amount, sha, slugify,
                    stream, syllable, ymd, LEGAL)
import cohort3 as C3  # noqa: E402
import events as EV  # noqa: E402
import plants as PL  # noqa: E402

GEN_VERSION = "bench-gen-1"
FX_USD = {"USD": 1.0, "EUR": 1.08, "GBP": 1.27, "CAD": 0.73, "AUD": 0.66, "JPY": 0.0067, "KRW": 0.00073,
          "MXN": 0.055, "PLN": 0.25, "CHF": 1.13, "SEK": 0.095, "NOK": 0.093, "DKK": 0.145, "SGD": 0.75,
          "INR": 0.0119, "BRL": 0.18, "NZD": 0.6}
ZERO_DECIMAL = ("JPY", "KRW")
COUNTRY_CUR = {"US": "USD", "CA": "CAD", "GB": "GBP", "IE": "EUR", "DE": "EUR", "FR": "EUR", "NL": "EUR",
               "AT": "EUR", "IT": "EUR", "ES": "EUR", "PT": "EUR", "DK": "EUR", "CZ": "EUR", "JP": "JPY",
               "KR": "KRW", "TW": "USD", "MX": "MXN", "PL": "PLN", "CH": "CHF", "AU": "AUD", "IN": "USD"}
TZ = {"US": "America/Chicago", "CA": "America/Toronto", "GB": "Europe/London", "IE": "Europe/Dublin",
      "DE": "Europe/Berlin", "FR": "Europe/Paris", "NL": "Europe/Amsterdam", "AT": "Europe/Vienna",
      "IT": "Europe/Rome", "ES": "Europe/Madrid", "PT": "Europe/Lisbon", "DK": "Europe/Copenhagen",
      "CZ": "Europe/Prague", "JP": "Asia/Tokyo", "KR": "Asia/Seoul", "TW": "Asia/Taipei", "MX": "America/Mexico_City",
      "PL": "Europe/Warsaw", "CH": "Europe/Zurich", "AU": "Australia/Sydney", "IN": "Asia/Kolkata"}
# Cohort 3 only: the first 50 worlds have accounts in some of these countries (DK and IN billed in EUR and USD, BR,
# SE, NZ without a time zone), so their maps above stay as they are.
COUNTRY_CUR_3 = {**COUNTRY_CUR, "DK": "DKK", "IN": "INR", "SE": "SEK", "NO": "NOK", "SG": "SGD", "BR": "BRL",
                 "NZ": "NZD", "FI": "EUR", "BE": "EUR"}
TZ_3 = {**TZ, "SE": "Europe/Stockholm", "NO": "Europe/Oslo", "SG": "Asia/Singapore", "BR": "America/Sao_Paulo",
        "NZ": "Pacific/Auckland", "FI": "Europe/Helsinki", "BE": "Europe/Brussels"}
LADDERS = {
    "default": ["Discovery", "Qualified", "Proposal", "Negotiation"],
    "enterprise": ["Discovery", "Qualified", "Solution", "Proposal", "Negotiation"],
    "plg": ["Trial", "Qualified", "Proposal", "Negotiation"],
}
HS_LABELS = {"Discovery": "Appointment Scheduled", "Trial": "Trial Started", "Qualified": "Qualified To Buy",
             "Solution": "Presentation Scheduled", "Proposal": "Decision Maker Bought-In",
             "Negotiation": "Contract Sent", "Closed Won": "Closed Won", "Closed Lost": "Closed Lost"}
LOSS = ["Price", "No decision", "Competitor", "No budget", "Timing", "Missing feature", "Champion left"]
PLG_ARCH = ("plg_usage", "plg_freemium", "marketplace", "micro_ticket")
ENT_ARCH = ("enterprise_saas", "legacy_hardware_service", "legacy_usage_contracts", "hardware_usage_subscription",
            "mega_tech_sample", "long_cycle_public", "capital_projects")
TECH = ["warehouse-x", "crm-y", "erp-z", "billing-q", "bi-k", "ticketing-t", "payments-p", "hris-h"]
COMPETITORS = ["Fernbrook", "Vantleigh", "Orrimoor", "Quessant", "Brightwold", "Tamberlyn"]


class Ctx:
    """Everything the builders share for one company."""

    def __init__(self, entry, arch, master_seed):
        self.e = entry
        self.arch_name = entry["archetype"]
        self.arch = arch["archetypes"][entry["archetype"]]
        self.g = self.arch["generator"]
        self.seed = sha(f"{master_seed}:{entry['slug']}")
        self.slug = entry["slug"]
        self.start = day(entry["history_start"])
        self.asof = day(AS_OF)
        self.fy = entry["fy_start_month"]
        self.home = entry["home_currency"]
        self.fx = {c: r2(FX_USD[c] / FX_USD[self.home]) if FX_USD[c] / FX_USD[self.home] >= 0.01 else
                   round(FX_USD[c] / FX_USD[self.home], 6) for c in entry["currencies"]}
        self.cohort3 = entry.get("cohort") == 3
        if self.cohort3:   # six significant digits: two decimals would move INR and the crowns by up to 16%
            self.fx = {c: float(f"{FX_USD[c] / FX_USD[self.home]:.6g}") for c in entry["currencies"]}
        self.fx[self.home] = 1.0
        self.country_cur = COUNTRY_CUR_3 if self.cohort3 else COUNTRY_CUR
        self.tz = TZ_3 if self.cohort3 else TZ
        # how many home-currency units make up one dollar-like unit (archetypes.json acv_unit_scale)
        self.unit_scale = arch.get("acv_unit_scale", {}).get(self.home, 1) if self.cohort3 else 1
        self.n_target = entry["target_opportunities"]
        # cp1252 exports need text outside ASCII: those companies' people keep their names' accents
        self.accented = "cp1252" in entry["messy_kinds"]
        self.w = {}
        self.ids = {}

    def rng(self, name):
        return stream(self.seed, name)

    def nid(self, prefix, width=5):
        n = self.ids.get(prefix, 0) + 1
        self.ids[prefix] = n
        return f"{prefix}{n:0{width}d}"

    def to_home(self, amount, cur):
        return r2(amount * self.fx.get(cur, 1.0))

    def from_home(self, amount, cur):
        return self.cents(amount / self.fx.get(cur, 1.0), cur)

    def cents(self, amount, cur):
        """Rounded to the currency's minor unit (cohort 3 writes no fractions of a yen or won)."""
        return float(round(amount)) if self.cohort3 and cur in ZERO_DECIMAL else r2(amount)


# ---------------------------------------------------------------- org
def build_org(c):
    e, rng = c.e, c.rng("org")
    depts = []
    fn = {"Executive": "exec", "Division leadership": "exec", "Sales": "sales", "Field Sales": "sales",
          "Inside Sales": "sales", "Key Accounts": "sales", "Sales Development": "sales_dev",
          "Customer Success": "customer_success", "Customer Service": "customer_success", "RevOps": "revops",
          "Sales Operations": "revops", "Deal Desk": "revops", "Marketing": "marketing", "Finance": "finance",
          "Finance and Ops": "finance", "Legal": "legal", "Product": "product", "Product and Engineering": "product",
          "Engineering": "engineering", "Operations": "operations", "Partners": "partners",
          "Partner Sales": "partners"}
    for i, name in enumerate(e["departments"]):
        depts.append({"id": f"D{i + 1:02d}", "name": name, "parent_id": None if i == 0 else "D01", "head_id": None,
                      "function": fn.get(name, "other")})
    if c.cohort3:
        depts = C3.departments(e)
    by_fn = {}
    for d in depts:
        by_fn.setdefault(d["function"], d["id"])
    sales_d = by_fn.get("sales", "D01")
    emps = []
    used = set()

    def mk(title, role, dept, mgr, hire, **kw):
        while True:
            f, l = person(rng)
            if (f, l) not in used:
                used.add((f, l))
                break
        eid = c.nid("E", 4)
        emp = {"id": eid, "name": f"{display_first(f, c.accented)} {l}", "email": f"{f.lower()}.{l.lower()}@{e['domain']}",
               "department_id": dept, "title": title, "role": role, "manager_id": mgr, "segment": None,
               "territory_id": None, "location": "", "hire_date": iso(hire), "ramp_end_date": None,
               "departure_date": None, "quota_annual": None, "ote": None}
        emp.update(kw)
        emps.append(emp)
        return emp

    early = c.start - 400
    ceo = mk("CEO", "exec", "D01", None, early - 200, location=e["customer_profile"]["countries"][0])
    depts[0]["head_id"] = ceo["id"]
    cro = mk(e["org_chart"].get("sales_head") or e["org_chart"]["layers"][0].split("-> ")[1], "cro", sales_d, ceo["id"], early - 100)
    for d in depts:
        if d["id"] == sales_d:
            d["head_id"] = cro["id"]
    segs = e["customer_profile"]["segments"]
    acv_lo, acv_hi = e["customer_profile"]["acv_range"]
    mid_acv = math.sqrt(acv_lo * acv_hi)
    n_reps = max(2, min(e["org_chart"]["quota_reps"] or 2, round(c.n_target / 32)))
    if e["slug"] in PL.TWO_REP_COMPANIES:
        n_reps = 2
    elif c.cohort3 and e["org_chart"]["quota_reps"] <= 2:
        n_reps = e["org_chart"]["quota_reps"]
    n_mgr = 0 if n_reps <= 4 else max(1, min(e["org_chart"]["sales_managers"] or 1, n_reps // 6))
    mgrs = [mk("Sales Manager", "sales_manager", sales_d, cro["id"], early, segment=segs[i % len(segs)])
            for i in range(n_mgr)]
    first_ae = None
    for ev in e["events"]:
        if ev["kind"] == "first_aes":
            first_ae = day(ev["date"])
    reps = []
    for i in range(n_reps):
        seg = segs[i % len(segs)] if len(segs) < 3 else (["SMB", "Mid-market", "Enterprise", "SMB", "Mid-market"]
                                                          [i % 5] if "SMB" in segs else segs[i % len(segs)])
        hire = first_ae if first_ae else early + rng.randint(0, 200)
        quota = round_amount(mid_acv * {"SMB": 0.5, "Mid-market": 1.0, "Enterprise": 2.5}.get(seg, 1.0) * 8)
        mgr = mgrs[i % len(mgrs)]["id"] if mgrs else cro["id"]
        reps.append(mk("Account Executive", "ae", sales_d, mgr, hire, segment=seg, quota_annual=quota,
                       ote=round_amount(quota / 4.6), ramp_end_date=iso(hire + 189)))
    # attrition with backfill (keeps every segment staffed)
    for r in list(reps):
        if rng.random() < 0.22 and c.asof - day(r["hire_date"]) > 300:
            leave = rng.randint(max(day(r["hire_date"]) + 240, c.start + 60), c.asof - 120)
            r["departure_date"] = iso(leave)
            hire = leave + rng.randint(20, 60)
            reps.append(mk("Account Executive", "ae", sales_d, r["manager_id"], hire, segment=r["segment"],
                           quota_annual=r["quota_annual"], ote=r["ote"], ramp_end_date=iso(hire + 189)))
    # every team has lost at least one rep by as-of (orphan and reassignment cases need one), except a company
    # whose only rep is its first
    if not (c.cohort3 and n_reps == 1 and first_ae) and not any(r["departure_date"] for r in reps):
        elig = [r for r in reps if c.asof - day(r["hire_date"]) > 420]
        if elig:
            r = elig[0]
            leave = rng.randint(max(day(r["hire_date"]) + 240, c.start + 60), c.asof - 120)
            r["departure_date"] = iso(leave)
            hire = leave + rng.randint(20, 60)
            reps.append(mk("Account Executive", "ae", sales_d, r["manager_id"], hire, segment=r["segment"],
                           quota_annual=r["quota_annual"], ote=r["ote"], ramp_end_date=iso(hire + 189)))
    # one recently hired, still ramping rep (territories ramping decoy) unless the team is tiny
    if n_reps >= 3:
        hire = c.asof - rng.randint(110, 175)
        reps.append(mk("Account Executive", "ae", sales_d, reps[0]["manager_id"], hire, segment=reps[0]["segment"],
                       quota_annual=reps[0]["quota_annual"], ote=reps[0]["ote"], ramp_end_date=iso(hire + 189)))
    if c.accented and all(r["name"].isascii() for r in reps):
        # the rep table is a cp1252 export too: the first rep's surname keeps its accent (the email stays ASCII)
        first, _, last = reps[0]["name"].partition(" ")
        for plain, acc in (("e", "é"), ("o", "ö"), ("a", "à"), ("u", "ü"), ("i", "ï")):
            if plain in last:
                reps[0]["name"] = f"{first} {last.replace(plain, acc, 1)}"
                break
    cs_d = by_fn.get("customer_success", "D01")
    csm_head = mk("Head of Customer Success", "csm", cs_d, ceo["id"], early)
    for d in depts:
        if d["id"] == cs_d and d["id"] != "D01":
            d["head_id"] = csm_head["id"]
    for _ in range(max(1, n_reps // 4)):
        mk("Customer Success Manager", "csm", cs_d, csm_head["id"], early + rng.randint(0, 300))
    fin_d = by_fn.get("finance", "D01")
    cfo = mk("CFO", "finance", fin_d, ceo["id"], early)
    for d in depts:
        if d["id"] == fin_d and d["id"] != "D01":
            d["head_id"] = cfo["id"]
    if "revops" in by_fn:
        mk("RevOps Manager", "revops", by_fn["revops"], cro["id"], early + 30)
    if "legal" in by_fn:
        mk("Commercial Counsel", "legal", by_fn["legal"], cfo["id"], early + 30)
    for emp in emps:
        if not emp["location"]:
            emp["location"] = e["customer_profile"]["countries"][0]
    c.w["departments"] = depts
    c.w["employees"] = emps
    c.reps = [r for r in emps if r["role"] == "ae"]
    c.ceo, c.cro, c.cfo, c.csms = ceo, cro, cfo, [x for x in emps if x["role"] == "csm"]
    # territories: one per segment and rep
    terrs = []
    for i, r in enumerate(c.reps):
        tid = f"T{i + 1:03d}"
        terrs.append({"id": tid, "name": f"{r['segment']} {i + 1:02d}", "segment": r["segment"],
                      "region": e["customer_profile"]["countries"][0], "owner_id": None if r["departure_date"]
                      else r["id"], "created_date": r["hire_date"], "event_id": None})
        r["territory_id"] = tid
    c.w["territories"] = terrs
    if c.cohort3:
        C3.shape_org(c)


def active_reps(c, dn, segment=None):
    out = [r for r in c.reps if day(r["hire_date"]) <= dn and (not r["departure_date"] or day(r["departure_date"]) > dn)]
    if segment:
        seg = [r for r in out if r["segment"] == segment]
        if seg:
            return seg
    return out


# ---------------------------------------------------------------- catalogue
def build_catalogue(c):
    e, model = c.e, c.e["model"]
    acv_lo, acv_hi = e["customer_profile"]["acv_range"]
    mid = math.sqrt(acv_lo * acv_hi)
    plat = round_amount(max(500, mid * 0.35))
    if c.cohort3 and mid * 0.35 < 1000 * c.unit_scale:
        plat = float(round(mid * 0.35 / (10 * c.unit_scale)) * 10 * c.unit_scale)
    seat = float(max(5, round(mid * 0.004 / 5) * 5))
    prods = [
        ("PLAT-CORE", "Core platform", "platform", plat, "year", "recurring"),
        ("PLAT-PRO", "Pro platform", "platform", round_amount(plat * 2), "year", "recurring"),
        ("SEAT", "User seat", "seats", seat, "user", "recurring"),
        ("SUP-PREM", "Premium support", "support", round_amount(plat * 0.35), "year", "recurring"),
        ("ONBOARD", "Onboarding", "services", round_amount(max(1000, plat * 0.25)), "project", "one_time"),
        ("TRAIN", "Training day", "services", round_amount(max(800, plat * 0.1)), "project", "one_time"),
        ("LEGACY-ADD", "Legacy add-on", "addons", round_amount(plat * 0.12), "year", "recurring"),
    ]
    if model in ("usage", "hybrid"):
        prods.append(("USAGE-UNIT", "Usage units (thousand)", "usage", 2.0, "unit", "usage"))
    if model == "hardware_service":
        prods = [("SVC-CONTRACT", "Service contract", "platform", plat, "year", "recurring"),
                 ("SVC-UNIT", "Covered machine", "seats", round_amount(max(500, mid * 0.02)), "unit", "recurring"),
                 ("SUP-PREM", "24x7 support", "support", round_amount(plat * 0.35), "year", "recurring"),
                 ("ONBOARD", "Installation", "services", round_amount(plat * 0.3), "project", "one_time"),
                 ("TRAIN", "Operator training", "services", round_amount(plat * 0.08), "project", "one_time"),
                 ("LEGACY-ADD", "Legacy remote module", "addons", round_amount(plat * 0.1), "year", "recurring")]
    if model in ("services", "transactional"):
        prods = [("PLAT-CORE", "Retainer" if model == "services" else "Supply agreement", "platform", plat, "year",
                  "recurring"),
                 ("SEAT", "Service block" if model == "services" else "Delivery lane", "seats", seat, "unit",
                  "recurring"),
                 ("SUP-PREM", "Priority service", "support", round_amount(plat * 0.3), "year", "recurring"),
                 ("ONBOARD", "Project kickoff", "services", round_amount(plat * 0.2), "project", "one_time"),
                 ("TRAIN", "Workshop", "services", round_amount(plat * 0.08), "project", "one_time"),
                 ("LEGACY-ADD", "Legacy add-on", "addons", round_amount(plat * 0.1), "year", "recurring")]
    for ev in e["events"]:
        sku = ev["params"].get("sku")
        if sku:
            # priced like the core plan, so a launch that replaces the core line keeps the price book intact
            prods.append((sku, sku.replace("-", " ").title(), "platform", plat, "year", "recurring"))
    c.w["products"] = [{"sku": s, "name": n, "family": f, "description": f"{n} ({f})", "list_price": float(p),
                        "unit": u, "billing": b, "active": s != "LEGACY-ADD", "currency": c.home}
                       for s, n, f, p, u, b in prods]
    c.core_sku = c.w["products"][0]["sku"]
    c.unit_sku = c.w["products"][1]["sku"] if model == "hardware_service" else (
        "SEAT" if any(p["sku"] == "SEAT" for p in c.w["products"]) else c.w["products"][1]["sku"])
    c.fee_sku, c.legacy_sku, c.usage_metric = "ONBOARD", "LEGACY-ADD", "usage units (thousand)"
    if c.cohort3:
        unit_price = round_amount(max(500, mid * 0.02)) if model == "hardware_service" else seat
        C3.catalogue(c, plat, unit_price, [ev["params"]["sku"] for ev in e["events"] if ev["params"].get("sku")])
    c.w["price_changes"] = []
    c.w["price_rules"] = [
        {"name": "Rep discount limit", "kind": "discount_limit", "skus": [], "families": [], "priority": 0,
         "active": True, "starts_on": None, "ends_on": None, "config": {"max_percent": "20"}},
        {"name": "Services discount limit", "kind": "discount_limit", "skus": [], "families": ["services"],
         "priority": 0, "active": True, "starts_on": None, "ends_on": None, "config": {"max_percent": "10"}},
        {"name": "Unit minimum", "kind": "minimum", "skus": [c.unit_sku], "families": [], "priority": 0,
         "active": True, "starts_on": None, "ends_on": None, "config": {"min_quantity": "5"}},
        {"name": "Three-year term", "kind": "term_discount", "skus": [], "families": ["platform"], "priority": 0,
         "active": True, "starts_on": None, "ends_on": None, "config": {"min_months": 36, "discount_percent": "5"}},
        {"name": "Yearly uplift", "kind": "year_uplift", "skus": [], "families": [], "priority": 0, "active": True,
         "starts_on": None, "ends_on": None, "config": {"percent": "5"}},
    ]
    if c.cohort3:
        families = {p["family"] for p in c.w["products"]}
        c.w["price_rules"] = [r for r in c.w["price_rules"] if set(r["families"]) <= families] + C3.extra_rules(c)
    c.w["discount_policy"] = {"tiers": [{"max_discount": 10, "approver": "none"},
                                        {"max_discount": 20, "approver": "Manager"},
                                        {"max_discount": 30, "approver": "VP Sales"},
                                        {"max_discount": 100, "approver": "CFO"}], "params": {}}
    c.approval_lines = sorted(t["max_discount"] for t in c.w["discount_policy"]["tiers"] if t["max_discount"] < 100)


def list_price_on(c, sku, dn):
    p = next(x for x in c.w["products"] if x["sku"] == sku)
    chs = sorted([x for x in c.w["price_changes"] if x["sku"] == sku], key=lambda x: x["effective_date"])
    past = [x for x in chs if day(x["effective_date"]) <= dn]
    if past:
        return past[-1]["list_price"]
    return chs[0]["old_list_price"] if chs else p["list_price"]


def required_role(c, disc):
    for t in c.w["discount_policy"]["tiers"]:
        if disc < t["max_discount"]:  # deal-desk: a tier applies under its max (10.0 needs a Manager)
            return t["approver"]
    return "CFO"


# ---------------------------------------------------------------- accounts
def new_account(c, rng, dn, segment=None, source="organic"):
    e = c.e
    prof = e["customer_profile"]
    segs = prof["segments"]
    if segment is None:
        wts = {"SMB": 0.5, "Mid-market": 0.33, "Enterprise": 0.17}
        segment = pick_weighted(rng, segs, [wts.get(s, 0.3) for s in segs])
    lo, hi = prof["employee_range"]
    idx = segs.index(segment) if segment in segs else 0
    frac = (idx + rng.random()) / len(segs)
    employees = int(round(math.exp(math.log(max(lo, 1)) + frac * (math.log(hi) - math.log(max(lo, 1))))))
    country = pick_weighted(rng, prof["countries"], [3] + [1] * (len(prof["countries"]) - 1))
    inds = prof["industries"]
    industry = pick_weighted(rng, inds, [3, 2.5] + [1.5] * (len(inds) - 2))
    tech = sorted({rng.choice(TECH) for _ in range(rng.randint(1, 3))})
    # ground-truth fit: first two industries + middle size band + a key technology
    score = (1 if industry in inds[:2] else 0) + (1 if 0.25 <= frac <= 0.85 else 0) + (1 if c.fit_tech in tech else 0)
    fit = "best" if score >= 3 or (score == 2 and rng.random() < 0.4) else ("poor" if score == 0 else "good")
    while True:
        name = company_name(rng)
        if name not in c.acct_names:
            c.acct_names.add(name)
            break
    dom = f"{slugify(name)}.example"
    aid = c.nid("A", 5)
    a = {"id": aid, "name": f"{name} {rng.choice(LEGAL)}" if rng.random() < 0.5 else name, "domain": dom,
         "website": f"https://www.{dom}/", "parent_id": None, "duplicate_of": None, "type": "prospect",
         "segment": segment, "size_band": segment, "industry": industry, "sub_industry": None, "naics": None,
         "employees": employees, "annual_revenue": float(round_amount(
             employees * rng.uniform(80000, 260000) * c.unit_scale)),
         "country": country, "state": None, "postal_code": None, "metro": None, "time_zone": c.tz.get(country),
         "funding_stage": rng.choice(["Seed", "Series A", "Series B", "Series C", "Private", "Public"]),
         "company_type": "public" if employees > 5000 and rng.random() < 0.5 else "private",
         "use_case": rng.choice(["reporting", "automation", "compliance", "operations", "analytics"]),
         "tech_stack": tech, "gtm_share_pct": r2(rng.uniform(3, 30) if fit != "poor" else rng.uniform(1, 8)),
         "owner_id": None, "territory_id": None, "created_date": iso(dn), "source": source, "locked": False,
         "lock_reason": None, "fit": fit, "potential": None, "customer_since": None, "churn_date": None,
         "churn_reason": None, "trusted": None}
    reps = active_reps(c, dn, segment)
    owner = reps[int(sha(aid)[:8], 16) % len(reps)] if reps else c.ceo
    a["owner_id"] = owner["id"]
    a["territory_id"] = owner.get("territory_id")
    a["potential"] = float(round_amount(c.acv_home(segment, rng) * rng.uniform(2.0, 6.0)))
    c.w["accounts"].append(a)
    c.acct[aid] = a
    make_contacts(c, rng, a, dn)
    return a


def make_contacts(c, rng, a, dn):
    titles = [("CFO", "economic_buyer"), ("Operations Director", "champion"), ("IT Manager", "technical"),
              ("Procurement Lead", "procurement"), ("Team Lead", "user"), ("COO", "decision_maker")]
    n = rng.randint(2, 4) if a["segment"] != "Enterprise" else rng.randint(3, 5)
    chosen = titles[:2] + rng.sample(titles[2:], n - 2)
    for title, persona in chosen:
        f, l = person(rng)
        cid = c.nid("C", 6)
        con = {"id": cid, "account_id": a["id"], "first_name": display_first(f, c.accented), "last_name": l,
               "email": f"{f.lower()}.{l.lower()}@{a['domain']}", "title": title, "persona": persona,
               "owner_id": a["owner_id"], "created_date": iso(dn), "last_activity_date": None, "left_date": None,
               "email_status": "valid", "email_opt_out": rng.random() < 0.03, "do_not_call": rng.random() < 0.02}
        c.w["contacts"].append(con)
        c.contacts_by_acct.setdefault(a["id"], []).append(con)


# ---------------------------------------------------------------- stages
def build_stages(c):
    if c.arch_name in PLG_ARCH:
        ladder = LADDERS["plg"]
    elif c.arch_name in ENT_ARCH:
        ladder = LADDERS["enterprise"]
    else:
        ladder = LADDERS["default"]
    c.ladder = ladder
    n = len(ladder)
    stages = []
    for i, s in enumerate(ladder):
        stages.append({"name": s, "order": i + 1, "probability": float(round(10 + 70 * i / max(1, n - 1))),
                       "is_closed": False, "is_won": False,
                       "required_fields": ["amount", "close_date"] if i >= n - 2 else [],
                       "valid_from": None, "valid_to": None})
    stages.append({"name": "Closed Won", "order": n + 1, "probability": 100.0, "is_closed": True, "is_won": True,
                   "required_fields": ["amount", "close_date"], "valid_from": None, "valid_to": None})
    stages.append({"name": "Closed Lost", "order": n + 2, "probability": 0.0, "is_closed": True, "is_won": False,
                   "required_fields": ["loss_reason"], "valid_from": None, "valid_to": None})
    c.stage_names = {s["name"]: s["name"] for s in stages}
    c.w["stages"] = stages
    style = c.e["crm_style"]
    if style == "SF":
        labels = {s["name"]: s["name"] for s in stages}
    elif style == "HS":
        labels = {s["name"]: HS_LABELS.get(s["name"], s["name"]) for s in stages}
    else:
        labels = {s["name"]: (f"S{s['order']} - {s['name']}" if not s["is_closed"] else s["name"].upper())
                  for s in stages}
    c.labels = labels


def fc_for(c, stage):
    i = c.ladder.index(stage)
    n = len(c.ladder)
    return "commit" if i == n - 1 else ("best_case" if i == n - 2 else "pipeline")


# ---------------------------------------------------------------- simulation
def season(c, dn):
    """Bookings seasonality: fiscal Q4 heavier; edu buys in spring/summer."""
    q = int(fiscal_quarter(dn, c.fy)[-1])
    if c.arch_name == "seasonal_edu":
        m = int(iso(dn)[5:7])
        return 1.6 if m in (3, 4, 5, 6) else (0.6 if m in (11, 12, 1) else 1.0)
    if c.g.get("season_months"):   # weight per calendar month, January first (archetypes.json)
        return c.g["season_months"][int(iso(dn)[5:7]) - 1]
    return {1: 0.85, 2: 0.95, 3: 1.0, 4: 1.2}[q]


def q4_shift(c, rng, close_day, entries, amount_home):
    """Fiscal year-end steering toward the archetype's Q4-share band midpoint (bookings share of the fiscal year
    closing in fiscal Q4, lane D's realism metric). A running tally per fiscal year decides: while the year
    before is under target, a deal closing in the first 60 days of a fiscal year is pulled into the last three
    weeks of the previous Q4 and a deal at the end of Q3 slips into Q4; while it is over target, a deal in Q4's last
    60 days slips into Q1 and one in Q4's first 30 days closes in Q3."""
    lo, hi = c.arch["bands"].get("q4_bookings_share_pct", [24, 26])
    target = (lo + hi) / 200.0
    tally = c.q4_tally

    def share(fy):
        q4, tot = tally.get(fy, (0.0, 0.0))
        return q4 / tot if tot else target
    q = fiscal_quarter(close_day, c.fy)
    qs, qe = fiscal_quarter_bounds(q, c.fy)
    last_entry = entries[-1][1]
    new = close_day
    if q.endswith("Q1") and close_day - qs < 75:
        prev_fy = fiscal_quarter(qs - 1, c.fy)[:-3]
        cand = max(qs - 1 - rng.randint(0, 20), last_entry + 1)   # signed right after the last stage step
        if share(prev_fy) < target and cand < qs:
            new = cand
    elif q.endswith("Q4") and (qe - close_day < 60 or share(q[:-3]) > target + 0.08):
        if share(q[:-3]) > target:
            new = qe + 1 + rng.randint(0, 20)   # far over target (a ramping first year): any Q4 deal can slip
    elif q.endswith("Q4") and close_day - qs < 30:
        cand = max(qs - 1 - rng.randint(0, 20), last_entry + 1)
        if share(q[:-3]) > target and cand < qs:
            new = cand                                  # signed before the quarter turned
    elif q.endswith("Q3") and qe - close_day < 30:
        if share(q[:-3]) < target:
            new = qe + 1 + rng.randint(0, 20)           # slips into Q4
    fq = fiscal_quarter(new, c.fy)
    q4, tot = tally.get(fq[:-3], (0.0, 0.0))
    tally[fq[:-3]] = (q4 + (amount_home if fq.endswith("Q4") else 0.0), tot + amount_home)
    return new


def arr_on(c, dn):
    return sum(c.to_home(k["annual_value"] + sum(am["annual_change"] for am in c.amends.get(k["id"], [])
                                                 if day(am["effective_date"]) <= dn), k["currency"])
               for k in c.w["contracts"] if day(k["start_date"]) <= dn <= day(k["end_date"]))


def churn_year(k_old):
    """Calendar year in which a lost renewal shows as churn in the ARR bridge (the month after the end)."""
    return ymd(day(k_old["end_date"]) + 1)[0]


def churn_steer(c, k_old, won):
    """Renewal outcome paced to the band midpoint of gross churn (churned ARR in a calendar year over ARR at the
    end of the year before, lane D's measure) instead of an independent draw. A running tally per year decides;
    event-driven renewals keep their draw and count toward the tally."""
    y = churn_year(k_old)
    end = day(k_old["end_date"])
    lo, hi = c.arch["bands"].get("gross_churn_annual_pct", [0, 0])
    ref = day(f"{y - 1}-12-31")
    base = c.churn_base.get(y)
    if base is None:
        base = arr_on(c, ref)
        if c.asof_sim >= ref:
            c.churn_base[y] = base
    this = c.to_home(k_old["annual_value"] + c.amend_total(k_old["id"]), k_old["currency"])
    pace = (lo + hi) / 200.0 * base * ((end + 1 - day(f"{y}-01-01") + 15) / 365.0)
    # a licence_change year: its event churn is left out of the tally (so it shows), the rest of the year runs
    # lighter so the year as a whole stays in the band
    if any(ev["kind"] == "licence_change" and int(ev["date"][:4]) == y for ev in c.e["events"]):
        pace *= 0.6
    # a lost_client event churns the largest contract after the loop: its share of ARR counts toward the year
    pace -= base * sum(ev["params"].get("share", 0.0) for ev in c.e["events"]
                       if ev["kind"] == "lost_client" and int(ev["date"][:4]) == y)
    churn = c.churn_tally.get(y, 0.0) + this / 2.0 <= pace
    if churn:
        c.churn_tally[y] = c.churn_tally.get(y, 0.0) + this
    return not churn


def plan_deal(c, rng, a, dn, kind, base_amount_home=None, term_months=12, k_old=None):
    """Create one opportunity with its full lifecycle. Returns the opportunity dict."""
    g = c.g
    seg = a["segment"]
    seg_cycle = {"SMB": 0.6, "Mid-market": 1.0, "Enterprise": 1.6}.get(seg, 1.0)
    fitm = {"best": 1.6, "good": 1.0, "poor": 0.45}[a["fit"] or "good"]
    if kind == "renewal":
        # churn_annual is a yearly rate: a renewal after a multi-year term carries the whole term's risk
        p_churn = g["churn_annual"] * (term_months / 12.0) * \
            {"best": 0.8, "good": 1.0, "poor": 1.3}[a["fit"] or "good"]
        p_win = max(0.3, min(0.98, 1 - p_churn * EV.churn_multiplier(c, dn, a)))
        cycle = max(10, lognorm(rng, 60, 0.3))
    elif kind == "expansion":
        p_win = min(0.85, g["win_rate"] * 1.6 * (0.8 + 0.2 * fitm))
        cycle = max(7, lognorm(rng, g["cycle_median"] * 0.7 * seg_cycle, 0.45))
    else:
        p_win = min(0.8, g["win_rate"] * fitm)
        cycle = max(7, lognorm(rng, g["cycle_median"] * seg_cycle, 0.45))
    won = rng.random() < p_win
    if kind == "renewal" and k_old is not None:
        if EV.churn_multiplier(c, dn, a) == 1.0:
            won = churn_steer(c, k_old, won)
        elif not won and not any(e["kind"] == "licence_change" and day(e["date"]) - 90 <= dn < day(e["date"]) + 90
                                 for e in c.e["events"]):
            # event-driven churn counts toward the year's pace, so steered renewals make room for it (a
            # licence change is the exception: its spike must stand out against the months before)
            y = churn_year(k_old)
            c.churn_tally[y] = c.churn_tally.get(y, 0.0) + c.to_home(k_old["annual_value"] +
                                                                     c.amend_total(k_old["id"]), k_old["currency"])
    if base_amount_home is None:
        base_amount_home = c.acv_home(seg, rng) * (0.4 if kind == "expansion" else 1.0) * EV.size_multiplier(c, dn)
    cur = c.country_cur.get(a["country"], c.home)
    if cur not in c.fx:
        cur = c.home
    # stage path
    ladder = c.ladder
    n = len(ladder)
    if won:
        path = list(ladder)
        if n >= 4 and rng.random() < 0.12:
            del path[rng.randint(1, n - 2)]          # skip a middle stage
        elif n >= 4 and rng.random() < 0.06:
            k = rng.randint(2, n - 2)
            path = path[:k + 1] + [path[k - 1], path[k]] + path[k + 1:]   # loop back one stage
        life = cycle
    else:
        k = rng.randint(1, n)
        path = list(ladder[:k])
        life = cycle * rng.uniform(0.4, 1.0)
    weights = [rng.uniform(0.6, 1.4) for _ in path]
    tot = sum(weights)
    entries, t = [], dn
    for s, w in zip(path, weights):
        entries.append((s, t))
        t = t + max(1, int(round(life * w / tot)))
    close_actual = max(t, entries[-1][1] + 1)
    if won:
        close_actual = q4_shift(c, rng, close_actual, entries, base_amount_home)
    oid = c.nid("O", 6)
    owner = c.acct[a["id"]]["owner_id"]
    o = {"id": oid, "name": f"{a['name']} - {kind}", "account_id": a["id"], "owner_id": owner, "type": kind,
         "segment": seg, "source": EV.source_for(c, rng, dn), "currency": cur, "amount": 0.0, "stage": "",
         "status": "open", "forecast_category": "pipeline", "probability": 0.0, "created_date": iso(dn),
         "close_date": "", "original_close_date": "", "next_step": None, "next_step_date": None,
         "next_meeting_date": None, "last_activity_date": None, "last_modified_date": iso(dn), "loss_reason": None,
         "competitor": None, "new_logo": kind == "new", "decision_maker_id": None, "contract_id": None,
         "deal_terms": None}
    cons = c.contacts_by_acct.get(a["id"], [])
    dms = [x for x in cons if x["persona"] in ("economic_buyer", "decision_maker")]
    if dms and rng.random() < 0.8:
        o["decision_maker_id"] = dms[0]["id"]
    # close dates and pushes
    slip = rng.random() < g["push_rate"]
    if slip:
        orig = dn + int((close_actual - dn) * rng.uniform(0.5, 0.85))
    else:
        orig = close_actual + rng.randint(-5, 10)
    orig = max(orig, dn + 7)
    o["original_close_date"] = iso(orig)
    c._pending[oid] = (o, entries, close_actual, won, base_amount_home, slip)
    c.w["opportunities"].append(o)
    c.opp[oid] = o
    return o


def finalize_deal(c, rng, o, entries, close_actual, won, amount_home, slip):
    """Truncate at as-of, write stage events, close-date changes, terms, activities."""
    asof = c.asof
    is_closed = close_actual <= asof
    if is_closed:
        evs = list(entries) + [("Closed Won" if won else "Closed Lost", close_actual)]
    else:
        evs = [(s, d) for s, d in entries if d <= asof]
        if not evs:
            evs = [entries[0]]
    for s, d in evs:
        c.w["stage_events"].append({"opportunity_id": o["id"], "stage": s, "entered_date": iso(d)})
    o["stage"] = evs[-1][0]
    o["status"] = ("won" if won else "lost") if is_closed else "open"
    # line items are priced in the deal currency, so the amount is their sum
    terms = make_terms(c, rng, o, amount_home, close_actual if is_closed else asof)
    o["amount"] = r2(sum(li["quantity"] * li["net_price"] for li in terms["line_items"]))
    if o["status"] == "won" or (o["status"] == "open" and o["stage"] in c.ladder[-2:]):
        o["deal_terms"] = terms
    # close date history
    orig = day(o["original_close_date"])
    target_close = close_actual if is_closed else max(close_actual, asof + rng.randint(5, 80))
    if o["status"] == "open" and not slip:
        target_close = max(orig, asof + rng.randint(3, 75))
    changes = []
    cur_cd = orig
    if target_close - orig > 20:
        npush = 1 if rng.random() < 0.6 else 2
        steps = [orig + int((target_close - orig) * (k + 1) / npush) for k in range(npush)]
        when = day(o["created_date"])
        for k, nd in enumerate(steps):
            at = min(cur_cd, max(when + 1, nd - 25))
            at = max(at, day(o["created_date"]) + 1)
            at = min(at, asof)
            reason = rng.choice(["Budget review", "Legal review", "Procurement", None, None])
            changes.append({"opportunity_id": o["id"], "changed_at": iso(at), "from_close_date": iso(cur_cd),
                            "close_date": iso(nd), "push_reason": reason})
            cur_cd, when = nd, at
    elif is_closed and target_close != orig:
        at = min(target_close, asof)
        changes.append({"opportunity_id": o["id"], "changed_at": iso(at), "from_close_date": iso(orig),
                        "close_date": iso(target_close), "push_reason": None})
        cur_cd = target_close
    if is_closed and cur_cd != close_actual:
        changes.append({"opportunity_id": o["id"], "changed_at": iso(close_actual),
                        "from_close_date": iso(cur_cd), "close_date": iso(close_actual), "push_reason": None})
        cur_cd = close_actual
    # keep change dates ordered and not after the close
    last = day(o["created_date"])
    for ch in changes:
        d = max(day(ch["changed_at"]), last)
        if is_closed:
            d = min(d, close_actual)
        ch["changed_at"] = iso(d)
        last = d
    c.w["close_date_changes"].extend(changes)
    o["close_date"] = iso(cur_cd)
    # forecast category / probability / changes
    stage_fc = {s: fc_for(c, s) for s in c.ladder}
    if o["status"] == "open":
        o["forecast_category"] = stage_fc[o["stage"]]
    else:
        o["forecast_category"] = "closed" if won else "omitted"
    st = next(s for s in c.w["stages"] if s["name"] == o["stage"])
    o["probability"] = st["probability"]
    prev = "pipeline"
    for s, d in evs:
        if s in stage_fc and stage_fc[s] != prev:
            c.w["opportunity_changes"].append({"opportunity_id": o["id"], "changed_at": iso(d),
                                               "field": "forecast_category", "old": prev, "new": stage_fc[s],
                                               "reason": None})
            prev = stage_fc[s]
    if is_closed and prev != o["forecast_category"]:
        c.w["opportunity_changes"].append({"opportunity_id": o["id"], "changed_at": iso(close_actual),
                                           "field": "forecast_category", "old": prev,
                                           "new": o["forecast_category"], "reason": None})
    if not won and is_closed:
        o["loss_reason"] = rng.choice(LOSS)
        if o["loss_reason"] == "Competitor" or rng.random() < 0.2:
            o["competitor"] = rng.choice(COMPETITORS)
    elif rng.random() < 0.15:
        o["competitor"] = rng.choice(COMPETITORS)
    if o["status"] == "open":
        if rng.random() < 0.88:
            o["next_step"] = rng.choice(["Send proposal", "Security review call", "Pricing review",
                                         "Exec sponsor meeting", "Send order form", "Technical demo"])
            o["next_step_date"] = iso(asof + rng.randint(2, 21))
        if o["stage"] in c.ladder[-2:] and rng.random() < 0.65:
            o["next_meeting_date"] = iso(asof + rng.randint(2, 18))
    make_activities(c, rng, o, day(o["created_date"]), close_actual if is_closed else asof, is_closed)
    end = close_actual if is_closed else asof
    o["last_modified_date"] = iso(min(end, asof))
    return is_closed and won


def make_terms(c, rng, o, amount_home, price_day):
    g = c.g
    disc = 0.0 if rng.random() < 0.22 else min(45.0, max(1.0, lognorm(rng, g["discount_mean"], 0.5)))
    core = c.core_sku
    core_lp = list_price_on(c, core, price_day)
    # the background carries no bunching: within 2 points of an approval line the discount deal-desk reads
    # (against today's price book, method.md) is spread evenly over [B-2, B+2); only plants bunch. No discount
    # sits exactly on a line, where the policy's "up to" and the skill's "from" disagree.
    ratio = next(p["list_price"] for p in c.w["products"] if p["sku"] == core) / core_lp if core_lp else 1.0
    if disc:
        book = 100.0 * (1 - (1 - disc / 100.0) * ratio)
        for b in c.approval_lines:
            if b - 2 <= book < b + 2:
                book = b - 2 + 4 * rng.random()
                disc = max(0.5, 100.0 * (1 - (1 - book / 100.0) / ratio))
        disc = float(round(disc, 1))
        if disc in c.approval_lines:
            disc = disc + (0.1 if rng.random() < 0.5 else -0.1)
        disc = float(round(disc, 1))
    term = c.term_months(rng, o)
    unit = c.unit_sku
    unit_lp = list_price_on(c, unit, price_day)
    gross = amount_home / (1 - disc / 100.0)
    if o["type"] == "expansion":
        qty = max(5, int(round(gross / unit_lp)))
        lines = [(unit, qty, unit_lp)]
    else:
        qty = max(5, int(round(max(0.0, gross - core_lp) / unit_lp)))
        lines = [(core, 1, core_lp), (unit, qty, unit_lp)]
    if c.cohort3:
        lines = C3.deal_lines(c, o, gross, price_day)
    items = []
    for sku, q, lp in lines:
        lp_cur = c.from_home(lp, o["currency"])
        items.append({"sku": sku, "quantity": float(q), "list_price": float(lp_cur),
                      "net_price": c.cents(lp_cur * (1 - disc / 100.0), o["currency"]), "discount_pct": disc, "charge_type": "recurring"})
    role = required_role(c, disc)
    approval_id = None
    close = day(o["created_date"])
    if role != "none":
        approval_id = c.nid("AP", 6)
        approver = c.cfo if role == "CFO" else (c.cro if role == "VP Sales" else None)
        if approver is None:
            mgr = c.emp(o["owner_id"])["manager_id"] if c.emp(o["owner_id"]) else None
            approver = c.emp(mgr) or c.cro
        req = close + rng.randint(5, 40)
        c.w["approvals"].append({"id": approval_id, "subject": "opportunity", "subject_id": o["id"],
                                 "discount_pct": disc, "required_role": role, "approver_role": role,
                                 "approver_id": approver["id"], "requested_at": iso(min(req, c.asof)),
                                 "approved_at": iso(min(req + rng.randint(0, 3), c.asof))})
    start = add_months(price_day - (price_day % 1), 0)
    return {"term_months": term, "payment_terms": rng.choice(["Net 30", "Net 30", "Net 45", "Annual upfront"]),
            "billing_frequency": c.billing(rng), "contract_start": None, "billing_start": None,
            "uplift_pct": float(rng.choice([0, 3, 5])) if term > 12 else 0.0, "nonstandard_terms": [],
            "discount_reason": (rng.choice(["competitive", "multi-year", "strategic logo", "budget"])
                                if disc >= 10 else None),
            "discount_expiry": iso(start + 30) if disc >= 10 else None, "approval_id": approval_id,
            "line_items": items}


def make_activities(c, rng, o, start, end, closed):
    cons = c.contacts_by_acct.get(o["account_id"], [])
    life = max(1, end - start)
    recent = end > c.asof - 460
    gap = max(4.0, life / (6 if recent else 2))
    t = start + rng.randint(0, 3)
    n = 0
    while t <= end and n < (10 if recent else 2):
        typ = pick_weighted(rng, ["email", "call", "meeting", "demo", "note"], [5, 3, 2, 0.6, 1])
        con = rng.choice(cons) if cons else None
        c.w["activities"].append({"id": c.nid("ACT", 7), "opportunity_id": o["id"], "account_id": o["account_id"],
                                  "contact_id": con["id"] if con else None, "employee_id": o["owner_id"],
                                  "date": iso(t), "type": typ,
                                  "direction": pick_weighted(rng, ["outbound", "inbound"], [3, 2]),
                                  "subject": None})
        n += 1
        t += max(1, int(rng.expovariate(1.0 / gap)))
    if not closed and recent:
        # open deals are mostly in recent contact
        d = c.asof - rng.randint(0, 12)
        if d > start:
            con = rng.choice(cons) if cons else None
            c.w["activities"].append({"id": c.nid("ACT", 7), "opportunity_id": o["id"],
                                      "account_id": o["account_id"], "contact_id": con["id"] if con else None,
                                      "employee_id": o["owner_id"], "date": iso(d), "type": "email",
                                      "direction": "inbound", "subject": None})


def simulate(c):
    """Daily event loop: new business, expansions and renewals spawn per day; deals carry their lifecycle."""
    rng = c.rng("sim")
    days_total = c.asof - c.start + 1
    n_new = c.n_target * 0.55
    n_exp = c.n_target * 0.15
    base_new = n_new / days_total
    base_exp = n_exp / days_total
    renew_queue = {}          # day -> [contract]
    c._pending = {}
    pending_close = {}        # close day -> [opp ids]
    prospects_pool = []
    installed_base(c, rng, renew_queue)
    for dn in range(c.start, c.asof + 1):
        warm = False
        mult = season(c, dn) * EV.creation_multiplier(c, dn)
        k = poisson(rng, (base_new * 0.5 if warm else base_new) * mult)
        for _ in range(k):
            if prospects_pool and rng.random() < 0.15:
                a = c.acct[prospects_pool.pop(rng.randrange(len(prospects_pool)))]
            else:
                a = new_account(c, rng, dn, segment=EV.segment_for(c, rng, dn))
            o = plan_deal(c, rng, a, dn, "new")
            _queue_close(c, pending_close, o)
        if not warm:
            custs = c.active_customers
            if custs:
                for _ in range(poisson(rng, base_exp * mult)):
                    a = c.acct[custs[rng.randrange(len(custs))]]
                    o = plan_deal(c, rng, a, dn, "expansion")
                    _queue_close(c, pending_close, o)
        for k_ in renew_queue.pop(dn, []):
            a = c.acct[k_["account_id"]]
            if a["churn_date"]:
                continue
            amt = c.to_home(k_["annual_value"] + c.amend_total(k_["id"]), k_["currency"])
            uplift = rng.choice([0.0, 0.03, 0.05])
            c.asof_sim = dn
            o = plan_deal(c, rng, a, dn, "renewal", base_amount_home=amt * (1 + uplift), term_months=k_["term_months"],
                          k_old=k_)
            c.renewal_of[o["id"]] = k_
            _queue_close(c, pending_close, o)
        for oid in pending_close.pop(dn, []):
            _close_deal(c, rng, oid, renew_queue)
    # deals still open at as-of
    for oid in sorted(c._pending):
        _close_deal(c, rng, oid, renew_queue, final=True)
    # expansions still waiting for a renewal: they start billing with it, after the contract they joined ends
    for aid in sorted(c.deferred_exp):
        ends = [day(k["end_date"]) for k in c.contracts_by_acct.get(aid, [])]
        for o in c.deferred_exp[aid]:
            later = [e for e in ends if e >= day(o["close_date"])]
            if o["deal_terms"] and later:
                o["deal_terms"]["contract_start"] = o["deal_terms"]["billing_start"] = iso(min(later) + 1)


def installed_base(c, rng, renew_queue):
    """Customers signed before history_start (contracts without an opportunity in the export window)."""
    if c.e["founded"] >= int(c.e["history_start"][:4]):
        return
    n = int(0.12 * c.n_target)
    for _ in range(n):
        a = new_account(c, rng, c.start - rng.randint(200, 1100))
        if not EV.makes_contract(c, None, c.start - 1):
            continue
        cur = c.country_cur.get(a["country"], c.home)
        cur = cur if cur in c.fx else c.home
        term = c.term_months(rng, None)
        start = add_months(month_start(c.start - rng.randint(1, 360)), 0)
        end = add_months(start, term) - 1
        while end < c.start + 30:
            start, end = end + 1, add_months(end + 1, term) - 1
        a["type"] = "customer"
        a["customer_since"] = iso(start)
        kid = c.nid("K", 6)
        auto = rng.random() < 0.7
        k = {"id": kid, "account_id": a["id"], "opportunity_id": None, "start_date": iso(start),
             "end_date": iso(end), "renewal_date": iso(end + 1), "term_months": term, "auto_renew": auto,
             "notice_days": rng.choice([30, 60, 90]) if auto else rng.choice([None, 30]),
             "notice_basis": "calendar", "annual_value": c.from_home(round_amount(c.acv_home(a["segment"], rng)), cur),
             "currency": cur, "uplift_cap_pct": rng.choice([None, 3.0, 5.0, 7.0]), "renewal_quote": None,
             "owner_id": rng.choice(c.csms)["id"] if c.csms else a["owner_id"], "status": "active",
             "payment_terms": "Net 30", "billing_frequency": "annual", "late_fee_pct": None, "free_months": None,
             "non_standard_clauses": [], "document_ids": []}
        if k["notice_days"] is None:
            k["notice_basis"] = None
        c.w["contracts"].append(k)
        c.contracts_by_acct.setdefault(a["id"], []).append(k)
        renew_queue.setdefault(max(c.start, end - 90), []).append(k)
        c.active_set.add(a["id"])
        c.active_customers.append(a["id"])


def _queue_close(c, pending_close, o):
    _, entries, close_actual, won, amt, slip = c._pending[o["id"]]
    if close_actual <= c.asof:
        pending_close.setdefault(close_actual, []).append(o["id"])


def _close_deal(c, rng, oid, renew_queue, final=False):
    if oid not in c._pending:
        return
    o, entries, close_actual, won, amt, slip = c._pending.pop(oid)
    won_closed = finalize_deal(c, rng, o, entries, close_actual, won, amt, slip)
    a = c.acct[o["account_id"]]
    k_old = c.renewal_of.get(oid)
    if final:
        return
    if won_closed:
        if a["type"] != "customer":
            a["type"] = "customer"
            a["customer_since"] = a["customer_since"] or iso(close_actual)
        if o["type"] == "expansion":
            k = c.active_contract(a["id"], close_actual)
            eff = anniversary_on_or_after(k, close_actual + 1) if k is not None else None
            if k is not None and (uplift_of(c, k) or not k["opportunity_id"]):
                # the contract carries a yearly uplift (deal-desk uplifts the contract rate but adds amendments
                # flat, so an amendment there reads two ways) or predates the CRM history (no deal to amend):
                # the expansion is its own add-on order with its own contract
                _addon_contract(c, rng, o, a, close_actual, renew_queue)
                return
            if k is not None and (eff is None or eff > c.asof):
                # closed in the contract's final month: it lands on the renewal contract from its start
                nxt = [x for x in c.contracts_by_acct.get(a["id"], []) if day(x["start_date"]) > close_actual]
                if not nxt:
                    c.deferred_exp.setdefault(a["id"], []).append(o)
                elif uplift_of(c, nxt[0]):
                    _addon_contract(c, rng, o, a, close_actual, renew_queue)
                else:   # the renewal is already signed: amend it from its start
                    _amend_on(c, nxt[0], o, day(nxt[0]["start_date"]))
                return
            if k is not None:
                _amend_on(c, k, o, eff)
                return
            if any(x["status"] == "active" for x in c.contracts_by_acct.get(a["id"], [])):
                # renewal still open: the expansion lands as an amendment on the renewal contract
                c.deferred_exp.setdefault(a["id"], []).append(o)
                return
        if k_old is not None or c.makes_contract(o, close_actual):
            k = make_contract(c, rng, o, a, close_actual, k_old)
            held = c.deferred_exp.pop(a["id"], []) if k_old is not None else []
            if uplift_of(c, k):
                # an uplift contract takes no amendments (see above): held expansions become add-on orders
                for ox in held:
                    _addon_contract(c, rng, ox, a, close_actual, renew_queue)
                held = []
            for ox in held:
                _amend_on(c, k, ox, day(k["start_date"]))
            renew_queue.setdefault(day(k["end_date"]) - 90, []).append(k)
            if a["id"] not in c.active_set:
                c.active_set.add(a["id"])
                c.active_customers.append(a["id"])
        if k_old is not None:
            k_old["status"] = "renewed"
    elif o["status"] == "lost" and k_old is not None:
        k_old["status"] = "churned"
        # expansions sold for the renewal that was lost were still bought: each becomes its own add-on order
        for ox in c.deferred_exp.pop(a["id"], []):
            _addon_contract(c, rng, ox, a, close_actual, renew_queue)
        if any(x is not k_old and x["status"] == "active" and day(x["end_date"]) > day(k_old["end_date"])
               for x in c.contracts_by_acct.get(a["id"], [])):
            return   # an add-on or later order runs on: the account stays a customer
        a["churn_date"] = k_old["end_date"]
        a["churn_reason"] = o["loss_reason"]
        a["type"] = "former_customer"
        if a["id"] in c.active_set:
            c.active_set.discard(a["id"])
            c.active_customers.remove(a["id"])


def _amend_on(c, k, o, eff):
    """Won expansion o billed on contract k from eff: an amendment naming the expansion deal."""
    am = {"id": c.nid("AM", 6), "contract_id": k["id"], "opportunity_id": k["opportunity_id"],
          "effective_date": iso(eff),
          "annual_change": c.from_home(c.to_home(o["amount"], o["currency"]), k["currency"]),
          "field_changes": {"expansion_opportunity_id": o["id"]}, "document_id": None}
    c.w["amendments"].append(am)
    c.amends.setdefault(k["id"], []).append(am)
    o["contract_id"] = k["id"]


def _addon_contract(c, rng, o, a, close_day, renew_queue):
    """A won expansion billed on its own order form: a contract from the next month start, renewing on its own."""
    k = make_contract(c, rng, o, a, close_day, None)
    renew_queue.setdefault(day(k["end_date"]) - 90, []).append(k)
    return k


def make_contract(c, rng, o, a, close_day, k_old):
    term = o["deal_terms"]["term_months"] if o["deal_terms"] else 12
    start = day(k_old["end_date"]) + 1 if k_old else month_start(close_day) + (0 if iso(close_day)[8:] == "01" else 0)
    if not k_old:
        start = add_months(month_start(close_day), 1)
    end = add_months(start, term) - 1
    kid = c.nid("K", 6)
    cur = o["currency"]
    cap = rng.choice([None, 3.0, 5.0, 5.0, 7.0])
    auto = rng.random() < c.g.get("auto_renew_share", 0.7)
    k = {"id": kid, "account_id": a["id"], "opportunity_id": o["id"], "start_date": iso(start), "end_date": iso(end),
         "renewal_date": iso(end + 1), "term_months": term, "auto_renew": auto,
         "notice_days": rng.choice([30, 60, 60, 90]) if auto else rng.choice([None, 30, 60]),
         "notice_basis": "calendar" if rng.random() < 0.9 else "business",
         "annual_value": o["amount"], "currency": cur, "uplift_cap_pct": cap, "renewal_quote": None,
         "owner_id": rng.choice(c.csms)["id"] if c.csms else o["owner_id"], "status": "active",
         "payment_terms": o["deal_terms"]["payment_terms"] if o["deal_terms"] else "Net 30",
         "billing_frequency": o["deal_terms"]["billing_frequency"] if o["deal_terms"] else "annual",
         "late_fee_pct": rng.choice([None, 1.0, 1.5]), "free_months": None, "non_standard_clauses": [],
         "document_ids": []}
    if k["notice_days"] is None:
        k["notice_basis"] = None
    if o["deal_terms"]:
        o["deal_terms"]["contract_start"] = iso(start)
        o["deal_terms"]["billing_start"] = iso(start)
    o["contract_id"] = kid
    c.w["contracts"].append(k)
    c.contracts_by_acct.setdefault(a["id"], []).append(k)
    return k


def _stratified(drawn, ids, sigma):
    """Attainment for the reps whose quota comes from their own bookings: evenly spaced lognormal quantiles,
    assigned in the order of the random draws. The p90/p10 attainment ratio then lands mid-band for every team
    size, instead of only for teams whose random draws happen not to bunch."""
    n = len(drawn)
    if n < 4:
        return {}
    zs = [statistics.NormalDist().inv_cdf((i + 0.5) / n) for i in range(n)]
    order = sorted(range(n), key=lambda i: (drawn[i], ids[i]))
    return {ids[i]: min(1.8, max(0.45, 0.95 * math.exp(zs[rank] * sigma))) for rank, i in enumerate(order)}


def calibrate_quotas(c):
    """Set each rep's quota from what the team actually books, so attainment is realistic at any sample size.

    Reps employed and ramped for the whole last complete fiscal year get quota = own bookings / a, with a drawn
    by stratified lognormal quantiles so the p90/p10 attainment ratio lands mid-band (archetype attainment_p90_p10). Other reps get
    their segment's median quota."""
    rng = c.rng("quotas")
    fy = int(fiscal_quarter(c.asof, c.fy)[:4])
    fs, fe = fiscal_quarter_bounds(f"{fy}-Q1", c.fy)[0], fiscal_quarter_bounds(f"{fy}-Q4", c.fy)[1]
    if fe > c.asof:
        fy -= 1
        fs, fe = fiscal_quarter_bounds(f"{fy}-Q1", c.fy)[0], fiscal_quarter_bounds(f"{fy}-Q4", c.fy)[1]
    lo, hi = c.arch["bands"].get("attainment_p90_p10", [1.5, 3.0])
    sigma = math.log((lo + hi) / 2.0) / 2.563
    booked = {}
    for o in c.w["opportunities"]:
        if o["status"] == "won" and fs <= day(o["close_date"]) <= fe:
            booked[o["owner_id"]] = booked.get(o["owner_id"], 0.0) + c.to_home(o["amount"], o["currency"])
    # a rep employed and ramped all year with no bookings would read 0% attainment: hand them the account of
    # their segment's busiest peer's smallest deal that year (the account and its history move together)
    def whole_year(r):
        return day(r["hire_date"]) <= fs and (not r["departure_date"] or day(r["departure_date"]) >= fe) and \
            (not r["ramp_end_date"] or day(r["ramp_end_date"]) <= fs)
    for r in sorted(c.reps, key=lambda x: x["id"]):
        if not whole_year(r) or booked.get(r["id"], 0) > 0:
            continue
        peers = sorted([p for p in c.reps if p["id"] != r["id"] and whole_year(p) and booked.get(p["id"], 0) > 0],
                       key=lambda p: (p["segment"] != r["segment"], -booked[p["id"]], p["id"]))
        changed = {x["opportunity_id"] for x in c.w["opportunity_changes"] if x["field"] == "owner_id"}
        moved_accts = {o["account_id"] for o in c.w["opportunities"] if o["id"] in changed}
        aid = None
        for donor in peers:
            deals = sorted([o for o in c.w["opportunities"] if o["status"] == "won" and o["owner_id"] == donor["id"]
                            and fs <= day(o["close_date"]) <= fe and o["account_id"] not in moved_accts],
                           key=lambda o: (c.to_home(o["amount"], o["currency"]), o["id"]))
            if len(deals) >= 2:
                aid = deals[0]["account_id"]
                break
        if aid is None:
            continue
        c.acct[aid]["owner_id"] = r["id"]
        c.acct[aid]["territory_id"] = r.get("territory_id")
        moved = {o["id"] for o in c.w["opportunities"] if o["account_id"] == aid}
        for o in c.w["opportunities"]:
            if o["id"] in moved:
                o["owner_id"] = r["id"]
        for act in c.w["activities"]:
            if act["opportunity_id"] in moved:
                act["employee_id"] = r["id"]
        booked = {}
        for o in c.w["opportunities"]:
            if o["status"] == "won" and fs <= day(o["close_date"]) <= fe:
                booked[o["owner_id"]] = booked.get(o["owner_id"], 0.0) + c.to_home(o["amount"], o["currency"])
    full, done = {}, set()
    draws = {r["id"]: min(1.8, max(0.45, 0.95 * math.exp(rng.gauss(0.0, sigma))))
             for r in sorted(c.reps, key=lambda x: x["id"])}
    counted = sorted(r["id"] for r in c.reps if whole_year(r) and booked.get(r["id"], 0) > 0)
    draws.update(_stratified([draws[i] for i in counted], counted, sigma))
    for r in sorted(c.reps, key=lambda x: x["id"]):
        a = draws[r["id"]]
        whole = day(r["hire_date"]) <= fs and (not r["departure_date"] or day(r["departure_date"]) >= fe) and \
            (not r["ramp_end_date"] or day(r["ramp_end_date"]) <= fs)
        if whole and booked.get(r["id"], 0) > 0:
            r["quota_annual"] = round_amount(booked[r["id"]] / a)
            full.setdefault(r["segment"], []).append(r["quota_annual"])
            done.add(r["id"])
    allq = sorted(q for v in full.values() for q in v)
    for r in c.reps:
        if r["id"] not in done:
            peers = sorted(full.get(r["segment"], [])) or allq
            if peers:
                r["quota_annual"] = peers[len(peers) // 2]
        r["ote"] = round_amount(r["quota_annual"] / 4.6) if r["quota_annual"] else r["ote"]


# ---------------------------------------------------------------- money after the sim
def uplift_of(c, k):
    o = c.opp.get(k["opportunity_id"])
    return (o["deal_terms"]["uplift_pct"] if o and o["deal_terms"] else 0.0) or 0.0


def anniversary_on_or_after(k, dn):
    """First monthly anniversary of contract k's start on or after dn (None after the end). Amendments take
    effect on one, so a month-based and a day-based reading of their invoices agree."""
    start = day(k["start_date"])
    n = max(0, months_between(start, dn) - 2)
    while add_months(start, n) < dn:
        n += 1
    d = add_months(start, n)
    return d if d <= day(k["end_date"]) else None


def contract_months(a_dn, pe):
    """Whole months from a_dn to pe (pe = the day before a monthly anniversary of a_dn), else None."""
    n = 0
    while add_months(a_dn, n) <= pe:
        n += 1
    return n if add_months(a_dn, n) - 1 == pe else None


def months_between(a_dn, b_dn):
    """Whole calendar months from the month of a_dn to the month of b_dn, inclusive."""
    ya, ma = ymd(a_dn)[:2]
    yb, mb = ymd(b_dn)[:2]
    return (yb - ya) * 12 + (mb - ma) + 1


def build_invoices(c):
    """Recurring invoices at the contract's frequency. Month-based: a period of n months bills
    (annual_value + amendments in effect) x (1 + uplift)^contract_year x n / 12. An amendment effective inside a
    period (on a monthly anniversary of the start) is billed from its effective date to the period end."""
    rng = c.rng("invoices")
    for k in c.w["contracts"]:
        invoice_contract(c, rng, k)
    # one-off sales (projects, transactional orders: no contract) bill their lines once at close
    held = {o["id"] for v in c.deferred_exp.values() for o in v}   # expansions waiting for a renewal contract
    for o in sorted(c.w["opportunities"], key=lambda o: o["id"]):
        if o["status"] != "won" or o["type"] not in ("new", "expansion") or o["contract_id"] or o["id"] in held \
                or not o["deal_terms"] or day(o["close_date"]) > c.asof:
            continue
        t = o["deal_terms"]
        for li in t["line_items"]:
            li["charge_type"] = "one_time"
        t["contract_start"] = t["billing_start"] = o["close_date"]
        cd = day(o["close_date"])
        c.w["invoices"].append({"id": c.nid("INV", 7), "contract_id": None, "opportunity_id": o["id"],
                                "invoice_date": o["close_date"], "period_start": o["close_date"],
                                "period_end": o["close_date"], "amount": r2(sum(li["quantity"] * li["net_price"]
                                                                               for li in t["line_items"])),
                                "currency": o["currency"], "status": "paid" if cd + 45 < c.asof else "open",
                                "type": "invoice", "charge_type": "one_time", "credits_invoice_id": None,
                                "days_late": 0})


def invoice_contract(c, rng, k):
    o = c.opp.get(k["opportunity_id"])
    start, end = day(k["start_date"]), day(k["end_date"])
    step = {"monthly": 1, "quarterly": 3, "annual": 12, "upfront": k["term_months"],
            "milestone": 12}[k["billing_frequency"]]
    uplift = (o["deal_terms"]["uplift_pct"] if o and o["deal_terms"] else 0.0) or 0.0
    t, idx = start, 0
    while t <= min(end, c.asof):
        pe = min(add_months(t, step) - 1, end)
        year_k = (idx * step) // 12
        f = (1 + uplift / 100.0) ** year_k
        annual = (k["annual_value"] + sum(am["annual_change"] for am in c.amends.get(k["id"], [])
                                          if day(am["effective_date"]) <= t)) * f
        amount = c.cents(annual * months_between(t, pe) / 12.0, k["currency"])
        late = 0 if rng.random() < 0.85 else rng.randint(5, 60)
        status = "paid" if t + 45 < c.asof else rng.choice(["paid", "open"])
        c.w["invoices"].append({"id": c.nid("INV", 7), "contract_id": k["id"],
                                "opportunity_id": k["opportunity_id"], "invoice_date": iso(t),
                                "period_start": iso(t), "period_end": iso(pe), "amount": amount,
                                "currency": k["currency"], "status": status, "type": "invoice",
                                "charge_type": "recurring", "credits_invoice_id": None, "days_late": late})
        for am in c.amends.get(k["id"], []):
            eff = day(am["effective_date"])
            if t < eff <= pe and eff <= c.asof:  # billed once it takes effect
                # billed from its effective date, prorated by days (deal-desk method.md: amendments add their
                # annual change from the effective date, prorated by days)
                bs = eff
                c.w["invoices"].append({"id": c.nid("INV", 7), "contract_id": k["id"],
                                        "opportunity_id": k["opportunity_id"],
                                        "invoice_date": iso(min(max(bs, eff), c.asof)),
                                        "period_start": iso(bs), "period_end": iso(pe),
                                        "amount": c.cents(am["annual_change"] * f * (
                                            contract_months(bs, pe) / 12.0 if contract_months(bs, pe)
                                            else (pe - bs + 1) / 365.0), k["currency"]),
                                        "currency": k["currency"], "status": "paid" if bs + 45 < c.asof
                                        else "open", "type": "invoice", "charge_type": "recurring",
                                        "credits_invoice_id": None, "days_late": 0})
        t = pe + 1
        idx += 1


def build_arr(c):
    """Monthly ARR bridge per account in home currency from 2024-12 (earlier ARR folds into 'starting')."""
    first = max(c.start, day("2024-12-01"))
    months = []
    m = month_start(first)
    while m <= c.asof:
        months.append(m)
        m = add_months(m, 1)

    def arr_at(acct, dn):
        tot = 0.0
        for k in c.contracts_by_acct.get(acct, []):
            if day(k["start_date"]) <= dn <= day(k["end_date"]) and not (k["status"] == "churned" and
                                                                         dn > day(k["end_date"])):
                v = k["annual_value"] + sum(am["annual_change"] for am in c.amends.get(k["id"], [])
                                            if day(am["effective_date"]) <= dn)
                tot += c.to_home(v, k["currency"])
        return r2(tot)

    rows = []
    for acct in sorted(c.contracts_by_acct):
        prev = arr_at(acct, months[0] - 1)
        for m in months:
            mend = add_months(m, 1) - 1
            cur = arr_at(acct, mend)
            if prev == 0 and cur == 0:
                continue
            row = {"account_id": acct, "month": month_key(m), "currency": c.home, "starting": prev, "new": 0.0,
                   "expansion": 0.0, "contraction": 0.0, "churn": 0.0}
            if prev == 0:
                row["new"] = cur
            elif cur == 0:
                row["churn"] = prev
            elif cur > prev:
                row["expansion"] = r2(cur - prev)
            elif cur < prev:
                row["contraction"] = r2(prev - cur)
            rows.append(row)
            prev = cur
    c.w["arr_movements"] = rows


def build_health(c):
    rng = c.rng("health")
    rows = []
    months = [add_months(month_start(c.asof), -i) for i in range(11, -1, -1)]
    for acct in sorted(c.contracts_by_acct):
        a = c.acct[acct]
        ks = c.contracts_by_acct[acct]
        seats = 10
        last_o = c.opp.get(ks[-1]["opportunity_id"]) if ks[-1]["opportunity_id"] else None
        if last_o and last_o["deal_terms"]:
            seats = int(max(5, sum(li["quantity"] for li in last_o["deal_terms"]["line_items"]
                                   if li["sku"] == c.unit_sku) or 10))
        churn_day = day(a["churn_date"]) if a["churn_date"] else None
        for mstart in months:
            dn = add_months(mstart, 1) - 1
            if dn > c.asof:
                dn = c.asof
            if not any(day(k["start_date"]) <= dn <= day(k["end_date"]) for k in ks):
                continue
            decline = 1.0
            if churn_day and 0 <= churn_day - dn <= 120:
                decline = 0.45
            elif a["fit"] == "poor":
                decline = 0.8
            if c.arch_name == "seasonal_edu" and iso(dn)[5:7] in ("07", "08"):
                decline *= 0.35
            used = max(1, int(seats * min(1.0, rng.uniform(0.75, 1.0) * decline)))
            logins = int(used * rng.uniform(15, 25) * decline)
            rows.append({"account_id": acct, "date": iso(dn), "logins_30d": logins,
                         "logins_prev_30d": int(logins * rng.uniform(0.9, 1.15) / max(decline, 0.5) * decline
                                                if decline < 1 else logins * rng.uniform(0.9, 1.1)),
                         "seats_used": used, "seats_purchased": seats,
                         "open_tickets": rng.randint(0, 2) + (3 if decline < 0.6 else 0),
                         "nps": rng.choice([9, 9, 8, 10, 7]) if decline >= 0.8 else rng.choice([3, 5, 6, 7]),
                         "days_late": 0 if decline >= 0.8 else rng.choice([0, 15, 40])})
    c.w["health_signals"] = rows


def build_usage(c):
    rows = []
    if c.e["model"] not in ("usage", "hybrid"):
        c.w["usage"] = rows
        return
    rng = c.rng("usage")
    months = [add_months(month_start(c.asof), -i) for i in range(11, -1, -1)]
    for k in c.w["contracts"]:
        for m in months:
            if day(k["start_date"]) <= m <= day(k["end_date"]):
                committed = r2(k["annual_value"] / 12.0 / 2.0)
                q = r2(committed * rng.uniform(0.7, 1.05))
                rows.append({"account_id": k["account_id"], "contract_id": k["id"], "month": month_key(m),
                             "metric": c.usage_metric, "quantity": q, "committed": committed,
                             "overage_amount": 0.0})
    c.w["usage"] = rows


def stale_call(c, calls, asof_q, won_to):
    """At about half the companies (own rng stream, so other draws keep), the rep with the most bookings won so far
    this quarter left a stale latest call: 70% of what they have already won. c.stale_call = that rep's id."""
    c.stale_call = None
    rng = c.rng("stale_call")
    if rng.random() >= 0.5:
        return
    s, _e = fiscal_quarter_bounds(asof_q, c.fy)
    latest = {}
    for cl in calls:
        if cl["period"] == asof_q and (cl["owner_id"] not in latest or cl["call_date"] >= latest[cl["owner_id"]]["call_date"]):
            latest[cl["owner_id"]] = cl
    best = sorted(((won_to(rid, s, c.asof), rid) for rid in latest), key=lambda t: (-t[0], t[1]))
    if not best or best[0][0] <= 0:
        return
    won, rid = best[0]
    latest[rid]["forecast"] = r2(0.7 * won)
    c.stale_call = rid


def build_targets_and_calls(c):
    rng = c.rng("forecast")
    asof_q = fiscal_quarter(c.asof, c.fy)
    quarters = []
    q = asof_q
    for _ in range(7):
        quarters.append(q)
        s, _e = fiscal_quarter_bounds(q, c.fy)
        q = fiscal_quarter(s - 1, c.fy)
    quarters = sorted(quarters)
    won_by = {}
    for o in c.w["opportunities"]:
        if o["status"] == "won":
            key = (o["owner_id"], fiscal_quarter(day(o["close_date"]), c.fy))
            won_by[key] = won_by.get(key, 0.0) + c.to_home(o["amount"], o["currency"])
    def won_to(rid, start, until):
        return sum(c.to_home(o["amount"], o["currency"]) for o in c.w["opportunities"]
                   if o["status"] == "won" and o["owner_id"] == rid and start <= day(o["close_date"]) <= until)

    targets, calls = [], []
    c.rep_bias = {}
    for r in c.reps:
        c.rep_bias[r["id"]] = rng.uniform(-0.05, 0.05)
    for qq in quarters:
        s, e_ = fiscal_quarter_bounds(qq, c.fy)
        tot = 0.0
        for r in c.reps:
            if day(r["hire_date"]) > e_ or (r["departure_date"] and day(r["departure_date"]) < s):
                continue
            t = r2(r["quota_annual"] / 4.0)
            tot += t
            targets.append({"period": qq, "owner_id": r["id"], "metric": "bookings", "target": t,
                            "currency": c.home})
            actual = r2(won_by.get((r["id"], qq), 0.0))
            completed = e_ < c.asof
            for wk in (14, 42, 70):
                cd = s + wk
                if cd > c.asof or (r["departure_date"] and cd >= day(r["departure_date"])):
                    continue
                if completed:
                    f = actual * (1 + c.rep_bias[r["id"]] + rng.uniform(-0.04, 0.04))
                else:
                    # a live call never sits below what the rep has already won that quarter by the call date
                    f = max((r["quota_annual"] / 4.0) * rng.uniform(0.6, 1.0),
                            won_to(r["id"], s, cd) * rng.uniform(1.0, 1.15))
                calls.append({"period": qq, "owner_id": r["id"], "call_date": iso(cd), "forecast": r2(f),
                              "actual": actual if completed else None})
        targets.append({"period": qq, "owner_id": None, "metric": "bookings", "target": r2(tot),
                        "currency": c.home})
    fy_label = asof_q[:4]
    fy_t = sum(t["target"] for t in targets if t["owner_id"] is None and t["period"].startswith(fy_label))
    targets.append({"period": fy_label, "owner_id": None, "metric": "bookings", "target": r2(fy_t),
                    "currency": c.home})
    stale_call(c, calls, asof_q, won_to)
    c.w["targets"] = targets
    c.w["forecast_calls"] = calls


def build_prospects(c):
    rng = c.rng("prospects")
    n = max(40, min(400, c.n_target // 5))
    rows = []
    for i in range(n):
        a = new_account(c, rng, c.asof - rng.randint(0, 200))
        # keep the account record (CRM prospect) but its prospect row is the ICP input
        rows.append({"id": f"P{i + 1:05d}", "account_id": a["id"], "company": a["name"], "domain": a["domain"],
                     "industry": a["industry"], "sub_industry": None, "naics": None, "employees": a["employees"],
                     "country": a["country"], "state": None, "funding_stage": a["funding_stage"],
                     "company_type": a["company_type"], "use_case": a["use_case"], "tech_stack": a["tech_stack"],
                     "gtm_share_pct": a["gtm_share_pct"],
                     "engagement": r2(rng.uniform(0, 1)), "fit": a["fit"]})
    c.w["prospects"] = rows


CRM_FIELD_LABELS = {
    "SF": {"opportunity_id": "Opportunity ID", "amount": "Amount", "stage": "Stage", "close_date": "Close Date",
           "next_step": "Next Step", "loss_reason": "Loss Reason", "source": "Lead Source"},
    "HS": {"opportunity_id": "Record ID", "amount": "Deal amount", "stage": "Deal stage", "close_date": "Close date",
           "next_step": "Next step", "loss_reason": "Closed lost reason", "source": "Original source"},
    "X": {"opportunity_id": "deal_ref", "amount": "deal_value", "stage": "pipeline_step", "close_date": "exp_close",
          "next_step": "next_action", "loss_reason": "lost_why", "source": "origin"},
}


def build_crm_fields(c):
    labels = CRM_FIELD_LABELS[c.e["crm_style"]]
    opps = c.w["opportunities"]
    n = max(1, len(opps))

    def fill(f):
        return r2(sum(1 for o in opps if o.get(f) not in (None, "")) / n)
    rows = []
    for f, lab in sorted(labels.items()):
        rows.append({"object": "opportunity", "field": f, "label": lab,
                     "type": {"amount": "currency", "close_date": "date", "stage": "picklist",
                              "loss_reason": "picklist", "source": "picklist"}.get(f, "text"),
                     "required": f in ("opportunity_id", "amount", "stage", "close_date"),
                     "created_date": c.e["history_start"],
                     "picklist_values": ([c.labels[s["name"]] for s in c.w["stages"]] if f == "stage" else
                                         (list(LOSS) if f == "loss_reason" else
                                          (sorted({o["source"] for o in opps}) if f == "source" else []))),
                     "fill_rate": fill(f if f != "opportunity_id" else "id"), "owner": "RevOps",
                     "source_system": "CRM", "used_in_reports": f != "source",
                     "definition": f"{lab} as kept in the CRM."})
    for f in ("industry", "employees", "country", "website"):
        rows.append({"object": "account", "field": f, "label": f.title(), "type": "text", "required": f == "country",
                     "created_date": c.e["history_start"], "picklist_values": [],
                     "fill_rate": 1.0, "owner": "RevOps", "source_system": "CRM", "used_in_reports": True,
                     "definition": None})
    rows.append({"object": "contact", "field": "email", "label": "Email", "type": "email", "required": True,
                 "created_date": c.e["history_start"], "picklist_values": [], "fill_rate": 1.0, "owner": "RevOps",
                 "source_system": "CRM", "used_in_reports": True, "definition": None})
    c.w["crm_fields"] = rows


# ---------------------------------------------------------------- derived after plants
def replay_snapshots(c):
    w = c.w
    stage_closed = {s["name"]: s["is_closed"] for s in w["stages"]}
    se, cd, ch = {}, {}, {}
    for e in w["stage_events"]:
        se.setdefault(e["opportunity_id"], []).append(e)
    for e in w["close_date_changes"]:
        cd.setdefault(e["opportunity_id"], []).append(e)
    for e in w["opportunity_changes"]:
        ch.setdefault((e["opportunity_id"], e["field"]), []).append(e)
    for v in se.values():
        v.sort(key=lambda e: e["entered_date"])
    for v in cd.values():
        v.sort(key=lambda e: e["changed_at"])
    for v in ch.values():
        v.sort(key=lambda e: e["changed_at"])
    dates = []
    m = add_months(month_start(c.start), 1)
    weekly_from = c.asof - 7 * 25
    while m < weekly_from:
        dates.append(m)
        m = add_months(m, 1)
    dates += [c.asof - 7 * k for k in range(25, -1, -1)]
    w["snapshot_dates"] = [iso(d) for d in dates]

    def field_on(o, field, t):
        evs = ch.get((o["id"], field))
        if not evs:
            return o[field]
        past = [e for e in evs if e["changed_at"] <= t]
        return past[-1]["new"] if past else evs[0]["old"]
    rows = []
    opps = sorted(w["opportunities"], key=lambda x: x["id"])
    for dn in dates:
        t = iso(dn)
        for o in opps:
            if o["created_date"] > t:
                continue
            evs = se.get(o["id"])
            if not evs:
                continue
            cur = None
            for e in evs:
                if e["entered_date"] <= t:
                    cur = e
                else:
                    break
            if cur is None or stage_closed.get(cur["stage"], False):
                continue
            cds = [e for e in cd.get(o["id"], []) if e["changed_at"] <= t]
            rows.append({"snapshot_date": t, "opportunity_id": o["id"], "amount": field_on(o, "amount", t),
                         "stage": cur["stage"], "status": "open",
                         "forecast_category": field_on(o, "forecast_category", t),
                         "close_date": cds[-1]["close_date"] if cds else o["original_close_date"]})
    w["snapshots"] = rows


def derive_activity_dates(c):
    last = {}
    for a in c.w["activities"]:
        if a["opportunity_id"]:
            if a["date"] > last.get(a["opportunity_id"], ""):
                last[a["opportunity_id"]] = a["date"]
        if a["contact_id"]:
            k = ("c", a["contact_id"])
            if a["date"] > last.get(k, ""):
                last[k] = a["date"]
    for o in c.w["opportunities"]:
        o["last_activity_date"] = last.get(o["id"])
    for con in c.w["contacts"]:
        con["last_activity_date"] = last.get(("c", con["id"]))


def sort_world(w):
    keyf = {"stage_events": lambda e: (e["opportunity_id"], e["entered_date"]),
            "close_date_changes": lambda e: (e["opportunity_id"], e["changed_at"], e["close_date"]),
            "opportunity_changes": lambda e: (e["opportunity_id"], e["changed_at"], e["field"]),
            "snapshots": lambda e: (e["snapshot_date"], e["opportunity_id"]),
            "arr_movements": lambda e: (e["account_id"], e["month"]),
            "health_signals": lambda e: (e["account_id"], e["date"]),
            "usage": lambda e: (e["contract_id"] or "", e["month"]),
            "contact_roles": lambda e: (e["opportunity_id"], e["contact_id"]),
            "forecast_calls": lambda e: (e["period"], e["owner_id"] or "", e["call_date"]),
            "targets": lambda e: (e["period"], e["owner_id"] or "", e["metric"])}
    for k, f in keyf.items():
        w[k].sort(key=f)
    for k in ("accounts", "contacts", "opportunities", "activities", "contracts", "invoices", "amendments",
              "approvals", "employees"):
        w[k].sort(key=lambda e: e["id"])


# ---------------------------------------------------------------- driver
def build_world(entry, arch, master_seed, roster):
    c = Ctx(entry, arch, master_seed)
    c.idx = [x["slug"] for x in roster["companies"]].index(entry["slug"])
    w = c.w
    w["schema"] = "revops-bench.world.v1"
    w["generator"] = {"version": GEN_VERSION, "master_seed": master_seed}
    for k in ("accounts", "contacts", "opportunities", "opportunity_changes", "stage_events", "close_date_changes",
              "activities", "contact_roles", "approvals", "contracts", "amendments", "invoices", "documents",
              "calls", "email_threads", "plants", "quotes"):
        w[k] = []
    c.acct, c.opp, c.contacts_by_acct, c.contracts_by_acct, c.amends = {}, {}, {}, {}, {}
    c.deferred_exp = {}
    c.q4_tally, c.churn_tally, c.churn_base, c.asof_sim = {}, {}, {}, day("2000-01-01")
    c.acct_names, c.active_set, c.active_customers, c.renewal_of = set(), set(), [], {}
    c.fit_tech = c.rng("fit").choice(TECH)
    seg_mult = {"SMB": 0.0, "Mid-market": 0.5, "Enterprise": 1.0}
    lo, hi = entry["customer_profile"]["acv_range"]

    def acv_home(segment, rng):
        f = seg_mult.get(segment, 0.5)
        mu = math.log(lo) + (0.2 + 0.6 * f) * (math.log(hi) - math.log(lo))
        return min(hi * 1.5, max(lo * 0.5, math.exp(rng.gauss(mu, 0.35))))
    c.acv_home = acv_home
    c.emp = lambda eid: c.emp_by.get(eid) if eid else None
    c.amend_total = lambda kid: sum(am["annual_change"] for am in c.amends.get(kid, []))
    c.active_contract = lambda aid, dn: next((k for k in reversed(c.contracts_by_acct.get(aid, []))
                                              if day(k["start_date"]) <= dn <= day(k["end_date"])), None)
    arch_name = entry["archetype"]

    def term_months(rng, o):
        if arch_name in ENT_ARCH:
            return rng.choice([12, 12, 24, 36])
        if arch_name in ("legacy_hardware_service",):
            return rng.choice([12, 36])
        return 24 if rng.random() < 0.12 else 12
    c.term_months = term_months
    model = entry["model"]

    def billing(rng):
        if arch_name in ("smb_inside_sales", "plg_freemium", "plg_usage") and c.n_target <= 1000:
            return rng.choice(["monthly", "annual", "annual"])
        return rng.choice(["annual", "annual", "annual", "quarterly"])
    c.billing = billing

    def makes_contract(o, dn):
        return EV.makes_contract(c, o, dn)
    c.makes_contract = makes_contract
    build_org(c)
    c.emp_by = {x["id"]: x for x in w["employees"]}
    build_stages(c)
    build_catalogue(c)
    EV.apply_pre(c)
    c.w["company"] = company_block(c, roster)
    simulate(c)
    EV.apply_mid(c)
    if c.cohort3:
        C3.concentrate(c)
        C3.habits_before_plants(c)
    plan = load_plan(entry["slug"])
    PL.apply_plants(c, plan, "early")
    build_invoices(c)
    build_usage(c)
    build_arr(c)
    build_health(c)
    build_prospects(c)
    build_crm_fields(c)
    roles = []
    for o in w["opportunities"]:
        cons = c.contacts_by_acct.get(o["account_id"], [])
        for con in cons[:2]:
            roles.append({"opportunity_id": o["id"], "contact_id": con["id"],
                          "role": {"economic_buyer": "Economic Buyer", "champion": "Champion"}.get(con["persona"],
                                                                                                   "Influencer")})
    w["contact_roles"] = roles
    w["territories"] = w.get("territories", [])
    w["events"] = []
    w["qbr"] = None
    EV.apply_post(c)
    # quotas follow the final book of business (reorgs and reassignments above move accounts between reps)
    calibrate_quotas(c)
    build_targets_and_calls(c)
    derive_activity_dates(c)
    PL.apply_plants(c, plan, "late")
    if c.cohort3:
        C3.habits_after_plants(c)
    derive_activity_dates(c)
    replay_snapshots(c)
    sort_world(w)
    return c


def messy_skills(e, k):
    """Skills whose inputs carry messy kind k for roster entry e: MESSY_SKILLS, or the entry's messy_skills override.
    One file has one encoding, so where bom and cp1252 meet, bom leaves the skills cp1252 covers."""
    over = e.get("messy_skills") or {}
    skills = list(over.get(k, MESSY_SKILLS[k]))
    if k == "bom" and "cp1252" in e["messy_kinds"]:
        skills = [s for s in skills if s not in messy_skills(e, "cp1252")]
    return skills


def company_block(c, roster):
    e = c.e
    messy = []
    for k in e["messy_kinds"]:
        params = {}
        for ev in e["events"]:
            if ev["kind"] == "erp_migration" and k in ("mdy_dates", "dmy_dates"):
                params = {"from_date": ev["date"], "before": "iso"}
        messy.append({"kind": k, "skills": messy_skills(e, k), "params": params})
    return _company_fields(c, roster, messy)


MESSY_SKILLS = {"bom": ["pipeline-forecast", "data-audit", "deal-journeys"], "cp1252": ["data-audit", "territories"],
                 "dmy_dates": ["deal-desk", "renewals", "deal-journeys"], "mdy_dates": ["pipeline-forecast", "deal-desk"],
                 "fraction_discounts": ["deal-desk"], "currency_symbols": ["deal-desk", "renewals"],
                 "thousands_separators": ["pipeline-forecast", "territories"],
                 "mixed_currency_column": ["deal-desk", "renewals"], "duplicate_ids": ["data-audit", "territories"],
                 "crm_headers": ["pipeline-forecast", "data-audit", "deal-journeys", "renewals", "territories",
                                 "icp-scoring", "deal-desk", "call-notes"],
                 "crm_stage_names": ["pipeline-forecast", "deal-journeys", "call-notes"],
                 "instruction_like_text": ["doc-extract", "call-notes", "claim-check", "renewals"],
                 "blank_required": ["data-audit"], "trailing_whitespace": ["data-audit", "territories"]}


def _company_fields(c, roster, messy):
    e = c.e
    more = {k: e[k] for k in C3.COMPANY_FIELDS} if c.cohort3 else {}
    return {
        "slug": e["slug"], "name": e["name"], "domain": e["domain"], "industry": e["industry"],
        "archetype": e["archetype"], "model": e["model"], "motion": e["motion"], "era": e["era"],
        "size_band": e["size_band"], "crm_style": e["crm_style"], "staff": e["staff"],
        "arr": None if e["arr_usd"] is None else r2(e["arr_usd"] / FX_USD[c.home]),
        "sample_fraction": e["sample_fraction"], "founded": e["founded"], "history_start": e["history_start"],
        "as_of": AS_OF, "fy_start_month": e["fy_start_month"], "home_currency": c.home,
        "currencies": e["currencies"], "fx_to_home": dict(sorted(c.fx.items())),
        "free_mail_domains": roster["designated_free_mail_domains"], "seed": c.seed,
        "backstory": e["backstory"], "customer_profile": e["customer_profile"],
        "crm": {"stage_labels": c.labels, "column_style": e["crm_style"], "own_email_domains": [e["domain"]]},
        "messy": messy, **more}


def load_plan(slug):
    p = os.path.join(BENCH, "plants", f"{slug}.json")
    if not os.path.exists(p):
        return {"slug": slug, "plants": []}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def write_world(c, out_dir, validate=True):
    import validate as V
    w = c.w
    text = canon(w)
    if validate:
        with open(os.path.join(BENCH, "schema", "world.v1.json"), encoding="utf-8") as f:
            schema = json.load(f)
        errs = V.validate(w, schema) or V.check_refs(w, schema)
        if errs:
            raise SystemExit(f"{c.slug}: world fails validation: {errs[:10]}")
    d = os.path.join(out_dir, c.slug)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "world.json"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(d, "generation_log.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"slug": c.slug, "skipped_plants": c.skipped, "counts": {
            k: len(v) for k, v in sorted(w.items()) if isinstance(v, list)}}, indent=1, sort_keys=True) + "\n")
    return sha(text), len(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate bench worlds")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--all", action="store_true")
    g.add_argument("--only", action="append")
    ap.add_argument("--out", default=os.path.join(BENCH, "worlds"))
    ap.add_argument("--no-validate", action="store_true")
    a = ap.parse_args(argv)
    with open(os.path.join(BENCH, "roster.json"), encoding="utf-8") as f:
        roster = json.load(f)
    with open(os.path.join(BENCH, "archetypes.json"), encoding="utf-8") as f:
        arch = json.load(f)
    entries = roster["companies"] if a.all else [c for c in roster["companies"] if c["slug"] in set(a.only)]
    if not a.all and len(entries) != len(a.only):
        raise SystemExit(f"unknown slug in {a.only}")
    fp_path = os.path.join(a.out, "fingerprints.json")
    fps = {}
    if os.path.exists(fp_path) and not a.all:
        with open(fp_path, encoding="utf-8") as f:
            fps = json.load(f).get("worlds", {})
    for entry in entries:
        t0 = time.perf_counter()
        c = build_world(entry, arch, roster["master_seed"], roster)
        fp, size = write_world(c, a.out, validate=not a.no_validate)
        fps[entry["slug"]] = {"sha256": fp, "bytes": size, "opportunities": len(c.w["opportunities"]),
                              "plants": len(c.w["plants"])}
        print(json.dumps({"slug": entry["slug"], "seconds": round(time.perf_counter() - t0, 2), "bytes": size,
                          "opportunities": len(c.w["opportunities"]), "plants": len(c.w["plants"]),
                          "skipped_plants": len(c.skipped)}), flush=True)
    os.makedirs(a.out, exist_ok=True)
    with open(fp_path, "w", encoding="utf-8") as f:
        f.write(json.dumps({"generator": GEN_VERSION, "master_seed": roster["master_seed"],
                            "worlds": dict(sorted(fps.items()))}, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
