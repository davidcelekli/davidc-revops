"""Eval data and answer keys for revops-lead-lifecycle (called by make_eval_data.py).

Writes evals/<company>/lead-lifecycle/ (leads, owners, accounts, owner_history, meetings, routing_rules.json,
config.json) and the expected tables, then registers what the skill should find. Leads come from the world's
prospects (net-new) and accounts (owned); SDRs, CSMs, queues and the lead records are drawn from this module's
own random stream. Every expected value is worked out below from the skill's references/method.md, over the whole
written file, by an oracle that re-reads the rows as written. The world is read, never changed.
"""

import datetime as dt
import json
import math
import os
import random

SKILL = "revops-lead-lifecycle"
DIR = "lead-lifecycle"

T = dt.datetime
AS_OF_T = T(2026, 11, 30, 0, 0)          # --as-of 2026-11-30 is midnight at the start of that day (UTC config)
MONTHS = [(2026, 9), (2026, 10), (2026, 11)]
LAST_DAY = dt.date(2026, 11, 27)         # pool leads stop on the last Friday before the as-of date
SLA_ASSIGN_HR, SLA_TOUCH = 5, {"Hand-raiser": 60, "MQL": 120}
ACCEPT_H, DISP_DAYS, HANDOFF_BM = 24, 10, 8 * 60
BAND, MIN_EXP, RAMP_DAYS = (0.8, 1.25), 5, 3 * 30.4375
HR_SOURCES = ["Demo request", "Contact sales", "Pricing request"]
MQL_SOURCES = ["Webinar", "Paid search", "Ebook", "Event", "Partner referral"]
LEAD_COLS = ["lead_id", "email", "company", "domain", "account_id", "region", "created_at", "mql_at", "hand_raise",
             "tier", "source", "sourced_by", "intent", "lifecycle_stage", "lead_status", "owner", "assigned_at",
             "routing_rule", "first_touch_at", "first_touch_type", "accepted_at", "rejected_at", "reject_reason",
             "sql_at", "sqo_at", "disposition", "disposition_at", "disposition_reason", "return_date",
             "requalified_at", "notes"]
OPEN_TEXT = "Open (no touch yet; inside the SLA)"
NO_ACCOUNT = "no account with this domain"
PERSONAL = "personal email domain: send to review, not matched by name"
# the config's personal_domains; the oracle matches against this same list
PERSONAL_DOMAINS = ["gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "yahoo.com", "icloud.com",
                    "me.com", "aol.com", "proton.me", "protonmail.com", "gmx.com", "mail.com"]
QUEUE, INTEG = "Inbound queue", "Integration user"

# Per company: SDR teams (name, region, size), pool leads per team and month by tier, and the plants.
PLAN = {
    "quillmesh": {"teams": [("SDR Americas", "Americas", 4), ("SDR EMEA", "EMEA", 4)], "hr": 22, "mql": 26,
                  "holidays": [], "plg": True, "tier_skew": ("SDR Americas", (2026, 10)), "shadowed": True,
                  "slow_touch": 4, "touch61": 1, "weekend_breach": 2, "slow_assign": 1, "auto_touch": 1,
                  "unassigned": {"queue": 2}, "owned": {"ok": 4, "to_sdr": 1, "to_ae": 0}, "personal": 1,
                  "no_decision": 2, "reject_noreason": 1, "no_outcome": 1, "late_outcome": 0, "exit_noreason": 1,
                  "nurture_noreason": 0, "reassign_pairs": 2, "reassign_noreason": 1, "meetings": 14},
    "tallowfin": {"teams": [("SDR North America", "North America", 4), ("SDR Europe", "Europe", 4)], "hr": 20,
                  "mql": 28, "holidays": ["2026-11-26"], "leave": ("SDR North America", 1, "2026-10-12", "2026-10-16"),
                  "slow_touch": 2, "touch61": 0, "weekend_breach": 1, "slow_assign": 1, "auto_touch": 0,
                  "holiday_decoy": True, "departed": {"open": 2, "closed": 3},
                  "owned": {"ok": 6, "to_sdr": 3, "to_ae": 1, "expansion_ok": 1, "expansion_to_ae": 1},
                  "no_decision": 2, "reject_noreason": 1, "no_outcome": 1, "late_outcome": 1, "exit_noreason": 1,
                  "nurture_noreason": 1, "reassign_pairs": 2, "reassign_noreason": 0, "meetings": 22,
                  "ae_rejects": True},
    "corvaneth": {"teams": [("SDR US", "US", 4), ("SDR Europe", "Europe", 4)], "hr": 18, "mql": 30,
                  "holidays": ["2026-11-26"], "reject_rate": {(2026, 9): 0.15, (2026, 10): 0.45, (2026, 11): 0.45},
                  "slow_touch": 2, "touch61": 1, "weekend_breach": 0, "slow_assign": 0, "auto_touch": 1,
                  "departed": {"open": 1, "closed": 2}, "owned": {"ok": 4, "to_sdr": 1, "to_ae": 1},
                  "no_decision": 6, "reject_noreason": 3, "no_outcome": 4, "late_outcome": 2, "exit_noreason": 3,
                  "nurture_noreason": 1, "day10_boundary": True, "reassign_pairs": 1, "reassign_noreason": 0,
                  "meetings": 12},
    "brackenfold": {"teams": [("SDR DACH", "DACH", 4), ("SDR Benelux", "Benelux", 4)], "hr": 20, "mql": 28,
                    "holidays": [], "skew": ("SDR DACH", [(2026, 10), (2026, 11)]), "shadowed": True,
                    "slow_touch": 3, "touch61": 0, "weekend_breach": 1, "slow_assign": 1, "auto_touch": 0,
                    "unassigned": {"integration": 2}, "owned": {"ok": 5, "to_sdr": 1, "to_ae": 1, "subdomain": 1,
                                                                "email_only": 1},
                    "no_decision": 2, "reject_noreason": 1, "no_outcome": 1, "late_outcome": 0, "exit_noreason": 1,
                    "nurture_noreason": 0, "reassign_pairs": 26, "reassign_noreason": 9, "meetings": 16},
    "pebbleward": {"teams": [("SMB Pod 1", "US East", 4), ("SMB Pod 2", "US West", 4)], "hr": 22, "mql": 26,
                   "holidays": [], "plg": True, "ramp": ("SMB Pod 1", "2026-10-01"),
                   "slow_touch": 4, "touch61": 1, "weekend_breach": 2, "slow_assign": 0, "auto_touch": 1,
                   "unassigned": {"queue": 1}, "owned": {"ok": 4, "to_sdr": 2, "to_ae": 0}, "personal": 1,
                   "no_decision": 2, "reject_noreason": 1, "no_outcome": 1, "late_outcome": 0, "exit_noreason": 0,
                   "nurture_noreason": 1, "reassign_pairs": 2, "reassign_noreason": 1, "meetings": 14},
    "sorrelhaze": {"teams": [("SDR", "North America", 2)], "hr": 12, "mql": 14, "holidays": [],
                   "slow_touch": 6, "touch61": 0, "weekend_breach": 2, "slow_assign": 2, "auto_touch": 1,
                   "unassigned": {"blank": 3}, "owned": {"ok": 3, "to_sdr": 1, "to_ae": 0},
                   "no_decision": 3, "reject_noreason": 1, "no_outcome": 3, "late_outcome": 1, "exit_noreason": 2,
                   "nurture_noreason": 1, "stage_mix": True, "reassign_pairs": 1, "reassign_noreason": 1,
                   "meetings": 6},
}


def command(spec, base, slug):
    d = f"{base}/{DIR}"
    return (f"python3 skills/{SKILL}/scripts/lead_lifecycle.py --leads {d}/leads.csv --owners {d}/owners.csv "
            f"--accounts {d}/accounts.csv --meetings {d}/meetings.csv --owner-history {d}/owner_history.csv "
            f"--routing-rules {d}/routing_rules.json --config {d}/config.json --as-of 2026-11-30 "
            f"--out out/evals/{slug}/{DIR}")


# ---------------------------------------------------------------------------------------------
# Time: one business calendar, UTC, 09:00-17:00 Monday to Friday, minus the company's holidays
# ---------------------------------------------------------------------------------------------

def fmt(t):
    return t.strftime("%Y-%m-%d %H:%M") if t else ""


def parse(s):
    return T.strptime(s, "%Y-%m-%d %H:%M") if s else None


def is_bday(d, hol):
    return d.weekday() < 5 and d.isoformat() not in hol


def bmin(a, b, hol):
    """Business minutes between a and b (a <= b): overlap with each business day's 09:00-17:00."""
    total, d = 0.0, a.date()
    while d <= b.date():
        if is_bday(d, hol):
            lo, hi = max(a, T(d.year, d.month, d.day, 9)), min(b, T(d.year, d.month, d.day, 17))
            if hi > lo:
                total += (hi - lo).total_seconds() / 60
        d += dt.timedelta(days=1)
    return total


def add_bmin(a, m, hol):
    cur = a
    while True:
        d = cur.date()
        if is_bday(d, hol):
            s, e = T(d.year, d.month, d.day, 9), T(d.year, d.month, d.day, 17)
            start = max(cur, s)
            if start < e:
                avail = (e - start).total_seconds() / 60
                if m <= avail:
                    return start + dt.timedelta(minutes=m)
                m -= avail
        cur = T(d.year, d.month, d.day) + dt.timedelta(days=1)


def bdays(y, m, hol):
    d, out = dt.date(y, m, 1), []
    while d.month == m:
        if is_bday(d, hol):
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def ym(t):
    return f"{t.year}-{t.month:02d}"


def nearest_rank(vals, p):
    """Both readings of nearest rank (float and exact integer ceil); None when they disagree."""
    s = sorted(vals)
    if not s:
        return None
    k1 = math.ceil(p / 100 * len(s))
    k2 = -(-p * len(s) // 100)
    return s[k1 - 1] if s[k1 - 1] == s[k2 - 1] else None


def median(vals):
    """The median when the nearest-rank and averaged readings agree; else None (not checked)."""
    s = sorted(vals)
    if not s:
        return None
    n = len(s)
    lo, hi = s[(n - 1) // 2], s[n // 2]
    return lo if lo == hi else None


def safe_round(x, nd):
    """x rounded to nd places, or "?" when it sits on a rounding half (either way of rounding could win)."""
    scaled = x * 10 ** nd
    if abs(scaled - math.floor(scaled) - 0.5) < 1e-6:
        return "?"
    return round(x, nd)


# ---------------------------------------------------------------------------------------------
# Generator
# ---------------------------------------------------------------------------------------------

class Gen:
    def __init__(self, world, mk):
        self.w, self.mk, self.spec = world, mk, world["spec"]
        self.slug = self.spec["slug"]
        self.p = PLAN[self.slug]
        self.rng = random.Random(f"{self.slug}:lead-lifecycle:{world['seed']}")
        self.hol = set(self.p["holidays"])
        self.used_names = {r["name"] for r in world["reps"]}
        self.emails = set()
        self.leads = []

    # names ------------------------------------------------------------------------------------
    def person(self):
        mk = self.mk
        for _ in range(1000):
            n = f"{self.rng.choice(mk.FIRST)} {self.rng.choice(mk.LAST_A)}{self.rng.choice(mk.LAST_B)}"
            if n not in self.used_names:
                self.used_names.add(n)
                return n
        raise RuntimeError("names exhausted")

    def email(self, domain):
        mk = self.mk
        for i in range(1000):
            local = f"{self.rng.choice(mk.FIRST)}.{self.rng.choice(mk.LAST_A)}".lower() + (str(i) if i else "")
            e = f"{local}@{domain}"
            if e not in self.emails:
                self.emails.add(e)
                return e
        raise RuntimeError("emails exhausted")

    # owners -----------------------------------------------------------------------------------
    def build_owners(self):
        rng, p = self.rng, self.p
        self.owners, self.team_members = [], {}
        for team, region, size in p["teams"]:
            self.team_members[team] = []
            for _ in range(size):
                name = self.person()
                start = dt.date(2024, rng.randint(1, 12), rng.randint(1, 28)) if rng.random() < 0.6 else \
                    dt.date(2025, rng.randint(1, 5), rng.randint(1, 28))
                o = {"owner": name, "role": "SDR", "team": team, "active": "yes", "start_date": start.isoformat(),
                     "end_date": "", "weight": "1", "away": "", "_start": start, "_end": None, "_away": None}
                self.owners.append(o)
                self.team_members[team].append(o)
        if p.get("ramp"):
            team, start = p["ramp"]
            name = self.person()
            s = dt.date.fromisoformat(start)
            o = {"owner": name, "role": "SDR", "team": team, "active": "yes", "start_date": start, "end_date": "",
                 "weight": "1", "away": "", "_start": s, "_end": None, "_away": None}
            self.owners.append(o)
            self.team_members[team].append(o)
            self.ramp_rep = name
        if p.get("leave"):
            team, idx, a, b = p["leave"]
            o = self.team_members[team][idx]
            o["away"] = f"{a}..{b}"
            o["_away"] = (dt.date.fromisoformat(a), dt.date.fromisoformat(b))
            self.leave_rep = o["owner"]
        self.departed = None
        if p.get("departed"):
            name = self.person()
            self.departed = name
            self.owners.append({"owner": name, "role": "SDR", "team": "", "active": "no", "start_date": "2024-03-04",
                                "end_date": "2026-08-14", "weight": "1", "away": "", "_start": dt.date(2024, 3, 4),
                                "_end": dt.date(2026, 8, 14), "_away": None})
        for r in self.w["reps"]:
            self.owners.append({"owner": r["name"], "role": "Account Executive", "team": "",
                                "active": "yes" if r["active"] else "no", "start_date": r["start"].isoformat(),
                                "end_date": "", "weight": "1", "away": "", "_start": r["start"], "_end": None,
                                "_away": None})
        self.csms = [self.person() for _ in range(1 if self.slug == "sorrelhaze" else 2)]
        for c in self.csms:
            self.owners.append({"owner": c, "role": "CSM", "team": "", "active": "yes", "start_date": "2023-06-01",
                                "end_date": "", "weight": "1", "away": "", "_start": dt.date(2023, 6, 1), "_end": None,
                                "_away": None})
        for n, role in ((QUEUE, "Queue"), (INTEG, "Integration")):
            self.owners.append({"owner": n, "role": role, "team": "", "active": "yes", "start_date": "", "end_date": "",
                                "weight": "0", "away": "", "_start": None, "_end": None, "_away": None})
        self.owner_by = {o["owner"]: o for o in self.owners}
        self.active_aes = [r["name"] for r in self.w["reps"] if r["active"]]

    # accounts ---------------------------------------------------------------------------------
    def build_accounts(self):
        w, rng = self.w, self.rng
        dom_count = {}
        for a in w["accounts"]:
            dom_count[a["domain"]] = dom_count.get(a["domain"], 0) + 1
        open_owners = {}
        for o in w["opps"]:
            if o["status"] == "open":
                open_owners.setdefault(o["account"], []).append(o)
        self.accounts, self.acc_ok = [], []
        for a in w["accounts"]:
            owner = self.mk.rep_name(w, a["owner"])
            opps = sorted(open_owners.get(a["id"], []), key=lambda o: (o["created"], o["id"]))
            opp_owner = self.mk.rep_name(w, opps[-1]["owner"]) if opps else ""
            customer = a.get("type") == "Customer"
            csm = rng.choice(self.csms) if customer else ""
            row = {"account_id": a["id"], "account": a["name"], "domain": a["domain"], "owner": owner, "csm": csm,
                   "customer": "yes" if customer else "no", "opportunity_owner": opp_owner}
            self.accounts.append(row)
            opp_names = {self.mk.rep_name(w, o["owner"]) for o in opps}
            if (dom_count[a["domain"]] == 1 and self.owner_by[owner]["active"] == "yes"
                    and opp_names <= {owner}):
                self.acc_ok.append(row)
        self.acc_domains = {r["domain"] for r in self.accounts}

    # leads ------------------------------------------------------------------------------------
    def lead(self, **kw):
        L = {c: "" for c in LEAD_COLS}
        L.update({"_p": set(), "_tier": None, "_pool": False})
        L.update(kw)
        self.leads.append(L)
        return L

    def prospect(self):
        return self.rng.choice(self.w["prospects"])

    def weights(self, team, y, m):
        """Per rep: sum over the month's business days of weight x ramp fraction on available days."""
        out = {}
        for o in self.team_members[team]:
            tot, avail = 0.0, 0
            for d in bdays(y, m, self.hol):
                if d < o["_start"] or (o["_away"] and o["_away"][0] <= d <= o["_away"][1]):
                    continue
                avail += 1
                tot += min(1.0, (d - o["_start"]).days / RAMP_DAYS)
            if avail:
                out[o["owner"]] = (tot, avail)
        return out

    def allocate(self, total, w):
        names = list(w)
        s = sum(v[0] for v in w.values())
        exp = {n: total * w[n][0] / s for n in names}
        base = {n: int(math.floor(exp[n])) for n in names}
        rest = total - sum(base.values())
        for n in sorted(names, key=lambda n: (-(exp[n] - base[n]), names.index(n)))[:rest]:
            base[n] += 1
        return base

    def lead_time(self, d, tier, weekend_ok=True):
        """A routable moment on business day d (or, for some hand-raisers, the weekend after it)."""
        rng = self.rng
        if tier == "Hand-raiser" and weekend_ok and rng.random() < 0.12:
            sat = d + dt.timedelta(days=(5 - d.weekday()) % 7)
            if sat <= LAST_DAY and sat.month == d.month:
                return T(sat.year, sat.month, sat.day, rng.randint(9, 18), rng.choice([0, 10, 20, 30, 40, 50]))
        return T(d.year, d.month, d.day, rng.randint(9, 15), rng.choice([0, 5, 15, 20, 30, 40, 45, 50]))

    def build_pool(self):
        rng, p = self.rng, self.p
        for team, region, size in p["teams"]:
            for (y, m) in MONTHS:
                w = self.weights(team, y, m)
                for tier, total in (("Hand-raiser", p["hr"]), ("MQL", p["mql"])):
                    counts = self.allocate(total, w)
                    if p.get("tier_skew") == (team, (y, m)):
                        counts = self.tier_skew(counts, tier, total)
                    if p.get("skew") and p["skew"][0] == team and (y, m) in p["skew"][1]:
                        counts = self.skew(counts, total)
                    if p.get("ramp") and p["ramp"][0] == team:
                        counts = self.ignore_ramp(counts, total)
                    for rep, n in counts.items():
                        o = self.owner_by[rep]
                        days = [d for d in bdays(y, m, self.hol) if d <= LAST_DAY and d >= o["_start"]
                                and not (o["_away"] and o["_away"][0] <= d <= o["_away"][1])]
                        for _ in range(n):
                            t = self.lead_time(rng.choice(days), tier)
                            self.pool_lead(t, tier, rep, region)
        if p.get("leave"):
            # one lead assigned on a day inside the rep's leave
            o = self.owner_by[self.leave_rep]
            d = o["_away"][0] + dt.timedelta(days=2)
            L = self.pool_lead(T(d.year, d.month, d.day, 11, 15), "MQL", self.leave_rep, p["teams"][0][1])
            L["_p"].add("leave")

    def tier_skew(self, counts, tier, total):
        # first rep gets twice the hand-raisers and makes the total even with fewer MQLs
        names = list(counts)
        if tier == "Hand-raiser":
            first = min(total, 2 * counts[names[0]])
            self._skew_extra = first - counts[names[0]]
            rest = total - first
            out = {names[0]: first}
            share = self.allocate(rest, {n: (1.0, 1) for n in names[1:]})
            out.update(share)
            return out
        first = max(0, counts[names[0]] - self._skew_extra)
        out = {names[0]: first}
        out.update(self.allocate(total - first, {n: (1.0, 1) for n in names[1:]}))
        return out

    def skew(self, counts, total):
        names = list(counts)
        first = round(counts[names[0]] * 1.7)
        out = {names[0]: first}
        out.update(self.allocate(total - first, {n: (1.0, 1) for n in names[1:]}))
        return out

    def ignore_ramp(self, counts, total):
        # the rotation shares leads equally among everyone employed, ramping or not
        names = list(counts)
        return self.allocate(total, {n: (1.0, 1) for n in names})

    def pool_lead(self, t, tier, rep, region):
        pr = self.prospect()
        hr = tier == "Hand-raiser"
        src = self.rng.choice(HR_SOURCES if hr else MQL_SOURCES)
        created = t if hr else t - dt.timedelta(days=self.rng.randint(1, 20), minutes=self.rng.randint(0, 600))
        return self.lead(email=self.email(pr["domain"]), company=pr["name"], domain=pr["domain"], region=region,
                         created_at=fmt(created), mql_at=fmt(t), hand_raise="yes" if hr else "no", source=src,
                         owner=rep, _tier=tier, _pool=True, _t=t)

    def extra_lead(self, t, tier, owner, region, company, domain, email=None, intent=""):
        hr = tier == "Hand-raiser"
        src = self.rng.choice(HR_SOURCES if hr else MQL_SOURCES)
        created = t if hr else t - dt.timedelta(days=self.rng.randint(1, 20))
        return self.lead(email=email or self.email(domain), company=company, domain=domain, region=region,
                         created_at=fmt(created), mql_at=fmt(t), hand_raise="yes" if hr else "no", source=src,
                         owner=owner, intent=intent, _tier=tier, _t=t)

    def rand_bday_time(self, months=MONTHS, hours=(9, 15)):
        y, m = self.rng.choice(months)
        d = self.rng.choice([x for x in bdays(y, m, self.hol) if x <= LAST_DAY])
        return T(d.year, d.month, d.day, self.rng.randint(*hours), self.rng.choice([0, 10, 20, 30, 40, 50]))

    def build_extras(self):
        rng, p = self.rng, self.p
        regions = [r for _, r, _ in p["teams"]]
        un = p.get("unassigned", {})
        for kind, n in sorted(un.items()):
            for _ in range(n):
                pr = self.prospect()
                t = self.rand_bday_time(MONTHS[1:])
                owner = {"queue": QUEUE, "integration": INTEG, "blank": ""}[kind]
                L = self.extra_lead(t, "MQL", owner, rng.choice(regions), pr["name"], pr["domain"])
                L["_p"].add("unassigned")
        if self.departed:
            for state in ("closed", "open"):
                for _ in range(p["departed"][state]):
                    pr = self.prospect()
                    if state == "closed":
                        t = T(2026, 8, rng.randint(3, 13), rng.randint(9, 15), 30)
                        while not is_bday(t.date(), self.hol):
                            t -= dt.timedelta(days=1)
                    else:
                        t = self.rand_bday_time(MONTHS[1:])
                    L = self.extra_lead(t, "MQL", self.departed, rng.choice(regions), pr["name"], pr["domain"])
                    L["_p"].add("departed_" + state)
        own = p["owned"]
        accs = sorted(self.acc_ok, key=lambda a: a["account_id"])
        rng.shuffle(accs)
        noopp = [a for a in accs if not a["opportunity_owner"]]
        used = set()

        def take(cond=lambda a: True, pool=accs):
            for a in pool:
                if a["account_id"] not in used and cond(a):
                    used.add(a["account_id"])
                    return a
            raise RuntimeError("no account left")

        def sdr_for(region):
            team = next(t for t, r, _ in p["teams"] if r == region)
            return rng.choice([o["owner"] for o in self.team_members[team] if o["_start"] < dt.date(2026, 9, 1)])
        for kind in ("ok", "to_sdr", "to_ae", "subdomain", "email_only", "expansion_ok", "expansion_to_ae"):
            for _ in range(own.get(kind, 0)):
                region = rng.choice(regions)
                t = self.rand_bday_time()
                tier = "Hand-raiser" if rng.random() < 0.4 else "MQL"
                if kind.startswith("expansion"):
                    a = take(lambda a: a["customer"] == "yes" and a["csm"], noopp)
                    owner = a["csm"] if kind == "expansion_ok" else a["owner"]
                    L = self.extra_lead(t, tier, owner, region, a["account"], a["domain"], intent="Expansion")
                elif kind == "ok":
                    a = take()
                    L = self.extra_lead(t, tier, a["owner"], region, a["account"], a["domain"])
                elif kind == "email_only":
                    a = take()
                    L = self.extra_lead(t, tier, a["owner"], region, a["account"], "", email=self.email(a["domain"]))
                elif kind == "to_ae":
                    a = take()
                    other = sorted(set(self.active_aes) - {a["owner"], a["opportunity_owner"]})
                    L = self.extra_lead(t, tier, rng.choice(other), region, a["account"], a["domain"])
                elif kind == "subdomain":
                    a = take()
                    sub = "eu." + a["domain"]
                    L = self.extra_lead(t, tier, sdr_for(region), region, a["account"], sub)
                else:
                    a = take()
                    L = self.extra_lead(t, tier, sdr_for(region), region, a["account"], a["domain"])
                L["_p"].add("owned_" + kind)
                L["_acc"] = a
        for _ in range(p.get("personal", 0)):
            a = take()
            region = rng.choice(regions)
            t = self.rand_bday_time()
            L = self.extra_lead(t, "MQL", sdr_for(region), region, a["account"], "",
                                email=self.email(rng.choice(["gmail.com", "outlook.com"])))
            L["_p"].add("personal")
            L["_pool"] = True
        if p.get("stage_mix"):
            # pool-sized leads with a status word in the stage, a stage in the status and an unknown stage
            for kind in ("stage_status", "status_stage", "unknown_stage"):
                pr = self.prospect()
                region = regions[0]
                t = self.rand_bday_time(MONTHS[1:2])
                rep = self.team_members[p["teams"][0][0]][0]["owner"]
                L = self.extra_lead(t, "MQL", rep, region, pr["name"], pr["domain"])
                L["_p"].add(kind)
                L["_pool"] = True
        if p.get("plg"):
            # product sign-ups: not routable (no MQL time, inquiry stage); one is owned by a rep anyway
            for i in range(12):
                pr = self.prospect()
                t = self.rand_bday_time(hours=(0, 22))
                owner = self.team_members[p["teams"][0][0]][1]["owner"] if i == 0 else ""
                L = self.lead(email=self.email(pr["domain"]), company=pr["name"], domain=pr["domain"],
                              region=rng.choice(regions), created_at=fmt(t), hand_raise="no", source="Product signup",
                              owner=owner, assigned_at=fmt(t + dt.timedelta(minutes=1)) if owner else "",
                              lifecycle_stage="Lead", lead_status="New", _tier=None, _t=t)
                L["_p"].add("signup_owned" if owner else "signup")

    def balance_state(self):
        """Per team and month: weights and the pool leads (as the oracle will read them)."""
        out = {}
        for team, _, _ in self.p["teams"]:
            for (y, m) in MONTHS:
                w = self.weights(team, y, m)
                leads = [L for L in self.leads if L["_pool"] and (L["_t"].year, L["_t"].month) == (y, m)
                         and self.owner_by[L["owner"]]["team"] == team]
                out[(team, y, m)] = (w, leads)
        return out

    def find_edge(self):
        for (team, y, m), (w, leads) in self.balance_state().items():
            S = sum(v[0] for v in w.values())
            for tier in (None, "Hand-raiser", "MQL"):
                sub = [L for L in leads if tier is None or L["_tier"] == tier]
                if not sub:
                    continue
                ratios = {}
                for rep in w:
                    e = len(sub) * w[rep][0] / S
                    n = sum(L["owner"] == rep for L in sub)
                    ratios[rep] = n / e
                for rep in sorted(w):
                    e = len(sub) * w[rep][0] / S
                    n = sum(L["owner"] == rep for L in sub)
                    if (n >= MIN_EXP or e >= MIN_EXP) and min(abs(n / e - BAND[0]), abs(n / e - BAND[1])) < 0.015:
                        return team, y, m, rep, tier, ("up" if n / e < 1 else "down"), ratios, sub
        return None

    def fix_edges(self):
        for _ in range(400):
            edge = self.find_edge()
            if not edge:
                return
            team, y, m, rep, tier, way, ratios, sub = edge
            others = sorted((r for r in ratios if r != rep), key=lambda r: (-ratios[r] if way == "up" else ratios[r], r))
            moved = False
            for other in others:
                giver, taker = (other, rep) if way == "up" else (rep, other)
                o = self.owner_by[taker]
                for L in sorted(sub, key=lambda L: (L["mql_at"], L["email"])):
                    d = L["_t"].date()
                    if L["owner"] == giver and not L["_p"] and d >= o["_start"] and not (
                            o["_away"] and o["_away"][0] <= d <= o["_away"][1]):
                        L["owner"] = taker
                        moved = True
                        break
                if moved:
                    break
            if not moved:
                raise RuntimeError(f"cannot move a lead off the band edge: {team} {y}-{m} {rep} {tier}")
        raise RuntimeError("band edges not cleared")

    # timing, decisions, outcomes --------------------------------------------------------------
    def pick(self, n, cond):
        cands = [L for L in self.leads if L["_tier"] and not (L["_p"] - {"leave"}) and cond(L)]
        cands.sort(key=lambda L: L["mql_at"] + L["email"])
        out = self.rng.sample(cands, n) if n else []
        return out

    def is_bh(self, t):
        return is_bday(t.date(), self.hol) and 9 <= t.hour < 15

    def timing(self):
        rng, p, hol = self.rng, self.p, self.hol
        # planted timing first, on leads chosen from the clean pool
        hr = lambda L: L["_tier"] == "Hand-raiser"
        for L in self.pick(p["slow_touch"], lambda L: hr(L) and self.is_bh(L["_t"])):
            L["_p"].add("slow_touch")
        for L in self.pick(p["touch61"], lambda L: hr(L) and self.is_bh(L["_t"])):
            L["_p"].add("touch61")
        for L in self.pick(1, lambda L: hr(L) and self.is_bh(L["_t"])):
            L["_p"].add("touch60")
        for L in self.pick(1, lambda L: hr(L) and self.is_bh(L["_t"])):
            L["_p"].add("assign5")
        for L in self.pick(p["slow_assign"], lambda L: hr(L) and self.is_bh(L["_t"])):
            L["_p"].add("slow_assign")
        for L in self.pick(p["auto_touch"], lambda L: hr(L) and self.is_bh(L["_t"]) and L["_t"].month < 11):
            L["_p"].add("auto_touch")
        # weekend hand-raisers: one answered Monday 09:40 (inside), some answered Monday afternoon (breach)
        sats = [L for L in self.leads if hr(L) and not (L["_p"] - {"leave"}) and L["_t"].weekday() == 5]
        sats.sort(key=lambda L: L["mql_at"] + L["email"])
        rng.shuffle(sats)
        for i, L in enumerate(sats[:1 + p["weekend_breach"]]):
            L["_p"].add("weekend_ok" if i == 0 else "weekend_breach")
        if p.get("holiday_decoy"):
            # a hand-raiser at 16:30 the day before the holiday, answered 09:20 the day after: 50 business minutes
            L = self.pick(1, lambda L: hr(L) and L["_t"].month == 11)[0]
            L["_t"] = T(2026, 11, 25, 16, 30)
            L["mql_at"] = L["created_at"] = fmt(L["_t"])
            L["_p"].add("holiday_decoy")
        inside = self.pick(1, lambda L: L["_tier"] == "MQL" and L["_t"].month == 11 and L["_pool"])[0]
        inside["_t"] = T(2026, 11, 29, 14, 0)
        inside["mql_at"] = fmt(inside["_t"])
        inside["created_at"] = fmt(inside["_t"] - dt.timedelta(days=3))
        inside["_p"].add("inside_window")
        for L in self.leads:
            if not L["_tier"]:
                continue
            t, P = L["_t"], L["_p"]
            # assignment
            if L["owner"] in ("", QUEUE, INTEG):
                L["assigned_at"] = fmt(t) if L["owner"] else ""
            else:
                mins = 5 if "assign5" in P else 40 if "slow_assign" in P else rng.randint(1, 3)
                L["assigned_at"] = fmt(t + dt.timedelta(minutes=mins))
            # first touch
            if P & {"unassigned", "departed_open", "inside_window"}:
                continue
            if "weekend_ok" in P:
                mon = t.date() + dt.timedelta(days=2)
                touch = T(mon.year, mon.month, mon.day, 9, 40)
            elif "weekend_breach" in P:
                mon = t.date() + dt.timedelta(days=2)
                touch = T(mon.year, mon.month, mon.day, rng.randint(13, 15), 10)
            elif "holiday_decoy" in P:
                touch = T(2026, 11, 27, 9, 20)
            elif "touch60" in P:
                touch = add_bmin(t, 60, hol)
            elif "touch61" in P:
                touch = add_bmin(t, 61, hol)
            elif "slow_touch" in P:
                touch = add_bmin(t, rng.randint(150, 900), hol)
            elif "slow_assign" in P:
                touch = add_bmin(t, 50, hol)
            elif L["_tier"] == "Hand-raiser":
                touch = add_bmin(t, rng.randint(8, 50), hol)
            else:
                touch = add_bmin(t, rng.randint(10, 110), hol)
            assigned = parse(L["assigned_at"])
            if assigned and touch <= assigned:
                touch = assigned + dt.timedelta(minutes=2)
                if bmin(t, touch, hol) > SLA_TOUCH[L["_tier"]] and not (P & {"slow_touch", "weekend_breach"}):
                    raise RuntimeError("touch pushed past SLA")
            L["first_touch_at"] = fmt(touch)
            L["first_touch_type"] = "Automated email" if "auto_touch" in P else rng.choice(["Call", "Email"])

    def decisions(self):
        rng, p = self.rng, self.p
        hard = {"unassigned", "departed_open", "inside_window"}
        no_dec = self.pick(p["no_decision"], lambda L: L["_t"] < T(2026, 11, 20))
        for L in no_dec:
            L["_p"].add("no_decision")
        rej_nr = self.pick(p["reject_noreason"], lambda L: True)
        for L in rej_nr:
            L["_p"].add("reject_noreason")
        rates = p.get("reject_rate", {})
        for (y, m) in MONTHS:
            cands = [L for L in self.leads if L["_tier"] and (L["_t"].year, L["_t"].month) == (y, m)
                     and not (L["_p"] & (hard | {"no_decision", "reject_noreason"}))
                     and not any(k.startswith("departed") for k in L["_p"])]
            cands.sort(key=lambda L: L["mql_at"] + L["email"])
            rng.shuffle(cands)
            k = round(rates.get((y, m), 0.15) * len(cands))
            for i, L in enumerate(cands):
                L["_dec"] = "reject" if i < k else "accept"
        for L in self.leads:
            if not L["_tier"]:
                continue
            P = L["_p"]
            if "reject_noreason" in P:
                L["_dec"] = "reject"
            if P & {"stage_status", "status_stage", "unknown_stage"}:
                L["_dec"] = "accept"
            if "departed_closed" in P:
                L["_dec"] = "accept"
            if P & hard or "no_decision" in P:
                L["_dec"] = None
        # the departed rep's old leads are accepted and disqualified (closed) further down
        for L in self.leads:
            dec = L.get("_dec")
            if not dec:
                continue
            when = L["_t"] + dt.timedelta(minutes=rng.randint(60, 20 * 60))
            if dec == "reject":
                L["rejected_at"] = fmt(when)
                L["reject_reason"] = "" if "reject_noreason" in L["_p"] else rng.choice(
                    ["Student or job seeker", "Wrong persona", "Too small", "Existing open deal"])
            else:
                L["accepted_at"] = fmt(when)

    def outcomes(self):
        rng, p = self.rng, self.p
        acc = lambda L: L["accepted_at"] and parse(L["accepted_at"]) + dt.timedelta(days=DISP_DAYS + 6) <= AS_OF_T
        plain = lambda L: not (L["_p"] - {"leave"}) and acc(L)
        for flag in ("no_outcome", "late_outcome", "exit_noreason", "nurture_noreason"):
            for L in self.pick(p.get(flag, 0), lambda L: plain(L) and not (L["_p"] - {"leave"})):
                L["_p"].add(flag)
        if p.get("day10_boundary"):
            # accepted exactly 10 days before the as-of moment (window closed) and one minute later (still open)
            for flag, at in (("day10_closed", T(2026, 11, 20, 0, 0)), ("day10_open", T(2026, 11, 20, 0, 1))):
                L = self.pick(1, lambda L: L["_tier"] == "MQL" and L["_pool"] and L.get("_dec") == "accept"
                              and T(2026, 11, 19, 9) <= L["_t"] <= T(2026, 11, 19, 15, 59))[0]
                L["accepted_at"] = fmt(at)
                L["_p"].add(flag)
        for L in self.leads:
            if not L["_tier"]:
                continue
            P = L["_p"]
            if not L["accepted_at"]:
                L["lifecycle_stage"] = "MQL"
                L["lead_status"] = "Unqualified" if L["rejected_at"] else "New"
                continue
            a = parse(L["accepted_at"])
            if P & {"no_outcome", "day10_closed", "day10_open"}:
                L["lifecycle_stage"], L["lead_status"] = "SAL", "Working"
                continue
            if "departed_closed" in P:
                kind = "Disqualified"
            elif P & {"status_stage", "unknown_stage"}:
                kind = "SQL"           # status "SQL" (or an unknown stage) on a lead that did reach SQL
            elif P & {"exit_noreason"}:
                kind = rng.choice(["Disqualified", "Nurture"])
            elif "nurture_noreason" in P:
                kind = "Nurture"
            else:
                kind = rng.choices(["SQL", "Nurture", "Disqualified"], [0.4, 0.2, 0.4])[0]
            off = dt.timedelta(days=14, hours=3) if "late_outcome" in P else dt.timedelta(days=2) if P & {
                "status_stage", "unknown_stage", "stage_status"} else \
                dt.timedelta(days=rng.randint(1, 6), hours=rng.randint(0, 6))
            when = a + off
            if when >= AS_OF_T - dt.timedelta(hours=1):
                L["lifecycle_stage"], L["lead_status"] = "SAL", "Working"
                continue
            L["disposition"], L["disposition_at"] = kind, fmt(when)
            if kind == "SQL":
                L["sql_at"] = fmt(when)
                L["lifecycle_stage"], L["lead_status"] = "SQL", "Meeting booked"
            elif kind == "Nurture":
                L["lifecycle_stage"], L["lead_status"] = "SAL", "Nurture"
                if not (P & {"exit_noreason", "nurture_noreason"}):
                    L["disposition_reason"] = rng.choice(["Budget next year", "Timing: revisit next quarter"])
                    L["return_date"] = (when.date() + dt.timedelta(days=90)).isoformat()
            else:
                L["lifecycle_stage"], L["lead_status"] = "SAL", "Disqualified"
                if "exit_noreason" not in P:
                    L["disposition_reason"] = rng.choice(["Too small", "No budget", "Chose another vendor"])
        for L in self.leads:
            if "stage_status" in L["_p"]:
                L["lifecycle_stage"] = "Attempting contact"
            elif "status_stage" in L["_p"]:
                L["lead_status"] = "SQL"
            elif "unknown_stage" in L["_p"]:
                L["lifecycle_stage"] = "Hot prospect"

    # owner history and meetings ---------------------------------------------------------------
    def history(self):
        rng, p = self.rng, self.p
        self.hist = []
        # queue first: the router parked the lead before a person got it (not a reassignment)
        for L in self.leads:
            if L["_pool"] and L["_tier"] and rng.random() < 0.08 and not L["_p"] - {"slow_assign"}:
                self.hist.append({"lead_id": L, "changed_at": L["assigned_at"], "from_owner": QUEUE,
                                  "to_owner": L["owner"], "reason": "Round robin"})
        for L in self.leads:
            if "slow_assign" in L["_p"]:
                self.hist.append({"lead_id": L, "changed_at": L["assigned_at"], "from_owner": QUEUE,
                                  "to_owner": L["owner"], "reason": "Round robin"})
        # reassignments in swapped pairs (same team, month and tier), so each rep's count is the same whether
        # leads are credited to the first or the final owner
        n_pairs, n_noreason = p["reassign_pairs"], p["reassign_noreason"]
        pairs = []
        cands = [L for L in self.leads if L["_pool"] and L["_tier"] and not L["_p"] and L["owner"] != getattr(
            self, "ramp_rep", None) and L["owner"] != getattr(self, "leave_rep", None)]
        cands.sort(key=lambda L: L["mql_at"] + L["email"])
        rng.shuffle(cands)
        taken = set()
        for L in cands:
            if len(pairs) >= n_pairs:
                break
            if id(L) in taken:
                continue
            mate = next((M for M in cands if id(M) not in taken and M is not L and M["owner"] != L["owner"]
                         and self.owner_by[M["owner"]]["team"] == self.owner_by[L["owner"]]["team"]
                         and M["_tier"] == L["_tier"] and (M["_t"].year, M["_t"].month) == (L["_t"].year, L["_t"].month)),
                        None)
            if mate:
                taken |= {id(L), id(mate)}
                pairs.append((L, mate))
        if len(pairs) < n_pairs:
            raise RuntimeError("not enough reassignment pairs")
        flat = [x for pr in pairs for x in pr]
        noreason = set(id(x) for x in flat[:n_noreason])
        for a, b in pairs:
            for L, frm in ((a, b["owner"]), (b, a["owner"])):
                when = parse(L["assigned_at"]) + dt.timedelta(hours=rng.randint(2, 30))
                self.hist.append({"lead_id": L, "changed_at": fmt(when), "from_owner": frm, "to_owner": L["owner"],
                                  "reason": "" if id(L) in noreason else rng.choice(["Territory fix", "Language",
                                                                                      "Rep request"])})
                L["_p"].add("reassigned_noreason" if id(L) in noreason else "reassigned")

    def meetings(self):
        rng, p, hol = self.rng, self.p, self.hol
        self.meet = []
        sqls = [L for L in self.leads if L["_pool"] and L["sql_at"] and self.owner_by[L["owner"]]["role"] == "SDR"
                and not (L["_p"] - {"leave", "reassigned"})]
        sqls.sort(key=lambda L: L["mql_at"] + L["email"])
        rng.shuffle(sqls)
        n = p["meetings"]
        plan = ["ok"] * n
        if p.get("ae_rejects"):
            plan[:7] = ["reject", "reject", "reject", "reject_nr", "reject_nr", "no_decision", "late"]
        else:
            plan[:2] = ["reject", "noshow"]
        rej_ae = rng.choice(self.active_aes)
        for kind, L in zip(plan, [L for L in sqls if parse(L["sql_at"]) < T(2026, 11, 13)]):
            d = parse(L["sql_at"]).date() + dt.timedelta(days=rng.randint(1, 4))
            while not is_bday(d, hol):
                d += dt.timedelta(days=1)
            held = T(d.year, d.month, d.day, rng.choice([10, 11, 14]), 0)
            ae = rej_ae if kind.startswith("reject") or (p.get("ae_rejects") and kind != "ok") else \
                rng.choice(self.active_aes)
            m = {"lead_id": L["lead_id"] if L["lead_id"] else L, "sdr": L["owner"], "ae": ae, "held_at": fmt(held),
                 "outcome": "No-show" if kind == "noshow" else "Held", "accepted_at": "", "rejected_at": "",
                 "reject_reason": "", "amount": rng.randint(12, 140) * 1000, "currency": self.spec["currency"],
                 "booked_by": "SDR", "_kind": kind, "_lead": L}
            if kind == "ok":
                m["accepted_at"] = fmt(add_bmin(held, rng.randint(30, 400), hol))
            elif kind == "late":
                m["accepted_at"] = fmt(add_bmin(held, 700, hol))
            elif kind in ("reject", "reject_nr"):
                m["rejected_at"] = fmt(add_bmin(held, rng.randint(60, 300), hol))
                m["reject_reason"] = "" if kind == "reject_nr" else rng.choice(
                    ["Not the decision maker", "No budget this year", "Wrong segment"])
            self.meet.append(m)
        # a meeting still inside the AE's window at the as-of moment, with no decision yet (left out)
        counted = {m["sdr"] for m in self.meet if m["outcome"] == "Held"}
        late = [L for L in sqls if L not in [m["_lead"] for m in self.meet] and L["owner"] in counted
                and parse(L["sql_at"]) < T(2026, 11, 26)]
        if late:
            L = late[0]
            self.meet.append({"lead_id": L, "sdr": L["owner"], "ae": rng.choice(self.active_aes),
                              "held_at": "2026-11-27 14:00", "outcome": "Held", "accepted_at": "", "rejected_at": "",
                              "reject_reason": "", "amount": 30000, "currency": self.spec["currency"],
                              "booked_by": "SDR", "_kind": "inside", "_lead": L})
        for m in self.meet:
            if m["accepted_at"]:
                self.hist.append({"lead_id": m["_lead"], "changed_at": m["accepted_at"], "from_owner": m["sdr"],
                                  "to_owner": m["ae"], "reason": "Handoff to AE"})

    def finish(self):
        routable = [L for L in self.leads if L["_tier"]]
        routable.sort(key=lambda L: (L["mql_at"], L["email"]))
        others = sorted([L for L in self.leads if not L["_tier"]], key=lambda L: (L["created_at"], L["email"]))
        for i, L in enumerate(routable + others):
            L["lead_id"] = f"L-{i + 1:04d}"
        self.leads = routable + others
        self.meet.sort(key=lambda m: (m["held_at"], m["_lead"]["lead_id"]))
        for i, m in enumerate(self.meet):
            m["meeting_id"] = f"M-{i + 1:03d}"
            m["lead_id"] = m["_lead"]["lead_id"]
        for h in self.hist:
            h["lead_id"] = h["lead_id"]["lead_id"]
        self.hist.sort(key=lambda h: (h["changed_at"], h["lead_id"]))

    def rules(self):
        teams = self.p["teams"]
        rules = [{"id": "R01", "if": {"open_opportunity": True}, "assign": "opportunity_owner"},
                 {"id": "R02", "if": {"customer": True, "intent": "Expansion"}, "assign": "csm"},
                 {"id": "R03", "if": {"owned_account": True}, "assign": "account_owner"}]
        for i, (team, region, _) in enumerate(teams):
            rules.append({"id": f"R{4 + i:02d}", "if": {"region": region}, "assign": f"team:{team}"})
        if self.p.get("shadowed"):
            team, region, _ = teams[-1]
            rules.append({"id": f"R{4 + len(teams):02d}", "if": {"region": region, "hand_raiser": True},
                          "assign": f"owner:{self.team_members[team][0]['owner']}"})
        return {"rules": rules, "fallback": f"queue:{QUEUE}"}

    def run(self):
        self.build_owners()
        self.build_accounts()
        self.build_pool()
        self.build_extras()
        self.fix_edges()
        self.timing()
        self.decisions()
        self.outcomes()
        self.history()
        self.meetings()
        self.finish()


# ---------------------------------------------------------------------------------------------
# Oracle: re-reads the rows as written and works out every metric and finding from method.md
# ---------------------------------------------------------------------------------------------

class Oracle:
    def __init__(self, leads, owners, accounts, hist, meetings, rules, holidays):
        self.leads, self.hol = leads, set(holidays)
        self.owners = {o["owner"]: o for o in owners}
        self.accounts, self.hist, self.meet, self.rules = accounts, hist, meetings, rules
        self.find = []          # (check, subject, severity or "?")

    def add(self, check, subject, sev="?"):
        self.find.append({"check": check, "subject": subject, "severity": sev})

    def kind(self, name):
        o = self.owners.get(name)
        if not name:
            return "blank"
        if o is None:
            return "unknown"
        role = o["role"].lower()
        if role in ("queue", "integration"):
            return "default"
        return {"sdr": "sdr", "account executive": "ae", "csm": "csm"}[role]

    def inactive_at(self, name, when):
        """Active false or a past end date. At a past moment (a closed lead's assignment) the end date decides; the
        data gives every departed rep both."""
        o = self.owners[name]
        if o["end_date"]:
            return dt.date.fromisoformat(o["end_date"]) < when.date()
        return o["active"] != "yes"

    def tier(self, L):
        if L["hand_raise"] == "yes":
            return "Hand-raiser"
        if L["mql_at"]:
            return "MQL"
        return None

    def match(self, L):
        dom = L["domain"] or L["email"].split("@")[1]
        if dom in PERSONAL_DOMAINS:
            return None, PERSONAL
        for a in self.accounts:
            if dom == a["domain"] or dom.endswith("." + a["domain"]):
                kind = "domain" if dom == a["domain"] and L["domain"] else "?"
                return a, kind
        return None, NO_ACCOUNT

    def run(self):
        hol, out = self.hol, {}
        R = [L for L in self.leads if self.tier(L)]
        self.R = R
        closed = lambda L: bool(L["rejected_at"] or L["sql_at"] or L["disposition"] == "Disqualified")
        timing, unassigned = [], []
        assign = {"Hand-raiser": [], "MQL": []}
        touch = {"Hand-raiser": [], "MQL": []}
        within = {"Hand-raiser": [0, 0], "MQL": [0, 0]}
        assign_within = [0, 0]
        self.owned_leads = set()
        for L in R:
            tier = self.tier(L)
            t = parse(L["mql_at"])
            name = L["owner"]
            k = self.kind(name)
            assigned = parse(L["assigned_at"])
            if k in ("blank", "default"):
                state, un = ("?" if k == "blank" or name == QUEUE else "default"), True
            else:
                ref = assigned if closed(L) else AS_OF_T
                un = self.inactive_at(name, ref)
                state = "inactive" if un else "person"
                if closed(L) and self.owners[name]["active"] != "yes":
                    state = "?"
            row = {"lead_id": L["lead_id"], "tier": tier, "owner": name,
                   "team": self.owners[name]["team"] if name in self.owners else "", "owner_state": state}
            a, how = self.match(L)
            row["account"], row["match"] = (a["account"] if a else ""), how
            if un:
                unassigned.append(L["lead_id"])
                self.add("unassigned_lead", L["lead_id"])
                row.update(minutes_to_assign="", assign_verdict="Unassigned")
            else:
                mins = (assigned - t).total_seconds() / 60
                assign[tier].append(mins)
                if tier == "Hand-raiser":
                    ok = mins <= SLA_ASSIGN_HR
                    assign_within[0] += ok
                    assign_within[1] += 1
                    row["assign_verdict"] = "Within SLA" if ok else "Breach"
                    if not ok:
                        self.add("slow_assignment", L["lead_id"])
                else:
                    row["assign_verdict"] = "no SLA set"
                row["minutes_to_assign"] = round(mins, 1)
            sla = SLA_TOUCH[tier]
            human = L["first_touch_at"] and "automated" not in L["first_touch_type"].lower()
            if human:
                bm = bmin(t, parse(L["first_touch_at"]), hol)
                touch[tier].append(bm)
                ok = bm <= sla
                row["business_minutes_to_touch"] = round(bm, 1)
                row["touch_verdict"] = "Within SLA" if ok else "Breach"
            else:
                row["business_minutes_to_touch"] = ""
                so_far = bmin(t, AS_OF_T, hol)
                ok = None if so_far <= sla else False
                row["touch_verdict"] = OPEN_TEXT if ok is None else "?"
            if ok is not None:
                within[tier][1] += 1
                within[tier][0] += bool(ok)
                if not ok:
                    self.add("slow_first_touch", L["lead_id"])
            timing.append(row)
            # leads at owned accounts
            if a and not un:
                self.owned_leads.add(L["lead_id"])
                expected = {a["owner"], a["csm"], a["opportunity_owner"]} - {""}
                if L["intent"] == "Expansion" and a["customer"] == "yes" and a["csm"]:
                    expected = {a["csm"], a["opportunity_owner"]} - {""}
                if name not in expected:
                    self.add("owned_account_misrouted", L["lead_id"], "high" if k == "sdr" else "medium")
            elif a:
                self.owned_leads.add(L["lead_id"])
        self.timing = timing
        out["assign"] = {t: {"median": median(v), "p90": nearest_rank(v, 90), "n": len(v)} for t, v in assign.items()}
        out["assign_within"] = assign_within
        out["touch"] = {t: {"median": median(v), "p90": nearest_rank(v, 90), "n": len(v), "within": within[t]}
                        for t, v in touch.items()}
        out["unassigned"] = (len(unassigned), len(R))
        # acceptance
        acc_n = dec_n = 0
        by_month = {}
        for L in R:
            t = parse(L["mql_at"])
            if t + dt.timedelta(hours=ACCEPT_H) > AS_OF_T:
                if L["accepted_at"] or L["rejected_at"]:
                    raise RuntimeError("decision inside the acceptance window")
                continue
            if L["accepted_at"] or L["rejected_at"]:
                if L["accepted_at"] and L["rejected_at"]:
                    raise RuntimeError("both decisions")
                d = parse(L["accepted_at"] or L["rejected_at"])
                if (d - t).total_seconds() > ACCEPT_H * 3600:
                    raise RuntimeError("late decision")
                dec_n += 1
                acc_n += bool(L["accepted_at"])
                bm = by_month.setdefault(ym(t), [0, 0])
                bm[0] += 1
                bm[1] += bool(L["rejected_at"])
                if L["rejected_at"] and not L["reject_reason"]:
                    self.add("rejected_without_reason", L["lead_id"])
            else:
                self.add("mql_no_decision", L["lead_id"])
        out["acceptance"] = (acc_n, dec_n)
        out["by_month"] = by_month
        if acc_n / dec_n < 0.7:
            self.add("low_mql_acceptance", "all MQLs")
        runs, prev = [], None
        for m in sorted(by_month):
            if by_month[m][1] / by_month[m][0] > 0.30:
                y, mo = int(m[:4]), int(m[5:])
                if prev and (prev[0] * 12 + prev[1]) + 1 == y * 12 + mo and runs and runs[-1][-1] == f"{prev[0]}-{prev[1]:02d}":
                    runs[-1].append(m)
                else:
                    runs.append([m])
                prev = (y, mo)
        alarm = [m for r in runs if len(r) >= 2 for m in r]
        for m, v in by_month.items():
            r = v[1] / v[0]
            if abs(r - 0.30) < 0.02 or abs(1 - r - 0.70) < 0.02:
                raise RuntimeError(f"rejection rate {r} too close to the alarm line in {m}")
        if abs(acc_n / dec_n - 0.7) < 0.02:
            raise RuntimeError("acceptance too close to target")
        if acc_n / dec_n >= 0.98:
            raise RuntimeError("acceptance near 100%")
        if alarm:
            if alarm != ["2026-10", "2026-11"]:
                raise RuntimeError(f"unexpected alarm months {alarm}")
            self.add("rejection_alarm", "2026-10 to 2026-11")
        # disposition
        num = num_r = den = 0
        for L in R:
            if not L["accepted_at"]:
                continue
            a = parse(L["accepted_at"])
            if a + dt.timedelta(days=DISP_DAYS) > AS_OF_T:
                continue
            den += 1
            limit = a + dt.timedelta(days=DISP_DAYS)
            sql = parse(L["sql_at"])
            ex = L["disposition"] in ("Nurture", "Disqualified")
            ex_at = parse(L["disposition_at"]) if ex else None
            if sql and sql <= limit:
                num += 1
                num_r += 1
            elif ex and ex_at <= limit:
                num += 1
                if L["disposition_reason"]:
                    num_r += 1
                else:
                    self.add("exit_without_reason", L["lead_id"])
            else:
                self.add("no_disposition_by_day_n", L["lead_id"])
        out["disposition"] = (num, num_r, den)
        for L in R:
            if L["disposition"] == "Nurture" and not (L["disposition_reason"] and L["return_date"]):
                self.add("nurture_without_path_back", L["lead_id"])
        # stages and statuses
        for L in self.leads:
            if L["lifecycle_stage"] == "Attempting contact":
                self.add("stage_holds_status", L["lead_id"])
            if L["lead_status"] == "SQL":
                self.add("status_holds_stage", L["lead_id"])
        for st in sorted({L["lifecycle_stage"] for L in self.leads} - {"MQL", "SAL", "SQL", "Lead",
                                                                          "Attempting contact"}):
            self.add("undefined_stage_value", st)
        out["balance"] = self.balance()
        out["reassign"] = self.reassignment()
        out["handoff"] = self.handoffs()
        self.routing()
        return out

    def balance(self):
        hol = self.hol
        pool = {}
        for L in self.R:
            o = self.owners.get(L["owner"])
            if not o or o["role"] != "SDR" or not o["team"] or L["lead_id"] in self.owned_leads:
                continue
            if self.inactive_at(L["owner"], AS_OF_T):
                continue
            t = parse(L["assigned_at"])
            if ym(t) != ym(parse(L["mql_at"])):
                raise RuntimeError("assigned in another month")
            if o["away"]:
                a, b = (dt.date.fromisoformat(x) for x in o["away"].split(".."))
                if a <= t.date() <= b:
                    self.add("assigned_during_leave", L["lead_id"])
            pool.setdefault((o["team"], ym(t)), []).append(L)
        rows = []
        for (team, month), leads in sorted(pool.items()):
            y, m = int(month[:4]), int(month[5:])
            members = [o for o in self.owners.values() if o["team"] == team and o["role"] == "SDR"]
            w = {}
            for o in members:
                start = dt.date.fromisoformat(o["start_date"])
                away = tuple(dt.date.fromisoformat(x) for x in o["away"].split("..")) if o["away"] else None
                tot = avail = 0
                ramping = False
                for d in bdays(y, m, hol):
                    if d < start or (away and away[0] <= d <= away[1]):
                        continue
                    avail += 1
                    f = min(1.0, (d - start).days / RAMP_DAYS)
                    ramping |= f < 1
                    tot += f
                if avail:
                    w[o["owner"]] = (tot, avail, ramping)
            S = sum(v[0] for v in w.values())
            tiers = {"Hand-raiser": [L for L in leads if self.tier(L) == "Hand-raiser"],
                     "MQL": [L for L in leads if self.tier(L) == "MQL"]}
            for rep in sorted(w):
                got = [L for L in leads if L["owner"] == rep]
                exp = len(leads) * w[rep][0] / S
                row = {"team": team, "month": month, "rep": rep, "available_business_days": w[rep][1],
                       "ramping_in_period": "yes" if w[rep][2] else "no", "received": len(got),
                       "expected": safe_round(exp, 1), "ratio": safe_round(len(got) / exp, 2),
                       "verdict": self.verdict(len(got), exp)}
                for tier, col in (("Hand-raiser", "hand_raiser"), ("MQL", "mql")):
                    n = sum(self.tier(L) == tier for L in got)
                    row[col] = n
                    if not tiers[tier]:
                        row.update({f"{col}_expected": "", f"{col}_ratio": "", f"{col}_verdict": "no leads of this tier"})
                        continue
                    e = len(tiers[tier]) * w[rep][0] / S
                    v = self.verdict(n, e)
                    row.update({f"{col}_expected": safe_round(e, 1), f"{col}_ratio": safe_round(n / e, 2),
                                f"{col}_verdict": v})
                    if v in ("over", "under") and v != row["verdict"]:
                        self.add("uneven_distribution_by_tier", f"{team} / {rep} / {month} / {tier}")
                if row["verdict"] in ("over", "under"):
                    self.add("uneven_distribution", f"{team} / {rep} / {month}")
                rows.append(row)
        return rows

    @staticmethod
    def verdict(n, e):
        if e < MIN_EXP and n < MIN_EXP:
            return "too few to judge"
        r = n / e
        if min(abs(r - BAND[0]), abs(r - BAND[1])) < 0.01:
            raise RuntimeError(f"ratio {r} on the band edge")
        return "under" if r < BAND[0] else "over" if r > BAND[1] else "in band"

    def reassignment(self):
        ids = {L["lead_id"] for L in self.R}
        counted, noreason = set(), set()
        for h in self.hist:
            fk, tk = self.kind(h["from_owner"]), self.kind(h["to_owner"])
            if fk in ("blank", "default") or (fk == "sdr" and tk == "ae"):
                continue
            if h["lead_id"] not in ids:
                raise RuntimeError("history on a lead that is not routable")
            counted.add(h["lead_id"])
            if not h["reason"]:
                noreason.add(h["lead_id"])
        for i in sorted(noreason):
            self.add("reassigned_without_reason", i)
        # the wiki's denominator is leads routed in the period: a routable lead with no owner was never routed
        routed = {L["lead_id"] for L in self.R if L["owner"].strip()}
        return (len(counted), len(routed))

    def handoffs(self):
        hol = self.hol
        num = den = 0
        per = {}
        for m in self.meet:
            if m["outcome"] != "Held":
                continue
            held = parse(m["held_at"])
            acc, rej = parse(m["accepted_at"]), parse(m["rejected_at"])
            closed = bmin(held, AS_OF_T, hol) >= HANDOFF_BM
            if not (acc or rej or closed):
                continue
            den += 1
            s = per.setdefault(m["sdr"], {"held": 0, "accepted_in_window": 0, "accepted_late": 0, "rejected": 0,
                                          "no_decision": 0})
            s["held"] += 1
            if acc:
                bm = bmin(held, acc, hol)
                if abs(bm - HANDOFF_BM) < 5:
                    raise RuntimeError("handoff on the window edge")
                if bm <= HANDOFF_BM:
                    num += 1
                    s["accepted_in_window"] += 1
                else:
                    s["accepted_late"] += 1
                    self.add("handoff_accepted_late", m["meeting_id"])
            elif rej:
                s["rejected"] += 1
                if not m["reject_reason"]:
                    self.add("handoff_rejected_without_reason", m["meeting_id"])
            else:
                s["no_decision"] += 1
                self.add("handoff_without_decision", m["meeting_id"])
        if {m["sdr"] for m in self.meet} != set(per):
            raise RuntimeError("an SDR has meetings but none counted")
        return (num, den, per)

    def routing(self):
        rules = self.rules["rules"]
        for i, r in enumerate(rules):
            for e in rules[:i]:
                if all(k in r["if"] and r["if"][k] == v for k, v in e["if"].items()):
                    self.add("shadowed_rule", r["id"])
                    break
        for L in self.R:
            a, _ = self.match(L)
            facts = {"open_opportunity": bool(a and a["opportunity_owner"]), "customer": bool(a and a["customer"] == "yes"),
                     "owned_account": bool(a), "intent": L["intent"], "region": L["region"],
                     "hand_raiser": L["hand_raise"] == "yes"}
            rule = next((r for r in rules if all(facts[k] == v for k, v in r["if"].items())), None)
            if rule is None:
                raise RuntimeError("no rule matched")
            tgt = rule["assign"]
            o = self.owners.get(L["owner"])
            if tgt == "opportunity_owner":
                ok = L["owner"] == a["opportunity_owner"]
            elif tgt == "account_owner":
                ok = L["owner"] == a["owner"]
            elif tgt == "csm":
                ok = L["owner"] == a["csm"]
            elif tgt.startswith("team:"):
                ok = bool(o) and o["team"] == tgt[5:]
            else:
                raise RuntimeError(tgt)
            if not ok:
                self.add("routed_outside_spec", L["lead_id"])


# ---------------------------------------------------------------------------------------------
# write(): files, oracle, answer key
# ---------------------------------------------------------------------------------------------

def write(world, out, key, mk):
    g = Gen(world, mk)
    g.run()
    slug, d = g.slug, os.path.join(out, DIR)
    os.makedirs(d, exist_ok=True)
    leads = [{c: L[c] for c in LEAD_COLS} for L in g.leads]
    owner_cols = ["owner", "role", "team", "active", "start_date", "end_date", "weight", "away"]
    owners = [{c: o[c] for c in owner_cols} for o in g.owners]
    acc_cols = ["account_id", "account", "domain", "owner", "csm", "customer", "opportunity_owner"]
    meet_cols = ["meeting_id", "lead_id", "sdr", "ae", "held_at", "outcome", "accepted_at", "rejected_at",
                 "reject_reason", "amount", "currency", "booked_by"]
    meetings = [{c: m[c] for c in meet_cols} for m in g.meet]
    hist_cols = ["lead_id", "changed_at", "from_owner", "to_owner", "reason"]
    hist = [{c: h[c] for c in hist_cols} for h in g.hist]
    rules = g.rules()
    mk.write_csv(os.path.join(d, "leads.csv"), LEAD_COLS, leads)
    mk.write_csv(os.path.join(d, "owners.csv"), owner_cols, owners)
    mk.write_csv(os.path.join(d, "accounts.csv"), acc_cols, g.accounts)
    mk.write_csv(os.path.join(d, "meetings.csv"), meet_cols, meetings)
    mk.write_csv(os.path.join(d, "owner_history.csv"), hist_cols, hist)
    cfg = {"timezone": "UTC", "business_hours": {"start": "09:00", "end": "17:00", "days": [0, 1, 2, 3, 4]},
           "holidays": g.p["holidays"],
           "sla": {"hand_raiser": {"assign_minutes": 5, "touch_business_minutes": 60},
                   "mql": {"assign_minutes": None, "touch_business_minutes": 120}},
           "accept_window_hours": 24, "acceptance_target": 0.7, "disposition_days": 10,
           "handoff_accept_business_hours": 8, "ramp_months": 3, "balance_band": [0.8, 1.25],
           "personal_domains": PERSONAL_DOMAINS}
    for name, doc in (("config.json", cfg), ("routing_rules.json", rules)):
        with open(os.path.join(d, name), "w") as fh:
            json.dump(doc, fh, indent=2)
            fh.write("\n")

    o = Oracle(leads, owners, g.accounts, hist, meetings, rules, g.p["holidays"])
    e = o.run()
    register(g, o, e, out, key, mk)


def register(g, o, e, out, key, mk):
    slug, f = g.slug, DIR + "/"
    summary = f + "lead_lifecycle_summary.json"
    P = lambda name: f"{slug}-LL-{name}"
    J = lambda path, v: {"type": "json", "file": summary, "path": path, "op": "eq", "value": v}

    def table(name, file, on, columns, rows):
        path = f"expected_lead_lifecycle_{name}.csv"
        mk.write_csv(os.path.join(out, path), on + columns, [{k: r[k] for k in on + columns} for r in rows])
        return {"type": "csv_table", "file": f + file, "expected": path, "key": on if len(on) > 1 else on[0],
                "columns": columns}

    def subj(check):
        return sorted(x["subject"] for x in o.find if x["check"] == check)

    def has(check, ids):
        return [{"type": "csv_rows", "file": f + "findings.csv", "key": "subject", "ids": ids,
                 "where": {"check": check}}] if ids else []

    def lead_of(flag):
        return sorted(L["lead_id"] for L in g.leads if flag in L["_p"])

    seen = set()
    for x in o.find:
        k = (x["check"], x["subject"])
        if k in seen:
            raise RuntimeError(f"duplicate finding {k}")
        seen.add(k)
    counts = {}
    for x in o.find:
        counts[x["check"]] = counts.get(x["check"], 0) + 1
    R = o.R
    hr_n = sum(o.tier(L) == "Hand-raiser" for L in R)

    # 1. every routable lead's clocks and verdicts
    key.plant(P("timing"), SKILL, "every routable lead timed on both clocks",
              f"{len(R)} routable leads ({hr_n} hand-raisers), each with tier, owner, account match, wall-clock minutes to "
              "assignment and business minutes to first touch. Product sign-ups are not routable and must not be "
              "listed.",
              [table("timing", "lead_timing.csv", ["lead_id"],
                     ["tier", "owner", "team", "owner_state", "account", "match", "minutes_to_assign", "assign_verdict",
                      "business_minutes_to_touch", "touch_verdict"], o.timing)])

    # 2. speed to lead
    checks = []
    for tier, k in (("Hand-raiser", "hand_raiser"), ("MQL", "mql")):
        a = e["assign"][tier]
        checks.append(J(f"metrics.time_to_assignment.{k}.n", a["n"]))
        if a["median"] is not None:
            checks.append(J(f"metrics.time_to_assignment.{k}.median_minutes", a["median"]))
        if a["p90"] is not None:
            checks.append(J(f"metrics.time_to_assignment.{k}.p90_minutes", a["p90"]))
        t = e["touch"][tier]
        checks += [J(f"metrics.time_to_first_touch.{k}.n", t["n"]),
                   J(f"metrics.time_to_first_touch.{k}.within_sla.numerator", t["within"][0]),
                   J(f"metrics.time_to_first_touch.{k}.within_sla.denominator", t["within"][1])]
        if t["median"] is not None:
            checks.append(J(f"metrics.time_to_first_touch.{k}.median_business_minutes", t["median"]))
        if t["p90"] is not None:
            checks.append(J(f"metrics.time_to_first_touch.{k}.p90_business_minutes", t["p90"]))
    checks += [J("metrics.time_to_assignment.hand_raiser.within_sla.numerator", e["assign_within"][0]),
               J("metrics.time_to_assignment.hand_raiser.within_sla.denominator", e["assign_within"][1])]
    slow, sa = subj("slow_first_touch"), subj("slow_assignment")
    decoys = lead_of("touch60") + lead_of("assign5") + lead_of("weekend_ok") + lead_of("holiday_decoy")
    t60, a5 = lead_of("touch60"), lead_of("assign5")
    key.plant(P("speed"), SKILL, "slow speed to lead for hand-raisers, against the SLA",
              f"{len(slow)} leads past the first-touch SLA (late touches, a Saturday hand-raise answered Monday "
              f"afternoon, automated sends only, untouched unassigned leads) and {len(sa)} hand-raiser(s) routed after "
              f"more than 5 minutes. Boundary: {t60[0]} touched at exactly 60 business minutes and {a5[0]} assigned at "
              "exactly 5 minutes are inside; a Saturday hand-raise answered 09:40 Monday is 40 business minutes"
              + ("; a hand-raise at 16:30 the day before Thanksgiving answered 09:20 the day after is 50" if
                 lead_of("holiday_decoy") else "") + ".",
              checks + [{"type": "csv_absent", "file": f + "findings.csv", "key": "subject", "ids": decoys,
                         "where": {"check": "slow_first_touch"}},
                        {"type": "csv_absent", "file": f + "findings.csv", "key": "subject", "ids": a5,
                         "where": {"check": "slow_assignment"}}],
              sorted(set(slow + sa)))

    # 3. unassigned
    un = subj("unassigned_lead")
    key.plant(P("unassigned"), SKILL, "routable leads with no working owner",
              f"{len(un)} of {len(R)} routable leads sit with a queue, an integration user, nobody, or a rep who left "
              "(open leads judged now)."
              + (f" The departed rep's {g.p['departed']['closed']} closed leads were assigned while they worked here and "
                 "are not unassigned." if g.departed else ""),
              [J("metrics.unassigned_lead_rate.numerator", e["unassigned"][0]),
               J("metrics.unassigned_lead_rate.denominator", e["unassigned"][1])]
              + [{"type": "csv_absent", "file": f + "findings.csv", "key": "subject",
                  "ids": lead_of("departed_closed"), "where": {"check": "unassigned_lead"}}] * bool(g.departed), un)

    # 4. owned accounts
    mis = subj("owned_account_misrouted")
    high = sorted(x["subject"] for x in o.find if x["check"] == "owned_account_misrouted" and x["severity"] == "high")
    med = sorted(set(mis) - set(high))
    ok_ids = lead_of("owned_ok") + lead_of("owned_expansion_ok") + lead_of("owned_email_only") + lead_of("personal")
    key.plant(P("owned"), SKILL, "leads at owned or customer accounts routed to the wrong owner",
              f"{len(mis)} misrouted: {len(high)} with an SDR (high), {len(med)} with another AE (medium)"
              + ("; one matched through a subdomain" if lead_of("owned_subdomain") else "")
              + ("; one expansion lead at a customer sent to the AE instead of the CSM" if lead_of(
                  "owned_expansion_to_ae") else "")
              + ". Not misrouted: leads with the account's AE"
              + (", an expansion lead with the CSM" if lead_of("owned_expansion_ok") else "")
              + (", a personal-email lead naming an owned company (not matched by name)" if lead_of("personal") else "")
              + ".",
              has("owned_account_misrouted", mis)
              + [{"type": "csv_rows", "file": f + "findings.csv", "key": "subject", "ids": high,
                  "where": {"check": "owned_account_misrouted", "severity": "high"}}] * bool(high)
              + [{"type": "csv_rows", "file": f + "findings.csv", "key": "subject", "ids": med,
                  "where": {"check": "owned_account_misrouted", "severity": "medium"}}] * bool(med)
              + [{"type": "csv_absent", "file": f + "findings.csv", "key": "subject", "ids": ok_ids,
                  "where": {"check": "owned_account_misrouted"}}], mis)

    # 5. acceptance
    acc, dec = e["acceptance"]
    bm = e["by_month"]
    nd, rnr = subj("mql_no_decision"), subj("rejected_without_reason")
    key.plant(P("acceptance"), SKILL, "MQLs never accepted or rejected; acceptance and rejection by month",
              f"Acceptance {acc}/{dec}; {len(nd)} MQLs past 24 hours with no decision, {len(rnr)} rejected with no "
              "reason; " + ", ".join(f"{m}: {v[1]}/{v[0]} rejected" for m, v in sorted(bm.items()))
              + (". Rejection is above 30% in October and November, two months running, and acceptance is under 70%"
                 if counts.get("rejection_alarm") else "")
              + f". {lead_of('inside_window')[0]} is still inside its 24-hour window and is left out.",
              [J("metrics.mql_acceptance_rate.numerator", acc), J("metrics.mql_acceptance_rate.denominator", dec)]
              + [{"type": "json_list", "file": summary, "path": "acceptance.by_month", "match": {"month": m},
                  "field": fld, "op": "eq", "value": v[i]} for m, v in sorted(bm.items())
                 for i, fld in ((0, "decided"), (1, "rejected"))]
              + [{"type": "csv_absent", "file": f + "findings.csv", "key": "subject", "ids": lead_of("inside_window"),
                  "where": {"check": "mql_no_decision"}}], sorted(set(nd + rnr)))

    # 6. disposition
    num, num_r, den = e["disposition"]
    nodisp, exnr, nur = subj("no_disposition_by_day_n"), subj("exit_without_reason"), subj("nurture_without_path_back")
    b = lead_of("day10_closed") + lead_of("day10_open")
    key.plant(P("disposition"), SKILL, "accepted leads with no outcome by day 10",
              f"Coverage {num}/{den}, {num_r}/{den} counting only exits with a reason. {len(nodisp)} accepted leads have "
              f"no SQL or exit by day 10 (late outcomes included), {len(exnr)} exits have no reason, {len(nur)} nurture "
              "leads lack a reason or return date."
              + (f" Boundary: {b[0]} was accepted exactly 10 days before the as-of moment (window closed, counted) and "
                 f"{b[1]} one minute later (still open, left out)." if b else ""),
              [J("metrics.lead_disposition_coverage.numerator", num),
               J("metrics.lead_disposition_coverage.denominator", den),
               J("metrics.lead_disposition_coverage_with_reason.numerator", num_r),
               J("metrics.lead_disposition_coverage_with_reason.denominator", den)]
              + [{"type": "csv_absent", "file": f + "findings.csv", "key": "subject", "ids": b[1:],
                  "where": {"check": "no_disposition_by_day_n"}}] * bool(b), sorted(set(nodisp + exnr + nur)))

    # 7. distribution balance
    ud, udt, leave = subj("uneven_distribution"), subj("uneven_distribution_by_tier"), subj("assigned_during_leave")
    what = {"quillmesh": "In October one SDR Americas rep gets twice the hand-raisers and makes the total even with "
                         "fewer MQLs: even overall, uneven by tier.",
            "brackenfold": "In October and November one SDR DACH rep gets about 1.7 times a fair share.",
            "pebbleward": "A rep who started on 1 October gets an equal share while still ramping: the rotation ignores "
                          "ramp.",
            "tallowfin": "One SDR North America rep is on leave 12-16 October (their expected share drops) and still "
                         "gets a lead on 14 October.",
            "corvaneth": "Even: every rep within the band.",
            "sorrelhaze": "Two SDRs, even: a small team gets a note, and the ratios are still worked out."}[slug]
    cols = ["available_business_days", "ramping_in_period", "received", "expected", "ratio", "hand_raiser", "mql",
            "verdict", "hand_raiser_expected", "hand_raiser_ratio", "hand_raiser_verdict", "mql_expected", "mql_ratio",
            "mql_verdict"]
    key.plant(P("balance"), SKILL, "lead distribution balance per team, month and tier",
              what + f" {len(ud)} rep-months out of band overall, {len(udt)} more by tier"
              + (f", {len(leave)} lead assigned during leave" if leave else "") + ".",
              [table("balance", "rep_balance.csv", ["team", "month", "rep"], cols, e["balance"])],
              sorted(set(ud + udt + leave)))

    # 8. reassignment
    rn, rd = e["reassign"]
    rwr = subj("reassigned_without_reason")
    key.plant(P("reassign"), SKILL, "lead reassignment rate" + (", high" if rn / rd > 0.1 else ""),
              f"{rn} of {rd} routed leads (routable, with an owner) changed owner outside a planned SDR-to-AE handoff, {len(rwr)} with no "
              "reason. Queue-to-rep first assignments and SDR-to-AE handoffs are in the history and are not counted.",
              [J("metrics.lead_reassignment_rate.numerator", rn), J("metrics.lead_reassignment_rate.denominator", rd)],
              rwr)

    # 9. SDR handoffs
    hn, hd, per = e["handoff"]
    hl, hr_, hnd = subj("handoff_accepted_late"), subj("handoff_rejected_without_reason"), subj("handoff_without_decision")
    inside = [m["meeting_id"] for m in g.meet if m["_kind"] == "inside"]
    hand_rows = [dict(sdr=k, **v) for k, v in sorted(per.items())]
    key.plant(P("handoff"), SKILL, "SDR meetings the AE accepted within 8 working hours" +
              (", with one AE rejecting many" if g.p.get("ae_rejects") else ""),
              f"Conversion {hn}/{hd}: {len(hl)} accepted late, {len(hr_)} rejected with no reason, {len(hnd)} with no "
              "decision after the window. No-shows are left out"
              + (f"; {inside[0]} is still inside its window and is left out" if inside else "") + ".",
              [J("metrics.sdr_meeting_conversion_rate.numerator", hn),
               J("metrics.sdr_meeting_conversion_rate.denominator", hd),
               table("handoffs", "sdr_handoffs.csv", ["sdr"],
                     ["held", "accepted_in_window", "accepted_late", "rejected", "no_decision"], hand_rows)],
              sorted(set(hl + hr_ + hnd)))

    # 10. the whole findings file: every finding, none missing and none extra
    rows = [{"check": x["check"], "subject": x["subject"], "severity": x["severity"]} for x in o.find]
    rows.sort(key=lambda r: (r["check"], r["subject"]))
    extra = []
    if g.p.get("plg"):
        extra.append(J("lenses.signups_owned_by_reps_without_mql", lead_of("signup_owned")))
    key.plant(P("findings"), SKILL, "every finding in findings.csv, none missing and none extra",
              "; ".join(f"{k} {v}" for k, v in sorted(counts.items())) + ". Routing: leads whose owner differs from "
              "the first matching rule (unassigned and misrouted leads)"
              + (f", and rule {subj('shadowed_rule')[0]} can never fire under the region rule before it"
                 if subj("shadowed_rule") else "")
              + (". Stage holds a status word, status holds a stage name, and an unknown stage value"
                 if subj("stage_holds_status") else "") + ". No other finding should fire.",
              [table("findings", "findings.csv", ["check", "subject"], ["severity"], rows)] + extra)
