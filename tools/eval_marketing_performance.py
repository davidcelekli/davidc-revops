"""Eval data and answer keys for revops-marketing-performance, for the six simulated companies.

Opportunities are the world's deals (same IDs, accounts, amounts, dates and outcomes). The world's lead source goes in
the channel column and a fixed-list sourced-by value beside it (marketing, SDR, AE, partner, product, customer), so the
two fields stay apart. Field history, leads, campaign touches, monthly spend, revenue, customer revenue and sign-ups
come from this module's own random stream. Every expected value is worked out here from the skill's
references/method.md, over the whole written file. Called by tools/make_eval_data.py.
"""

import datetime as dt
import json
import math
import os
import random
import statistics

SKILL = "revops-marketing-performance"
DIR = "marketing-performance"

FIXED = ("marketing", "sdr", "ae", "partner", "product", "customer")
# world lead source -> (sourced-by value, channel); Inbound gets its channel from the plan below
SRC = {"Product signup": ("Product", "Product"), "Outbound": ("SDR", "Outbound"),
       "Partner": ("Partner", "Partner referral"), "Event": ("Marketing", "Events"),
       "Webinar": ("Marketing", "Webinar"), "Inbound": ("Marketing", None),
       "Referral": ("Customer", "Customer referral"), "Founder network": ("AE", "Founder network")}
CAMPAIGNS = {"Paid search": ["brand terms", "competitor terms"], "Paid social": ["ops guide", "survey report"],
             "Organic": ["blog", "comparison page"], "Webinar": ["spring clinic", "autumn clinic"],
             "Events": ["regional summit", "partner day"], "Email nurture": ["welcome series", "re-engage"]}
REASONS = ["not a fit", "no budget", "student or job seeker", "competitor", "no interest", "duplicate", "timing"]

# Per company: what is planted. payback = target payback months by segment (set well away from the 12/18/24 targets),
# gm = config gross margin, cogs = measured margin in the revenue file (None: no COGS column).
PLAN = {
    "quillmesh": {
        "inbound": None, "leads": True, "touches": True, "signups": True, "custrev": False,
        "link": {"Product": 0.3}, "tconv": 0.75, "reject": 0.15,
        "changed": [("won", "Product", "Partner")], "set_late": 0, "at_creation": True, "case_decoy": False,
        "channel_decoy": True, "mixes": [], "blanks": 0,
        "score": "clean", "most_leads": "top",
        "payback": {"SMB": 9.0, "Mid-market": 22.0, "Enterprise": 15.0}, "gm": 0.80, "cogs": None,
        "magic": 1.1, "mkt_ratio": 0.30, "touch_first": "Webinar", "touch_last": "Events",
        "touch_channels": ["Webinar", "Events", "Email nurture", "Paid search"],
        "programme": ["Webinar", "Events", "Paid search"],
        "pqa_conv": 30, "pqa_open": 40, "pqa_never": 0.0, "paying": 1, "workspaces": 380, "entry_model": "freemium",
    },
    "tallowfin": {
        "inbound": {"weights": {"Paid search": 0.4, "Organic": 0.35, "Paid social": 0.25}, "exact": ("Paid social", 10)},
        "leads": True, "touches": True, "signups": False, "custrev": True,
        "link": {}, "tconv": 0.38, "reject": 0.15,
        "changed": [], "set_late": 1, "at_creation": True, "case_decoy": False, "channel_decoy": False,
        "mixes": ["Webinar", "List import"], "blanks": 6,
        "score": "clean", "most_leads": "top",
        "payback": {"Mid-market": 14.0, "Enterprise": 29.0}, "gm": None, "cogs": 0.72,
        "magic": 0.6, "mkt_ratio": 0.09, "touch_first": "Paid search", "touch_last": "Webinar",
        "touch_channels": ["Paid search", "Paid social", "Organic", "Webinar", "Events", "Email nurture"],
        "programme": ["Paid search", "Paid social", "Organic", "Events"],
    },
    "corvaneth": {
        "inbound": {"weights": {"Paid search": 0.35, "Organic": 0.5, "Paid social": 0.15}},
        "leads": True, "touches": True, "signups": False, "custrev": False,
        "link": {}, "tconv": 0.65, "reject": 0.06, "exact70": "Events", "small29": "Paid social",
        "changed": [("open", "SDR", "Marketing")], "set_late": 0, "at_creation": False, "case_decoy": True,
        "channel_decoy": False, "mixes": [], "blanks": 4,
        "score": "reversed", "most_leads": "top",
        "payback": {"Mid-market": 12.5, "Enterprise": 17.0}, "gm": 0.70, "cogs": 0.73,
        "magic": 0.5, "mkt_ratio": 0.05, "touch_first": "Events", "touch_last": "Webinar",
        "touch_channels": ["Paid search", "Organic", "Webinar", "Events", "Email nurture"],
        "programme": ["Paid search", "Organic", "Events"],
    },
    "brackenfold": {
        "inbound": {"weights": {"Paid search": 0.35, "Organic": 0.35, "Paid social": 0.30},
                    "bias": {"Paid social": {"won": 0.06, "lost": 0.62, "open": 0.4}}},
        "leads": True, "touches": True, "signups": False, "custrev": False,
        "link": {}, "tconv": 0.75, "reject": 0.14, "reject_channel": {"Paid social": 0.55}, "exact30": True,
        "changed": [("won", "Partner", "Marketing")], "set_late": 0, "at_creation": False, "case_decoy": False,
        "channel_decoy": True, "mixes": [], "blanks": 0,
        "score": "clean", "most_leads": "Paid social",
        "payback": {"Mid-market": 23.0, "Enterprise": 19.0}, "gm": None, "cogs": 0.66,
        "magic": 0.8, "mkt_ratio": 0.12, "touch_first": "Paid social", "touch_last": "Events",
        "touch_channels": ["Paid search", "Paid social", "Organic", "Webinar", "Events"],
        "programme": ["Paid search", "Paid social", "Organic", "Events"],
    },
    "pebbleward": {
        "inbound": {"weights": {"Paid search": 0.45, "Organic": 0.3, "Paid social": 0.25}},
        "leads": True, "touches": True, "signups": True, "custrev": False,
        "link": {"Product": 0.3}, "tconv": 0.75, "reject": 0.08, "reject_late": ("2026-07", 0.42),
        "changed": [], "set_late": 0, "at_creation": True, "case_decoy": False, "channel_decoy": False,
        "mixes": ["Paid social"], "blanks": 0,
        "score": "clean", "most_leads": "top",
        "payback": {"SMB": 16.0, "Mid-market": 11.0}, "gm": 0.82, "cogs": None,
        "magic": 1.3, "mkt_ratio": 0.25, "touch_first": "Paid social", "touch_last": "Email nurture",
        "touch_channels": ["Paid search", "Paid social", "Organic", "Email nurture"],
        "programme": ["Paid search", "Paid social", "Organic"],
        "pqa_conv": 30, "pqa_open": 40, "pqa_never": 0.4, "paying": 2, "workspaces": 380, "entry_model": "freemium",
    },
    "sorrelhaze": {
        "inbound": {"weights": {"Website": 1.0}},
        "leads": False, "touches": False, "signups": False, "custrev": False,
        "changed": [("won", "AE", "Customer")], "set_late": 0, "at_creation": False, "case_decoy": False,
        "channel_decoy": False, "mixes": [], "blanks": 2,
        "payback": {None: 20.0}, "gm": None, "cogs": None, "size_gm": 0.6,
        "magic": 0.4, "mkt_ratio": 0.06, "programme": ["Website"],
    },
}

QUARTERS = ["2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"]


def ym(d):
    return f"{d.year}-{d.month:02d}"


def month_list(a, b):
    out, (y, m) = [], (int(a[:4]), int(a[5:]))
    while f"{y}-{m:02d}" <= b:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def q_of_month(m):
    return f"{m[:4]}-Q{(int(m[5:]) - 1) // 3 + 1}"


def q_months(q):
    y, n = int(q[:4]), int(q[-1])
    return [f"{y}-{3 * n - 2 + i:02d}" for i in range(3)]


def prev_q(q):
    y, n = int(q[:4]), int(q[-1])
    return f"{y - (n == 1)}-Q{(n - 2) % 4 + 1}"


def half_tie(v, places):
    """True when v sits on a rounding half-point at `places` decimals (the skill and Python could differ)."""
    s = v * 10 ** places
    return abs(abs(s - math.floor(s)) - 0.5) < 1e-6


def rnd(v, places):
    return "?" if half_tie(v, places) else round(v, places)


def pct1(x, n):
    return "" if not n else rnd(100.0 * x / n, 1)


def ts(d, h, mi=0):
    return dt.datetime(d.year, d.month, d.day) + dt.timedelta(hours=h, minutes=mi)


def tss(t):
    return t.strftime("%Y-%m-%dT%H:%M:00")


def command(spec, base, slug):
    p, b = PLAN[slug], f"{base}/{DIR}"
    cmd = (f"python3 skills/revops-marketing-performance/scripts/marketing_performance.py "
           f"--opportunities {b}/opportunities.csv --history {b}/source_history.csv")
    if p["touches"]:
        cmd += f" --touches {b}/touches.csv"
    cmd += f" --spend {b}/spend.csv --revenue {b}/revenue.csv"
    if p["custrev"]:
        cmd += f" --customer-revenue {b}/customer_revenue.csv"
    if p["leads"]:
        cmd += f" --leads {b}/leads.csv"
    if p["signups"]:
        cmd += f" --signups {b}/signups.csv"
    return cmd + f" --config {b}/config.json --as-of 2026-11-30 --out out/evals/{slug}/{DIR}"


def write(world, out, key, mk):
    Gen(world, out, key, mk).run()


class Gen:
    def __init__(self, world, out, key, mk):
        self.w, self.out, self.key, self.mk = world, out, key, mk
        self.spec = world["spec"]
        self.slug = self.spec["slug"]
        self.p = PLAN[self.slug]
        self.rng = random.Random(f"{self.slug}:marketing-performance:{world['seed']}")
        self.d = os.path.join(out, DIR)
        self.cur = self.spec["currency"]
        self.AS_OF = mk.AS_OF
        self.P0, self.P1 = dt.date(2025, 11, 1), dt.date(2026, 10, 31)
        self.used = set()           # opportunity ids used by a plant here
        self.edges = []             # (record, why) for the edge-case plant
        self.edge_mql = []          # mql_acceptance.csv rows set on a boundary

    def days(self, n):
        return dt.timedelta(days=n)

    # ------------------------------------------------------------------ opportunities and credit
    def build_opps(self):
        w, rng, p = self.w, self.rng, self.p
        recs = []
        for o in sorted(w["opps"], key=lambda o: o["id"]):
            sb, ch = SRC[o["source"]]
            recs.append({"id": o["id"], "account": w["acc_by_id"][o["account"]]["name"], "acc_id": o["account"],
                         "created": o["created"], "close": o["close_date"], "status": o["status"],
                         "amount": int(o["amount"]), "segment": o["segment"], "type": "New business",
                         "sb": sb, "orig": sb, "ch": ch, "at": sb})
        self.opps = recs
        self.by_id = {r["id"]: r for r in recs}
        self.by_acc = {}
        for r in recs:
            self.by_acc.setdefault(r["account"], []).append(r)
        # Inbound channel
        inb = [r for r, o in zip(recs, sorted(w["opps"], key=lambda o: o["id"])) if o["source"] == "Inbound"]
        plan = p["inbound"]
        if plan:
            names = sorted(plan["weights"])
            wts = [plan["weights"][n] for n in names]
            exact = plan.get("exact")
            fixed = set()
            if exact:
                closed = [r for r in inb if self.in_period(r) and r["status"] != "open"]
                fixed = {r["id"] for r in rng.sample(closed, exact[1])}
            for r in inb:
                if exact and self.in_period(r):
                    if r["id"] in fixed:
                        r["ch"] = exact[0]
                        continue
                    if r["status"] != "open":
                        rest = [n for n in names if n != exact[0]]
                        r["ch"] = rng.choices(rest, [plan["weights"][n] for n in rest])[0]
                        continue
                if plan.get("bias") and self.in_period(r):
                    (bch, probs), = plan["bias"].items()
                    if rng.random() < probs[r["status"]]:
                        r["ch"] = bch
                    else:
                        rest = [n for n in names if n != bch]
                        r["ch"] = rng.choices(rest, [plan["weights"][n] for n in rest])[0]
                    continue
                r["ch"] = rng.choices(names, wts)[0]
        self.history = []

    def in_period(self, r):
        return self.P0 <= r["created"] <= self.P1

    def pick(self, cond, n=1):
        pool = [r for r in self.opps if r["id"] not in self.used and self.in_period(r) and cond(r)]
        got = sorted(self.rng.sample(pool, n), key=lambda r: r["id"])
        for g in got:
            self.used.add(g["id"])
        return got

    def plant_credit(self):
        p, rng, A = self.p, self.rng, self.AS_OF
        self.changed, self.set_late, self.decoys = [], [], []
        for status, old, new in p["changed"]:
            if status == "won":
                # rewritten after the deal was won: the change is dated after the close date
                r, = self.pick(lambda r: r["status"] == "won" and r["sb"] == old and
                               (A - r["close"]).days > 40 and (r["close"] - r["created"]).days >= 3)
                when = r["close"] + self.days(rng.randint(8, 30))
            else:
                r, = self.pick(lambda r: r["status"] == status and r["sb"] == old and (A - r["created"]).days > 60)
                when = r["created"] + self.days(rng.randint(20, 50))
            r["sb"], r["orig"], r["at"] = new, old, old
            self.history.append({"opportunity_id": r["id"], "field": "Sourced By", "old_value": old, "new_value": new,
                                 "changed_at": tss(ts(when, rng.randint(9, 17), rng.choice([0, 15, 30, 45]))) + "Z",
                                 "changed_by": "partner.ops" if new == "Partner" else "mops.admin"})
            self.changed.append(r)
        for _ in range(p["set_late"]):
            r, = self.pick(lambda r: r["sb"] == "Marketing" and r["status"] != "won" and (A - r["created"]).days > 30)
            r["orig"], r["at"] = "", ""
            # two days after creation, a date with no time: past the one-day grace on any reading
            self.history.append({"opportunity_id": r["id"], "field": "Sourced By", "old_value": "",
                                 "new_value": r["sb"], "changed_at": (r["created"] + self.days(2)).isoformat(),
                                 "changed_by": "mops.admin"})
            self.set_late.append(r)
            self.edges.append((r["id"], "sourced-by first filled two days after creation: set late, flagged"))
        if p["at_creation"]:
            r, = self.pick(lambda r: r["sb"] == "Marketing")
            r["orig"] = ""
            self.history.append({"opportunity_id": r["id"], "field": "Sourced By", "old_value": "",
                                 "new_value": r["sb"], "changed_at": (r["created"] + self.days(1)).isoformat(),
                                 "changed_by": "lead.router"})
            self.decoys.append(r)
            self.edges.append((r["id"], "sourced-by filled one day after creation: inside the one-day grace, "
                                        "set at creation, not flagged"))
        if p["case_decoy"]:
            r, = self.pick(lambda r: r["sb"] == "Marketing")
            r["orig"] = "marketing "
            self.decoys.append(r)
        if p["channel_decoy"]:
            r, = self.pick(lambda r: r["ch"] in ("Paid search", "Organic", "Webinar", "Events"))
            new = "Organic" if r["ch"] != "Organic" else "Paid search"
            self.history.append({"opportunity_id": r["id"], "field": "Channel", "old_value": new,
                                 "new_value": r["ch"], "changed_at": tss(ts(r["created"] + self.days(5), 11)) + "Z",
                                 "changed_by": "mops.admin"})
            self.decoys.append(r)
        self.mixed = []
        for v in p["mixes"]:
            r, = self.pick(lambda r: r["sb"] == "Marketing")
            r["sb"] = r["orig"] = r["at"] = v
            self.mixed.append(r)
        self.blank = []
        for _ in range(p["blanks"]):
            r, = self.pick(lambda r: r["sb"] in ("Marketing", "SDR"))
            r["sb"] = r["orig"] = r["at"] = ""
            self.blank.append(r)

    @staticmethod
    def cat(v):
        v = " ".join(v.split()).lower()
        if not v:
            return "not recorded"
        return v if v in FIXED else "not mapped"

    # ------------------------------------------------------------------ expected: sourced pipeline
    def expect_sourced(self):
        per = [r for r in self.opps if self.in_period(r)]
        self.period = per
        rows = []
        groups = [("all", "", per)]
        for q in sorted({self.mk.quarter_of(r["created"]) for r in per}):
            groups.append(("quarter", q, [r for r in per if self.mk.quarter_of(r["created"]) == q]))
        for s in sorted({r["segment"] for r in per}):
            groups.append(("segment", s, [r for r in per if r["segment"] == s]))
        for grain, k, rs in groups:
            tot_n, tot_v = len(rs), sum(r["amount"] for r in rs)
            for c in FIXED + ("not mapped", "not recorded"):
                mine = [r for r in rs if self.cat(r["at"]) == c]
                if not mine:
                    continue
                v = sum(r["amount"] for r in mine)
                rows.append({"grain": grain, "period_or_segment": k, "sourced_by": c, "opportunities": len(mine),
                             "count_share": round(len(mine) / tot_n, 6), "value": v,
                             "value_share": round(v / tot_v, 6) if tot_v else "?",
                             "won_value": sum(r["amount"] for r in mine if r["status"] == "won")})
        self.sourced_rows = rows

    # ------------------------------------------------------------------ channels
    def channel_stats(self):
        st = {}
        for r in self.period:
            s = st.setdefault(r["ch"], {"opps": 0, "pipe": 0, "won": [], "lost": 0})
            s["opps"] += 1
            s["pipe"] += r["amount"]
            if r["status"] == "won":
                s["won"].append(r)
            elif r["status"] == "lost":
                s["lost"] += 1
        for ch, s in st.items():
            nw = len(s["won"])
            s["closed"] = nw + s["lost"]
            s["ranked"] = s["closed"] >= 10
            s["avg"] = sum(r["amount"] for r in s["won"]) / nw if nw else None
            s["med"] = statistics.median([(r["close"] - r["created"]).days for r in s["won"]]) if nw else None
            s["index"] = (nw / s["closed"]) * s["avg"] / s["med"] if nw and s["med"] else 0.0
        ranked = sorted([c for c in st if st[c]["ranked"]], key=lambda c: -st[c]["index"])
        idx = [st[c]["index"] for c in ranked]
        assert all(a > 1.02 * b for a, b in zip(idx, idx[1:]) if b) and idx.count(0.0) <= 1, (self.slug, "index", ranked, idx)
        assert all(st[c]["med"] > 0 for c in ranked if st[c]["won"]), (self.slug, "zero cycle")
        for i, c in enumerate(ranked):
            st[c]["rank"] = i + 1
        self.ch, self.ranked = st, ranked

    # ------------------------------------------------------------------ leads
    def gen_leads(self):
        p, rng, A = self.p, self.rng, self.AS_OF
        band = (dt.date(2026, 8, 30), dt.date(2026, 9, 3))   # keeps every acceptance clear of the 90-day line
        leads = []
        chans = sorted({r["ch"] for r in self.period})
        months = month_list("2025-11", "2026-10")
        for r in sorted(self.period, key=lambda r: r["id"]):
            if rng.random() >= p["link"].get(r["ch"], 0.8):
                continue
            acc = ts(r["created"] - self.days(rng.randint(1, 25)), rng.randint(9, 17), rng.choice([0, 20, 40]))
            mql = acc - dt.timedelta(hours=rng.randint(2, 40))
            cre = mql - dt.timedelta(days=rng.randint(0, 14), hours=rng.randint(0, 5))
            if not (self.P0 <= mql.date() <= self.P1) or band[0] <= acc.date() <= band[1]:
                continue
            leads.append({"account": r["account"], "channel": r["ch"], "created": cre, "mql": mql, "acc": acc,
                          "rej": None, "reason": "", "score": self.score(r), "opp": r["id"]})
        self.linked_n = len(leads)
        reject = p["reject"]

        def rej_rate(ch, m):
            if p.get("reject_late") and m >= p["reject_late"][0]:
                return p["reject_late"][1]
            return p.get("reject_channel", {}).get(ch, reject)

        def mql_in(m):
            y, mo = int(m[:4]), int(m[5:])
            while True:
                d = dt.date(y, mo, rng.randint(1, 28))
                t = ts(d, rng.randint(8, 18), rng.choice([0, 10, 30, 50]))
                a = t + dt.timedelta(hours=rng.randint(2, 30))
                if not (band[0] <= a.date() <= band[1]):
                    return t, a

        def unlinked(ch, m, kind):
            t, a = mql_in(m)
            lead = {"account": "", "channel": ch, "created": t - dt.timedelta(days=rng.randint(0, 14)), "mql": t,
                    "acc": None, "rej": None, "reason": "", "score": rng.randint(1, 99), "opp": ""}
            if kind == "acc":
                lead["acc"] = a
            elif kind == "rej":
                lead["rej"] = a
                lead["reason"] = rng.choice(REASONS)
            return lead

        L = {}
        for x in leads:
            L[(x["channel"], ym(x["mql"]))] = L.get((x["channel"], ym(x["mql"])), 0) + 1
        t = p["tconv"]
        for ch in chans:
            ca = cr = 0.0
            for m in months:
                n = L.get((ch, m), 0)
                ea = n * (1 - t) / t + ca
                au = int(ea)
                ca = ea - au
                r = rej_rate(ch, m)
                er = (n + au) * r / (1 - r) + cr
                rj = int(er)
                cr = er - rj
                for _ in range(au):
                    leads.append(unlinked(ch, m, "acc"))
                for _ in range(rj):
                    leads.append(unlinked(ch, m, "rej"))
                if n + au + rj and rng.random() < 0.25:
                    leads.append(unlinked(ch, m, "none"))
        # exact boundaries; the extra MQLs go to the busiest months, so no month's rejection share jumps
        vol = {}
        for x in leads:
            vol[ym(x["mql"])] = vol.get(ym(x["mql"]), 0) + 1
        busy = sorted(months, key=lambda m: (-vol.get(m, 0), m))[:8]
        if p.get("exact70"):
            ch = p["exact70"]
            mine = [x for x in leads if x["channel"] == ch]
            a = sum(x["acc"] is not None for x in mine)
            while a % 7 or a * 3 // 7 < sum(x["rej"] is not None for x in mine):
                leads.append(unlinked(ch, busy[a % 8], "acc"))
                a += 1
            need = a * 3 // 7 - sum(x["rej"] is not None for x in mine)
            for i in range(need):
                leads.append(unlinked(ch, busy[i % 8], "rej"))
            self.edge_mql.append(("channel", ch))
            self.edges.append((f"channel {ch}", f"MQL acceptance exactly 70% ({a} of {a + a * 3 // 7}): at the "
                                                "target, not below it, so no finding"))
        if p.get("small29"):
            ch = p["small29"]
            mine = [x for x in leads if x["channel"] == ch]
            leads = [x for x in leads if x["channel"] != ch or x["opp"] or x["acc"] is None and x["rej"] is None]
            a = sum(x["acc"] is not None for x in leads if x["channel"] == ch)
            assert a <= 15, (self.slug, "small29", a)
            while a < 14:
                leads.append(unlinked(ch, busy[a % 8], "acc"))
                a += 1
            for i in range(29 - a):
                leads.append(unlinked(ch, busy[i % 8], "rej"))
            self.edge_mql.append(("channel", ch))
            self.edges.append((f"channel {ch}", f"29 decided MQLs, {a} accepted ({100 * a / 29:.1f}%): below the "
                                                "target but a small sample (under 30), so no finding"))
        if p.get("exact30"):
            # one month exactly at 30% rejected (not above), the next above it, the one after well under; the extra
            # MQLs are spread over the channels other than the planted one
            spread = [c for c in chans if c not in p.get("reject_channel", {})]
            k = 0
            for m, share in (("2026-02", 0.30), ("2026-03", 0.36)):
                mine = [x for x in leads if ym(x["mql"]) == m]
                a = sum(x["acc"] is not None for x in mine)
                rj = sum(x["rej"] is not None for x in mine)
                while share == 0.30 and (a % 7 or a * 3 // 7 < rj):
                    leads.append(unlinked(spread[k % len(spread)], m, "acc"))
                    a, k = a + 1, k + 1
                want = a * 3 // 7 if share == 0.30 else math.ceil(share * a / (1 - share))
                for _ in range(want - rj):
                    leads.append(unlinked(spread[k % len(spread)], m, "rej"))
                    k += 1
            self.edges.append(("month 2026-02", "rejection share exactly 30%: not above the trigger, so with "
                                                "2026-03 above it there is one month above, not two running"))
            self.edge_mql += [("month", "2026-02"), ("month", "2026-03")]
        self.leads = leads

    def score(self, r):
        rng = self.rng
        if self.p.get("score") == "reversed":
            if r["status"] == "won":
                return rng.randint(42, 62)
            if r["status"] == "lost":
                return rng.choice([rng.randint(5, 36), rng.randint(66, 99)])
            return rng.randint(5, 99)
        if r["status"] == "won":
            return rng.randint(62, 99)
        if r["status"] == "lost":
            return rng.randint(5, 66)
        return rng.randint(5, 99)

    def pad_leads(self):
        """Raw (never MQL) leads, so the channel with the most leads is the one the plan wants."""
        rng = self.rng
        chans = sorted(self.ch)
        for ch in chans:
            n = sum(x["channel"] == ch and x["mql"] is not None for x in self.leads)
            for _ in range(int(n * rng.uniform(0.6, 1.4)) + 3):
                self.leads.append(self.raw(ch))
        # three leads created before the period: in the file, not in the lead counts
        for ch in rng.sample(chans, min(3, len(chans))):
            d = dt.date(2025, 10, rng.randint(10, 30))
            self.leads.append({"account": "", "channel": ch, "created": ts(d, 10), "mql": None, "acc": None,
                               "rej": None, "reason": "", "score": "", "opp": ""})
        want = self.ranked[0] if self.p["most_leads"] == "top" else self.p["most_leads"]
        cnt = self.lead_counts()
        other = max(v for c, v in cnt.items() if c != want)
        for _ in range(max(0, int(other * 1.2) + 5 - cnt.get(want, 0))):
            self.leads.append(self.raw(want))

    def raw(self, ch):
        d = self.P0 + self.days(self.rng.randint(1, (self.P1 - self.P0).days - 1))
        return {"account": "", "channel": ch, "created": ts(d, self.rng.randint(7, 19)), "mql": None, "acc": None,
                "rej": None, "reason": "", "score": self.rng.choice(["", self.rng.randint(1, 40)]), "opp": ""}

    def lead_counts(self):
        c = {}
        for x in self.leads:
            if self.P0 <= x["created"].date() <= self.P1:
                c[x["channel"]] = c.get(x["channel"], 0) + 1
        return c

    def expect_mql(self):
        A = self.AS_OF
        mq = [x for x in self.leads if x["mql"] is not None]
        groups = [("all", "", mq)]
        for q in sorted({q_of_month(ym(x["mql"])) for x in mq}):
            groups.append(("quarter", q, [x for x in mq if q_of_month(ym(x["mql"])) == q]))
        for m in sorted({ym(x["mql"]) for x in mq}):
            groups.append(("month", m, [x for x in mq if ym(x["mql"]) == m]))
        for ch in sorted({x["channel"] for x in mq}):
            groups.append(("channel", ch, [x for x in mq if x["channel"] == ch]))
        rows, stat = [], {}
        for grain, k, xs in groups:
            a = sum(x["acc"] is not None for x in xs)
            rj = sum(x["rej"] is not None for x in xs)
            elig = [x for x in xs if x["acc"] is not None and (A - x["acc"].date()).days >= 90]
            conv = [x for x in elig if x["opp"] and
                    self.by_id[x["opp"]]["created"] <= x["acc"].date() + self.days(90)]
            rows.append({"grain": grain, "key": k, "mqls": len(xs), "accepted": a, "rejected": rj,
                         "inside_window": 0, "no_decision": len(xs) - a - rj, "acceptance_pct": pct1(a, a + rj),
                         "small_sample": "True" if a + rj < 30 else "False",
                         "accepted_to_opp_pct": pct1(len(conv), len(elig)), "accepted_to_opp_n": len(elig),
                         "accepted_inside_conversion_window": a - len(elig)})
            stat[(grain, k)] = {"a": a, "r": rj, "n": len(xs), "acc": a / (a + rj) if a + rj else None,
                                "conv": len(conv) / len(elig) if elig else None, "elig": len(elig), "x": len(conv)}
        self.mql_rows, self.mql = rows, stat

    def score_bands(self):
        """Closed opportunities linked to scored MQLs, in thirds by score. Worked three ways (sizes n//3 from the
        bottom, from the top, and cuts at the 1/3 and 2/3 score values) so the verdict doesn't hang on ties."""
        pairs = sorted((x["score"], self.by_id[x["opp"]]["status"] == "won", x["opp"]) for x in self.leads
                       if x["opp"] and x["mql"] is not None and self.by_id[x["opp"]]["status"] != "open")
        n = len(pairs)
        verdicts = set()
        for k1, k2 in ((n // 3, 2 * n // 3), (n - 2 * (n // 3), n - n // 3), (math.ceil(n / 3), math.ceil(2 * n / 3))):
            low, mid, high = pairs[:k1], pairs[k1:k2], pairs[k2:]
            wr = [sum(p[1] for p in b) / len(b) for b in (low, mid, high)]
            verdicts.add(wr[2] > wr[0] and wr[1] <= wr[2])
            assert abs(wr[2] - wr[0]) > 0.08 and abs(wr[1] - wr[2]) > 0.04, (self.slug, "score margin", wr)
        scores = [p[0] for p in pairs]
        c1, c2 = scores[n // 3], scores[2 * n // 3]
        for le in (True, False):
            low = [p for p in pairs if (p[0] <= c1 if le else p[0] < c1)]
            high = [p for p in pairs if (p[0] > c2 if le else p[0] >= c2)]
            mid = [p for p in pairs if p not in low and p not in high]
            wr = [sum(p[1] for p in b) / len(b) for b in (low, mid, high)]
            verdicts.add(wr[2] > wr[0] and wr[1] <= wr[2])
        assert len(verdicts) == 1, (self.slug, "score verdict depends on the split")
        assert n >= 90, (self.slug, "score sample", n)
        self.lines_up = verdicts.pop()
        self.score_n = n

    # ------------------------------------------------------------------ touches
    def gen_touches(self):
        p, rng, A = self.p, self.rng, self.AS_OF
        chans = p["touch_channels"]
        camp = {c: [f"{c}: {n}" for n in CAMPAIGNS[c]] for c in chans}
        touches = []
        single = {a for a, rs in self.by_acc.items() if len(rs) == 1}

        def pick_ch(pos, n):
            if pos == 0 and rng.random() < 0.6:
                return p["touch_first"]
            if pos == n - 1 and n > 1 and rng.random() < 0.75:
                return p["touch_last"]
            return rng.choice(chans)

        for r in sorted(self.period, key=lambda r: r["id"]):
            prob = 0.55 if self.cat(r["at"]) == "marketing" else 0.15 if r["ch"] == "Product" else 0.3
            if rng.random() >= prob:
                continue
            end = r["close"] if r["status"] != "open" else A
            if end <= r["created"]:
                end = r["created"]
            by_acc = r["account"] in single and rng.random() < 0.3
            n = rng.choices([1, 2, 4], [0.4, 0.35, 0.25])[0]
            ds = sorted(rng.sample(range(1, 151), n), reverse=True)
            for i, dd in enumerate(ds):
                c = pick_ch(i, n)
                touches.append({"account": r["account"], "opp": "" if by_acc else r["id"], "campaign": rng.choice(camp[c]),
                                "channel": c, "date": r["created"] - self.days(dd), "joined": r["id"]})
            if (end - r["created"]).days >= 4 and rng.random() < 0.3:
                c = rng.choice(chans)
                touches.append({"account": r["account"], "opp": "" if by_acc else r["id"], "campaign": rng.choice(camp[c]),
                                "channel": c, "date": r["created"] + self.days(rng.randint(1, (end - r["created"]).days - 1)),
                                "joined": r["id"]})
        used = sorted({t["campaign"] for t in touches})
        ch_of = {t["campaign"]: t["channel"] for t in touches}
        # touches that join nothing: before the 180-day lookback, after the close, or at an account with no deal
        untouched = [r for r in self.period if r["id"] not in {t["joined"] for t in touches} and r["id"] not in self.used]
        early = sorted(rng.sample(untouched, 2), key=lambda r: r["id"])
        for r in early:
            cpg = rng.choice(used)
            touches.append({"account": r["account"], "opp": r["id"], "campaign": cpg, "channel": ch_of[cpg],
                            "date": r["created"] - self.days(rng.randint(200, 230)), "joined": None})
            self.edges.append((r["id"], "only touch is 200+ days before creation, outside the 180-day lookback: "
                                        "not influenced"))
            self.used.add(r["id"])
        late_pool = [r for r in untouched if r["status"] != "open" and (A - r["close"]).days > 25
                     and r["id"] not in self.used]
        for r in sorted(rng.sample(late_pool, 1), key=lambda r: r["id"]):
            cpg = rng.choice(used)
            touches.append({"account": r["account"], "opp": r["id"], "campaign": cpg, "channel": ch_of[cpg],
                            "date": r["close"] + self.days(rng.randint(5, 20)), "joined": None})
            self.edges.append((r["id"], "only touch is after the close date: not influenced"))
            self.used.add(r["id"])
        for pr in sorted(rng.sample(self.w["prospects"], 4), key=lambda a: a["id"]):
            cpg = rng.choice(used)
            touches.append({"account": pr["name"], "opp": "", "campaign": cpg, "channel": ch_of[cpg],
                            "date": self.P0 + self.days(rng.randint(10, 300)), "joined": None})
        self.touches = sorted(touches, key=lambda t: (t["date"], t["account"], t["campaign"]))

    def expect_attr(self):
        T = {}
        for t in self.touches:
            if t["joined"]:
                T.setdefault(t["joined"], []).append(t)
        rows = {}
        top = {"first_touch_value": {}, "last_touch_value": {}, "linear_value": {}}

        def row(dim, name):
            return rows.setdefault((dim, name), {"dimension": dim, "name": name, "touches": "?", "influenced_opps": 0,
                                                 "influenced_value": 0, "influenced_won_value": 0,
                                                 "first_touch_value": 0.0, "last_touch_value": 0.0,
                                                 "linear_value": 0.0})
        infl = []
        for oid, ts_ in sorted(T.items()):
            r = self.by_id[oid]
            infl.append(r)
            for dim, fld in (("channel", "channel"), ("campaign", "campaign")):
                for name in sorted({t[fld] for t in ts_}):
                    x = row(dim, name)
                    x["influenced_opps"] += 1
                    x["influenced_value"] += r["amount"]
                    if r["status"] == "won":
                        x["influenced_won_value"] += r["amount"]
            pre = sorted([t for t in ts_ if t["date"] < r["created"]], key=lambda t: t["date"])
            if not pre:
                continue
            for dim, fld in (("channel", "channel"), ("campaign", "campaign")):
                row(dim, pre[0][fld])["first_touch_value"] += r["amount"]
                row(dim, pre[-1][fld])["last_touch_value"] += r["amount"]
                for t in pre:
                    row(dim, t[fld])["linear_value"] += r["amount"] / len(pre)
        self.attr_rows = sorted(rows.values(), key=lambda x: (x["dimension"], x["name"]))
        for m in top:
            vals = sorted(((x[m], x["name"]) for x in self.attr_rows if x["dimension"] == "channel"), reverse=True)
            assert vals[0][0] > vals[1][0] * 1.03, (self.slug, "top channel tie", m, vals[:2])
            top[m] = vals[0][1]
        self.top = top
        self.infl = infl

    # ------------------------------------------------------------------ spend, revenue, CAC
    def new_customers(self):
        first = {}
        for r in sorted(self.opps, key=lambda r: (r["close"], r["id"])):
            if r["status"] == "won" and r["account"] not in first:
                first[r["account"]] = r
        self.first = first

    def gen_money(self):
        p, rng = self.p, self.rng
        gm_size = p["gm"] or p["cogs"] or p["size_gm"]
        lag = month_list("2025-07", "2026-06")
        allm = month_list("2025-07", "2026-10")
        t0, t1 = dt.date(2025, 10, 1), dt.date(2026, 9, 30)
        win = [r for r in self.first.values() if t0 <= r["close"] <= t1]
        rows = []
        segs = sorted(p["payback"], key=lambda s: s or "")
        for s in segs:
            arr = sum(r["amount"] for r in win if s is None or r["segment"] == s)
            assert arr > 0, (self.slug, s, "no new customers")
            total = p["payback"][s] * arr * gm_size / 12
            wts = [rng.uniform(0.85, 1.15) for _ in lag]
            month_tot = {m: int(round(total * x / sum(wts))) for m, x in zip(lag, wts)}
            avg = sum(month_tot.values()) / len(lag)
            for m in allm[len(lag):]:
                month_tot[m] = int(round(avg * rng.uniform(0.95, 1.1)))
            for m in allm:
                tot = month_tot[m]
                sales = int(round(tot * 0.5))
                people = int(round(tot * 0.15))
                prog = tot - sales - people
                seg = s or ""
                rows.append({"month": m, "function": "Sales", "channel": "", "segment": seg, "category": "people",
                             "amount": sales, "currency": self.cur})
                rows.append({"month": m, "function": "Marketing", "channel": "", "segment": seg, "category": "people",
                             "amount": people, "currency": self.cur})
                pw = [rng.uniform(0.5, 1.5) for _ in p["programme"]]
                left = prog
                for i, c in enumerate(p["programme"]):
                    a = left if i == len(p["programme"]) - 1 else int(round(prog * pw[i] / sum(pw)))
                    left -= a
                    rows.append({"month": m, "function": "Marketing", "channel": c, "segment": seg,
                                 "category": "programme", "amount": a, "currency": self.cur})
        self.spend = rows
        sm = {}
        for x in rows:
            sm[x["month"]] = sm.get(x["month"], 0) + x["amount"]
        self.sm_month = sm
        smq = lambda q: sum(sm[m] for m in q_months(q))
        # ARR: net new ARR per quarter = magic x S&M in the quarter before
        inc = {}
        nn = {}
        for q in QUARTERS:
            nn[q] = int(round(p["magic"] * rng.uniform(0.9, 1.1) * smq(prev_q(q))))
            a, b = int(round(nn[q] / 3)), int(round(nn[q] / 3))
            for m, v in zip(q_months(q), (a, b, nn[q] - a - b)):
                inc[m] = v
        for m in ("2025-08", "2025-09"):
            inc[m] = int(round(nn["2025-Q4"] / 3))
        inc["2026-10"] = int(round(nn["2026-Q3"] / 3))
        ttm = month_list("2025-11", "2026-10")
        mkt = sum(x["amount"] for x in rows if x["function"] == "Marketing" and x["month"] in ttm)
        g, run = {}, 0
        for m in allm:
            run += inc.get(m, 0)
            g[m] = run
        a0 = (12 * mkt / p["mkt_ratio"] - sum(g[m] for m in ttm)) / 12
        a0 = max(int(round(a0, -3)), max(g.values()) // 2)
        rev = []
        for m in allm:
            arr = a0 + g[m]
            r = int(round(arr / 12, -2))
            row = {"month": m, "revenue": r, "arr": arr, "currency": self.cur}
            if p["cogs"]:
                row["cogs"] = r * int(round((1 - p["cogs"]) * 100)) // 100
            rev.append(row)
        self.revenue = rev

    def expect_money(self):
        p = self.p
        rev = {x["month"]: x for x in self.revenue}
        # gross margin used: the config's, else measured total over the trailing four quarters
        q4 = month_list("2025-10", "2026-09")
        self.gm_measured = None
        if p["cogs"]:
            num = sum(rev[m]["revenue"] - rev[m]["cogs"] for m in q4)
            den = sum(rev[m]["revenue"] for m in q4)
            self.gm_measured = (num, den, num / den)
        gm = p["gm"] if p["gm"] else (self.gm_measured[2] if self.gm_measured else None)
        self.gm = gm
        spend_by = {}
        for x in self.spend:
            spend_by.setdefault((x["month"], x["segment"]), 0)
            spend_by[(x["month"], x["segment"])] += x["amount"]

        def sm(months, seg=None):
            return sum(v for (m, s), v in spend_by.items() if m in months and (seg is None or s == seg))

        def row(scope, period, months, seg=None):
            cust = [r for r in self.first.values() if period[0] <= r["close"] <= period[1]
                    and (seg is None or r["segment"] == seg)]
            n, arr, s = len(cust), sum(r["amount"] for r in cust), sm(months, seg)
            out = {"new_customers": n, "new_customer_arr": arr, "sm_spend_lagged": s}
            if n:
                out["blended_cac"] = s / n
            if arr:
                out["cac_ratio"] = s / arr
                if gm:
                    out["payback_months"] = s / (arr * gm) * 12
            return out
        self.cac = {}
        for q in QUARTERS:
            st, en = self.mk.quarter_bounds(q)
            self.cac[("quarter", q)] = row(q, (st, en), q_months(prev_q(q)))
        self.cac[("trailing", "")] = row("t", (dt.date(2025, 10, 1), dt.date(2026, 9, 30)),
                                         month_list("2025-07", "2026-06"))
        self.over = []
        for s in p["payback"]:
            if s is None:
                continue
            x = row(s, (dt.date(2025, 10, 1), dt.date(2026, 9, 30)), month_list("2025-07", "2026-06"), s)
            self.cac[("segment", s)] = x
            target = {"SMB": 12, "Mid-market": 18, "Enterprise": 24}[s]
            assert abs(x["payback_months"] - target) > 1.5, (self.slug, s, x["payback_months"])
            if x["payback_months"] > target:
                self.over.append(s)
        # magic number
        self.magic = {}
        for q in QUARTERS:
            num = rev[q_months(q)[-1]]["arr"] - rev[q_months(prev_q(q))[-1]]["arr"]
            den = sum(self.sm_month[m] for m in q_months(prev_q(q)))
            self.magic[q] = (num, den, num / den)
            assert 0 < num / den < 10
        ttm = month_list("2025-11", "2026-10")
        mk_ = sum(x["amount"] for x in self.spend if x["function"] == "Marketing" and x["month"] in ttm)
        sm_ = sum(x["amount"] for x in self.spend if x["month"] in ttm)
        den = sum(rev[m]["revenue"] for m in ttm)
        self.ratio = {"marketing_spend": mk_, "sm_spend": sm_, "denominator": den, "marketing_ratio": mk_ / den}

    def gen_custrev(self):
        """Monthly revenue per customer from the month after each win, until churn or 2026-10."""
        rng = self.rng
        last_m = "2026-10"
        rows, self.cust_rev = [], {}
        for acc in sorted({r["account"] for r in self.opps if r["status"] == "won"}):
            wins = sorted([r for r in self.by_acc[acc] if r["status"] == "won"], key=lambda r: (r["close"], r["id"]))
            start = ym(self.mk.add_months(wins[0]["close"].replace(day=1), 1))
            if start > last_m:
                continue
            end = last_m
            c = self.w["customers"].get(wins[0]["acc_id"])
            if c and c["status"] == "churned":
                k = rng.randint(7, 20)
                end = min(last_m, month_list(start, "2030-12")[k - 1])
            by_m = {}
            for m in month_list(start, end):
                v = sum(int(round(r["amount"] / 12)) for r in wins
                        if ym(self.mk.add_months(r["close"].replace(day=1), 1)) <= m)
                by_m[m] = v
                rows.append({"account": acc, "month": m, "revenue": v, "currency": self.cur})
            self.cust_rev[acc] = (start, by_m)
        self.custrev_rows = rows

    def expect_ltv(self):
        self.ltv = {}
        for q in ("2025-Q2", "2025-Q3"):
            st, en = self.mk.quarter_bounds(q)
            cohort = [r for r in self.first.values() if st <= r["close"] <= en]
            tot = 0
            for r in cohort:
                start, by_m = self.cust_rev[r["account"]]
                tot += sum(by_m.get(m, 0) for m in month_list(start, "2030-12")[:12])
            assert month_list(max(self.cust_rev[r["account"]][0] for r in cohort), "2030-12")[11] <= "2026-10"
            num = tot * self.gm
            self.ltv[q] = (len(cohort), num, num / len(cohort))

    # ------------------------------------------------------------------ sign-ups
    def gen_signups(self):
        p, rng, A = self.p, self.rng, self.AS_OF
        rows = []
        band = (dt.date(2026, 10, 25), dt.date(2026, 11, 5))

        def alone(r, span):
            return all(o is r or abs((o["created"] - r["created"]).days) > span for o in self.by_acc[r["account"]])
        cand, seen = [], set()
        for r in sorted(self.period, key=lambda r: r["id"]):
            if r["ch"] == "Product" and r["id"] not in self.used and alone(r, 90) and r["account"] not in seen:
                cand.append(r)
                seen.add(r["account"])
        conv = sorted(rng.sample(cand, p["pqa_conv"] + 2), key=lambda r: r["id"])
        self.pqa = []
        for i, r in enumerate(conv):
            self.used.add(r["id"])
            if i == 0:
                gap = 30
            elif i == 1:
                gap = 31
            else:
                gap = rng.randint(3, 25)
            pqa = r["created"] - self.days(gap)
            if band[0] <= pqa <= band[1]:
                pqa = band[0] - self.days(rng.randint(1, 10))
                gap = (r["created"] - pqa).days
            contacted = pqa + self.days(rng.randint(0, 3))
            rows.append({"account": r["account"], "signup_date": pqa - self.days(rng.randint(20, 120)),
                         "paid_date": None, "pqa_date": pqa, "contacted_at": contacted})
            self.pqa.append({"account": r["account"], "pqa": pqa, "contacted": contacted, "opp": r["created"]})
            if i == 0:
                self.edges.append((r["id"], "opportunity opened 30 days after the PQA date: inside the 30-day window"))
            if i == 1:
                self.edges.append((r["id"], "opportunity opened 31 days after the PQA date: outside the window "
                                            "(contacted, not converted)"))
        prospects = sorted(rng.sample(self.w["prospects"], p["pqa_open"] + 6), key=lambda a: a["id"])
        self.never = []
        for i, a in enumerate(prospects):
            if i < 6:   # window still open at the as-of date: not counted
                pqa = dt.date(2026, 11, rng.randint(8, 25))
            else:
                pqa = self.P0 + self.days(rng.randint(0, (band[0] - self.P0).days - 1))
            contacted = None if (i >= 6 and rng.random() < p["pqa_never"]) else pqa + self.days(rng.randint(1, 10))
            if contacted and contacted > A:
                contacted = None
            rows.append({"account": a["name"], "signup_date": pqa - self.days(rng.randint(15, 150)), "paid_date": None,
                         "pqa_date": pqa, "contacted_at": contacted})
            self.pqa.append({"account": a["name"], "pqa": pqa, "contacted": contacted, "opp": None})
        # paying self-serve accounts that sales then opened a new-business deal for
        single = [r for r in self.period if r["id"] not in self.used and len(self.by_acc[r["account"]]) == 1
                  and (A - r["created"]).days > 20]
        pay = sorted(rng.sample(single, p["paying"] + 1), key=lambda r: r["id"])
        self.paying = []
        for i, r in enumerate(pay):
            self.used.add(r["id"])
            if i < p["paying"]:
                paid = r["created"] - self.days(rng.randint(20, 60))
                self.paying.append(r)
            else:       # paid after the deal was opened: not flagged
                paid = r["created"] + self.days(10)
                self.edges.append((r["id"], "self-serve payment 10 days after the deal was created: not "
                                            "new business at a paying account"))
            rows.append({"account": r["account"], "signup_date": paid - self.days(rng.randint(30, 90)),
                         "paid_date": paid, "pqa_date": None, "contacted_at": None})
        for i in range(p["workspaces"]):
            sd = dt.date(2025, 1, 5) + self.days(rng.randint(0, (dt.date(2026, 11, 25) - dt.date(2025, 1, 5)).days))
            x = rng.random()
            paid = None
            if x < 0.07:
                paid = sd + self.days(rng.randint(10, 120))
            elif x < 0.10:
                paid = sd + self.days(rng.randint(250, 300))
            if paid and paid > A:
                paid = None
            rows.append({"account": f"Workspace {i + 1:04d}", "signup_date": sd, "paid_date": paid, "pqa_date": None,
                         "contacted_at": None})
        rows.sort(key=lambda x: (x["signup_date"], x["account"]))
        assert len({x["account"] for x in rows}) == len(rows), (self.slug, "two sign-up rows for one account")
        self.signups = rows

    def expect_plg(self):
        A = self.AS_OF
        closed = [x for x in self.pqa if (A - x["pqa"]).days >= 30]
        assert all((A - x["pqa"]).days > 35 for x in closed)
        conv = [x for x in closed if x["opp"] and 0 <= (x["opp"] - x["pqa"]).days <= 30]
        cont = [x for x in closed if x in conv or (x["contacted"] and 0 <= (x["contacted"] - x["pqa"]).days <= 30)]
        self.plg = {"n": len(closed), "x": len(conv), "contacted": len(cont)}
        self.ftp = {}
        for m in ("2025-03", "2025-09"):
            co = [x for x in self.signups if ym(x["signup_date"]) == m]
            paid = [x for x in co if x["paid_date"] and (x["paid_date"] - x["signup_date"]).days <= 120]
            assert all(not x["paid_date"] or (x["paid_date"] - x["signup_date"]).days <= 120
                       or (x["paid_date"] - x["signup_date"]).days >= 250 for x in co)
            self.ftp[m] = (len(co), len(paid))

    # ------------------------------------------------------------------ write files
    def write_files(self):
        mk, d, p = self.mk, self.d, self.p
        status = {"won": "Closed Won", "lost": "Closed Lost", "open": "Open"}
        mk.write_csv(os.path.join(d, "opportunities.csv"),
                     ["opportunity_id", "account", "created_date", "close_date", "status", "amount", "currency",
                      "segment", "type", "sourced_by", "original_sourced_by", "channel", "campaign", "notes"],
                     [{"opportunity_id": r["id"], "account": r["account"], "created_date": mk.iso(r["created"]),
                       "close_date": mk.iso(r["close"]), "status": status[r["status"]], "amount": r["amount"],
                       "currency": self.cur, "segment": r["segment"], "type": r["type"], "sourced_by": r["sb"],
                       "original_sourced_by": r["orig"], "channel": r["ch"], "campaign": "", "notes": ""}
                      for r in self.opps])
        mk.write_csv(os.path.join(d, "source_history.csv"),
                     ["opportunity_id", "field", "old_value", "new_value", "changed_at", "changed_by"],
                     sorted(self.history, key=lambda x: x["changed_at"]))
        mk.write_csv(os.path.join(d, "spend.csv"), ["month", "function", "channel", "segment", "category", "amount",
                                                    "currency"], self.spend)
        hdr = ["month", "revenue", "arr"] + (["cogs"] if p["cogs"] else []) + ["currency"]
        mk.write_csv(os.path.join(d, "revenue.csv"), hdr, self.revenue)
        if p["leads"]:
            ls = sorted(self.leads, key=lambda x: (x["created"], x["channel"], x["opp"]))
            mk.write_csv(os.path.join(d, "leads.csv"),
                         ["lead_id", "account", "channel", "created_at", "mql_at", "accepted_at", "rejected_at",
                          "rejection_reason", "score", "opportunity_id"],
                         [{"lead_id": f"L{i + 1:06d}", "account": x["account"], "channel": x["channel"],
                           "created_at": tss(x["created"]), "mql_at": tss(x["mql"]) if x["mql"] else "",
                           "accepted_at": tss(x["acc"]) if x["acc"] else "",
                           "rejected_at": tss(x["rej"]) if x["rej"] else "", "rejection_reason": x["reason"],
                           "score": x["score"], "opportunity_id": x["opp"]} for i, x in enumerate(ls)])
        if p["touches"]:
            mk.write_csv(os.path.join(d, "touches.csv"), ["account", "opportunity_id", "campaign", "channel", "touched_at"],
                         [{"account": t["account"], "opportunity_id": t["opp"], "campaign": t["campaign"],
                           "channel": t["channel"], "touched_at": mk.iso(t["date"])} for t in self.touches])
        if p["custrev"]:
            mk.write_csv(os.path.join(d, "customer_revenue.csv"), ["account", "month", "revenue", "currency"],
                         self.custrev_rows)
        if p["signups"]:
            mk.write_csv(os.path.join(d, "signups.csv"), ["account", "signup_date", "paid_date", "pqa_date", "contacted_at"],
                         [{k: (mk.iso(v) if isinstance(v, dt.date) else v) for k, v in x.items()} for x in self.signups])
        cfg = {"currency": self.cur, "spend_includes_sbc": False}
        if p["gm"]:
            cfg["gross_margin"] = p["gm"]
        if p.get("entry_model"):
            cfg["entry_model"] = p["entry_model"]
        with open(os.path.join(d, "config.json"), "w") as fh:
            json.dump(cfg, fh, indent=2)
            fh.write("\n")

    # ------------------------------------------------------------------ answer key
    def expected_csv(self, name, header, rows):
        path = f"expected_marketing_performance_{name}.csv"
        self.mk.write_csv(os.path.join(self.out, path), header, rows)
        return path

    def register(self):
        key, slug, p = self.key, self.slug, self.p
        f = DIR + "/"
        summ = f + "marketing_summary.json"
        pid = lambda s: f"{slug}-MP-{s}"

        # findings: the exact set
        F = {}
        per = self.period
        nrec = [r for r in per if self.cat(r["at"]) == "not recorded"]
        nmap = [r for r in per if self.cat(r["at"]) == "not mapped"]
        if self.changed:
            F["credit-changed-after-creation"] = None
        if self.set_late:
            F["credit-set-late"] = None
        if nmap:
            F["source-field-mixes-channel"] = f"{len(nmap)} of {len(per)} opportunities"
        if nrec:
            assert len(nrec) / len(per) > 0.012, (slug, "blank share too close to zero to call")
            F["source-blank"] = f"{len(nrec)} of {len(per)} opportunities"
        if p["leads"]:
            cnt = self.lead_counts()
            top = max(cnt, key=lambda c: cnt[c])
            assert sorted(cnt.values())[-1] > sorted(cnt.values())[-2]
            assert top in self.ranked and len(self.ranked) >= 3
            rank = self.ch[top]["rank"]
            assert rank == 1 or rank == len(self.ranked), (slug, "most-leads rank", top, rank)
            if rank == len(self.ranked):
                F["most-leads-lowest-quality"] = None
            for (grain, k), s in self.mql.items():
                if grain not in ("all", "channel") or s["acc"] is None:
                    continue
                small = s["a"] + s["r"] < 30
                pct = 100 * s["acc"]
                if not small:
                    assert abs(pct - 70) > 2 or (k == p.get("exact70") and pct == 70.0), (slug, grain, k, pct)
                if pct < 70 and not small:
                    F[f"mql-acceptance-low:{grain}:{k or 'all'}"] = None
            months = sorted(k for (g, k) in self.mql if g == "month")
            run, best = 0, 0
            for m in months:
                s = self.mql[("month", m)]
                share = s["r"] / (s["a"] + s["r"])
                if not (p.get("exact30") and m == "2026-02"):
                    assert abs(share - 0.30) > 0.025, (slug, m, share)
                run = run + 1 if share > 0.30 else 0
                best = max(best, run)
            if best >= 2:
                F["rejection-trigger"] = None
            q2, q3 = self.mql[("quarter", "2026-Q2")], self.mql[("quarter", "2026-Q3")]
            if q3["n"] > q2["n"] and q3["acc"] < 0.70:
                assert q2["acc"] > 0.73 and q3["acc"] < 0.67
                F["volume-up-acceptance-down"] = None
            else:
                assert q3["acc"] > 0.73, (slug, "Q3 acceptance near the target")
            conv = self.mql[("all", "")]["conv"]
            assert abs(conv - 0.5) > 0.08, (slug, conv)
            if conv < 0.5:
                F["accepted-not-qualified"] = None
            if not self.lines_up:
                F["score-bands-dont-separate"] = None
        for s in self.over:
            F[f"payback-over-target:{s.lower()}"] = None
        if p["signups"]:
            F["new-business-at-paying-account"] = f"{len(self.paying)} opportunities"
            if self.plg["contacted"] < self.plg["n"]:
                F["pqa-not-worked"] = None

        checks = [{"type": "json_ids", "file": summ, "path": "findings", "ids": sorted(F)}]
        if self.changed:
            checks.append({"type": "json_list", "file": summ, "path": "findings",
                           "match": {"id": "credit-changed-after-creation"}, "field": "severity", "op": "eq",
                           "value": "high" if any(r["status"] == "won" for r in self.changed) else "medium"})
        checks += [{"type": "json_list", "file": summ, "path": "findings", "match": {"id": k}, "field": "value",
                    "op": "eq", "value": v} for k, v in sorted(F.items()) if v]
        key.plant(pid("findings"), SKILL, "which findings fire",
                  "Exactly these: " + ", ".join(sorted(F)) + ". No other finding should fire.", checks)

        # sourced pipeline
        path = self.expected_csv("sourced", ["grain", "period_or_segment", "sourced_by", "opportunities", "count_share",
                                             "value", "value_share", "won_value"], self.sourced_rows)
        allrows = [r for r in self.sourced_rows if r["grain"] == "all"]
        key.plant(pid("sourced"), SKILL, "sourced pipeline share by sourced-by value at creation",
                  f"{len(per)} opportunities created 2025-11 to 2026-10: "
                  + ", ".join(f"{r['sourced_by']} {r['opportunities']}" for r in allrows)
                  + "; also by quarter and segment. A changed or late-set value counts as it stood at creation.",
                  [{"type": "csv_table", "file": f + "sourced_pipeline.csv", "expected": path,
                    "key": ["grain", "period_or_segment", "sourced_by"],
                    "columns": ["opportunities", "count_share", "value", "value_share", "won_value"]}],
                  [r["id"] for r in self.blank + self.mixed])

        # credit changes
        cc = f + "credit_changes.csv"
        checks = []
        if self.changed:
            for r in self.changed:
                checks.append({"type": "csv_rows", "file": cc, "key": "opportunity_id", "ids": [r["id"]],
                               "where": {"kind": "changed after creation", "flagged": "True", "old": r["at"],
                                         "new": r["sb"]}})
        if self.set_late:
            checks.append({"type": "csv_rows", "file": cc, "key": "opportunity_id",
                           "ids": [r["id"] for r in self.set_late],
                           "where": {"kind": "set late (blank at creation)", "flagged": "True"}})
        checks.append({"type": "csv_count", "file": cc, "where": {"kind": "changed after creation"},
                       "count": len(self.changed)})
        checks.append({"type": "csv_count", "file": cc, "where": {"kind": "set late (blank at creation)"},
                       "count": len(self.set_late)})
        checks.append({"type": "csv_count", "file": cc, "where": {"flagged": "True"},
                       "count": len(self.changed) + len(self.set_late)})
        if self.decoys:
            checks.append({"type": "csv_absent", "file": cc, "key": "opportunity_id",
                           "ids": [r["id"] for r in self.decoys], "where": {"flagged": "True"}})
        what = []
        for r in self.changed:
            what.append(f"{r['id']} ({r['status']}) moved from {r['at']} to {r['sb']} "
                        + ("after the deal was won" if r["status"] == "won" else "weeks after creation"))
        for r in self.set_late:
            what.append(f"{r['id']} blank at creation, set two days later")
        if self.decoys:
            what.append("not flagged: " + ", ".join(r["id"] for r in self.decoys)
                        + " (set within the grace day, a case or spacing difference, or a channel change)")
        key.plant(pid("credit"), SKILL, "pipeline credit changed after creation",
                  ("; ".join(what) if what else "No sourced-by value changes after creation: nothing flagged") + ".", checks, [r["id"] for r in self.changed + self.set_late + self.decoys])

        # channels
        cnt = self.lead_counts() if p["leads"] else {}
        rows = []
        for ch in sorted(self.ch):
            s = self.ch[ch]
            rows.append({"channel": ch, "rank": s.get("rank", ""), "ranked": "True" if s["ranked"] else "False",
                         "leads": cnt.get(ch, 0), "opportunities": s["opps"], "pipeline": s["pipe"],
                         "won": len(s["won"]), "lost": s["lost"],
                         "avg_won_value": rnd(s["avg"], 2) if s["avg"] is not None else "",
                         "median_cycle_days": s["med"] if s["med"] is not None else ""})
        path = self.expected_csv("channels", list(rows[0]), rows)
        cols = ["rank", "ranked", "opportunities", "pipeline", "won", "lost", "avg_won_value", "median_cycle_days"]
        if p["leads"]:
            cols.insert(2, "leads")
        unranked = [c for c in self.ch if not self.ch[c]["ranked"]]
        key.plant(pid("channels"), SKILL, "channels ranked on win rate, won value and cycle, not lead count",
                  "New business created in the period, by channel: " + ", ".join(
                      f"{c} rank {self.ch[c]['rank']}" for c in self.ranked)
                  + (f"; listed, not ranked (under 10 closed): {', '.join(sorted(unranked))}" if unranked else "")
                  + (f". Most leads: {max(cnt, key=lambda c: cnt[c])}." if cnt else "."),
                  [{"type": "csv_table", "file": f + "channels.csv", "expected": path, "key": "channel",
                    "columns": cols}])

        # MQL acceptance
        if p["leads"]:
            hdr = ["grain", "key", "mqls", "accepted", "rejected", "inside_window", "no_decision", "acceptance_pct",
                   "small_sample", "accepted_to_opp_pct", "accepted_to_opp_n", "accepted_inside_conversion_window"]
            path = self.expected_csv("mql", hdr, self.mql_rows)
            o = self.mql[("all", "")]
            key.plant(pid("mql"), SKILL, "MQL acceptance by month, quarter and channel, and accepted to opportunity",
                      f"{o['n']} MQLs: {o['a']} accepted, {o['r']} rejected ({100 * o['acc']:.1f}%); accepted MQLs "
                      f"older than 90 days linked to an opportunity: {o['x']} of {o['elig']}.",
                      [{"type": "csv_table", "file": f + "mql_acceptance.csv", "expected": path,
                        "key": ["grain", "key"], "columns": hdr[2:]},
                       {"type": "json", "file": summ, "path": "mql_acceptance.overall.x", "op": "eq", "value": o["a"]},
                       {"type": "json", "file": summ, "path": "mql_acceptance.overall.n", "op": "eq",
                        "value": o["a"] + o["r"]}])
            key.plant(pid("score"), SKILL, "lead score thirds against win rate",
                      f"{self.score_n} closed opportunities linked to scored MQLs; the high third "
                      + ("wins most" if self.lines_up else "does not win most: the middle third wins more") + ".",
                      [{"type": "json", "file": summ, "path": "score_bands.lines_up", "op": "eq",
                        "value": self.lines_up}])

        # influence and models
        if p["touches"]:
            hdr = ["dimension", "name", "touches", "influenced_opps", "influenced_value", "influenced_won_value",
                   "first_touch_value", "last_touch_value", "linear_value"]
            rows = [dict(x, linear_value=rnd(x["linear_value"], 2)) for x in self.attr_rows]
            path = self.expected_csv("attribution", hdr, rows)
            inf_v = sum(r["amount"] for r in self.infl)
            key.plant(pid("influence"), SKILL, "influenced pipeline and the three credit models, beside sourced",
                      f"{len(self.infl)} opportunities influenced ({inf_v:,} {self.cur}), counted beside sourced, never "
                      f"added to it. Top channel: first touch {self.top['first_touch_value']}, last touch "
                      f"{self.top['last_touch_value']}, linear {self.top['linear_value']}. Touches outside the window "
                      "join nothing.",
                      [{"type": "csv_table", "file": f + "attribution.csv", "expected": path,
                        "key": ["dimension", "name"], "columns": hdr[3:]}]
                      + [{"type": "json", "file": summ, "path": f"influence.{k}", "op": "eq", "value": v}
                         for k, v in (("opps", len(self.infl)), ("value", inf_v),
                                      ("won_value", sum(r["amount"] for r in self.infl if r["status"] == "won")))]
                      + [{"type": "json", "file": summ, "path": f"influence.top_channel_by_model.{k}", "op": "eq",
                          "value": v} for k, v in self.top.items()])

        # CAC and payback
        cp = f + "cac_payback.csv"
        checks = []
        for (grain, k), x in self.cac.items():
            where = {"grain": grain}
            if grain == "quarter":
                where["scope"] = k
            if grain == "segment":
                where["segment"] = k.lower()
            exp = {c: x[c] for c in ("new_customers", "new_customer_arr", "sm_spend_lagged")}
            checks.append({"type": "csv_values", "file": cp, "where": where, "expect": exp})
            for c, places in (("blended_cac", 2), ("cac_ratio", 3), ("payback_months", 1)):
                if c in x:
                    checks.append({"type": "csv_values", "file": cp, "where": where,
                                   "expect": {c: round(x[c], places)}, "tol": 0.6 * 10 ** -places})
        if not self.gm:
            checks.append({"type": "csv_rows", "file": cp, "key": "grain", "ids": ["trailing"],
                           "where": {"payback_months": ""}})
        if not any(g == "segment" for g, _ in self.cac):
            checks.append({"type": "csv_count", "file": cp, "where": {"grain": "segment"}, "count": 0})
        if self.gm:
            checks.append({"type": "report_contains", "file": f + "report.md", "text": "CAC payback (new-customer ARR)"})
        t = self.cac[("trailing", "")]
        segtxt = "; ".join(f"{s} {self.cac[('segment', s)]['payback_months']:.1f} months"
                           for s in sorted(k for g, k in self.cac if g == "segment"))
        key.plant(pid("payback"), SKILL, "CAC and CAC payback (new-customer ARR) on gross profit, S&M lagged a quarter",
                  f"Trailing four quarters: {t['new_customers']} new customers, {t['new_customer_arr']:,} new ARR, "
                  f"{t['sm_spend_lagged']:,} S&M (2025-07 to 2026-06)"
                  + (f", gross margin {self.gm:.4f}" if self.gm else ", no gross margin, so no payback")
                  + (f". By segment: {segtxt}" if segtxt else ". Spend carries no segment, so no segment rows")
                  + (f"; over target: {', '.join(self.over)}" if self.over else "") + ".", checks)

        # magic number, gross margin, lifetime value
        ue = f + "unit_economics.csv"
        checks = []
        for q, (num, den, v) in self.magic.items():
            w_ = {"measure": "magic number", "scope": q}
            checks.append({"type": "csv_values", "file": ue, "where": w_, "expect": {"numerator": num,
                                                                                      "denominator": den}})
            checks.append({"type": "csv_values", "file": ue, "where": w_, "expect": {"value": round(v, 2)},
                           "tol": 0.006})
        if self.gm_measured:
            num, den, v = self.gm_measured
            checks.append({"type": "csv_values", "file": ue,
                           "where": {"measure": "gross margin", "basis": "total", "scope": "trailing 4 quarters"},
                           "expect": {"numerator": num, "denominator": den, "value": round(v, 4)}, "tol": 0.00006})
        ltvtxt = ""
        if p["custrev"]:
            for q, (n, num, v) in self.ltv.items():
                w_ = {"measure": "lifetime value", "basis": "12-month cohort", "scope": q}
                checks.append({"type": "csv_values", "file": ue, "where": w_, "expect": {"customers": n}})
                checks.append({"type": "csv_values", "file": ue, "where": w_,
                               "expect": {"numerator": round(num, 2), "value": round(v, 2)}, "tol": 0.011})
            ltvtxt = "; 12-month gross profit per customer " + ", ".join(
                f"{q} {v:,.2f} ({n} customers)" for q, (n, num, v) in self.ltv.items())
        key.plant(pid("unit-economics"), SKILL, "magic number on net new ARR, gross margin and lifetime value",
                  "Magic number " + ", ".join(f"{q} {v:.2f}" for q, (_, _, v) in self.magic.items())
                  + (f"; trailing gross margin {self.gm_measured[2]:.4f}" if self.gm_measured else "") + ltvtxt + ".",
                  checks)

        # spend ratio
        r = self.ratio
        key.plant(pid("spend-ratio"), SKILL, "marketing spend over revenue, trailing twelve months",
                  f"Marketing {r['marketing_spend']:,} and S&M {r['sm_spend']:,} over revenue {r['denominator']:,} "
                  f"(2025-11 to 2026-10): marketing {100 * r['marketing_ratio']:.1f}% of revenue. Shown with "
                  "benchmarks, not judged.",
                  [{"type": "json", "file": summ, "path": f"spend_ratio.{k}", "op": "eq", "value": r[k]}
                   for k in ("marketing_spend", "sm_spend", "denominator")]
                  + [{"type": "json", "file": summ, "path": "spend_ratio.marketing_ratio", "op": "gt",
                      "value": round(r["marketing_ratio"] - 0.00006, 6)},
                     {"type": "json", "file": summ, "path": "spend_ratio.marketing_ratio", "op": "lt",
                      "value": round(r["marketing_ratio"] + 0.00006, 6)}])

        # product-led
        if p["signups"]:
            g = self.plg
            checks = [{"type": "json", "file": summ, "path": "product_led.pqa_to_opportunity.x", "op": "eq",
                       "value": g["x"]},
                      {"type": "json", "file": summ, "path": "product_led.pqa_to_opportunity.n", "op": "eq",
                       "value": g["n"]},
                      {"type": "json", "file": summ, "path": "product_led.pqa_contacted.x", "op": "eq",
                       "value": g["contacted"]},
                      {"type": "json", "file": summ, "path": "product_led.pqa_contacted.n", "op": "eq",
                       "value": g["n"]}]
            checks += [{"type": "json", "file": summ, "path": "product_led.new_business_at_paying", "op": "contains",
                        "value": r_["id"]} for r_ in self.paying]
            for m, (n, x) in self.ftp.items():
                checks.append({"type": "csv_values", "file": f + "plg.csv", "where": {"measure": "free_to_paid",
                                                                                     "key": m},
                               "expect": {"n": n, "x": x}})
            key.plant(pid("product-led"), SKILL, "PQA to opportunity, contacted share, free-to-paid and new business "
                                                 "at paying accounts",
                      f"{g['n']} PQAs with a closed 30-day window: {g['x']} opened an opportunity, {g['contacted']} "
                      f"contacted ({g['n'] - g['contacted']} never). New business at a paying account: "
                      + ", ".join(r_["id"] for r_ in self.paying) + ". Free-to-paid within six months: "
                      + ", ".join(f"{m} {x} of {n}" for m, (n, x) in self.ftp.items()) + ".",
                      checks, [r_["id"] for r_ in self.paying])

        # edges
        checks = []
        for r in self.set_late:
            checks.append({"type": "csv_rows", "file": cc, "key": "opportunity_id", "ids": [r["id"]],
                           "where": {"kind": "set late (blank at creation)", "flagged": "True"}})
        grace = [r for r in self.decoys if any(h["opportunity_id"] == r["id"] and h["field"] == "Sourced By"
                                               for h in self.history)]
        if grace:
            checks.append({"type": "csv_absent", "file": cc, "key": "opportunity_id", "ids": [r["id"] for r in grace],
                           "where": {"flagged": "True"}})
        for g_, k_ in self.edge_mql:
            s_ = self.mql[(g_, k_)]
            checks.append({"type": "csv_values", "file": f + "mql_acceptance.csv", "where": {"grain": g_, "key": k_},
                           "expect": {"accepted": s_["a"], "rejected": s_["r"]}})
        for ch, s_ in sorted(self.ch.items()):
            if s_["closed"] in (9, 10):
                checks.append({"type": "csv_rows", "file": f + "channels.csv", "key": "channel", "ids": [ch],
                               "where": {"ranked": "True" if s_["ranked"] else "False"}})
                self.edges.append((f"channel {ch}", f"{s_['closed']} closed new-business deals: "
                                                    + ("ranked (10 is enough)" if s_["ranked"]
                                                       else "listed, not ranked (under 10)")))
        if self.edges:
            key.plant(pid("edges"), SKILL, "records set on the edge of a rule",
                      "; ".join(f"{rec}: {why}" for rec, why in self.edges)
                      + ". The touch, PQA and payment cases are checked through the totals above.",
                      checks or [{"type": "json_ids", "file": summ, "path": "findings", "ids": sorted(F)}],
                      [rec for rec, _ in self.edges if rec in self.by_id])

    # ------------------------------------------------------------------ run
    def run(self):
        p = self.p
        self.build_opps()
        self.plant_credit()
        self.expect_sourced()
        self.channel_stats()
        if p["leads"]:
            self.gen_leads()
            self.pad_leads()
            self.expect_mql()
            self.score_bands()
        if p["touches"]:
            self.gen_touches()
            self.expect_attr()
        self.new_customers()
        self.gen_money()
        self.expect_money()
        if p["custrev"]:
            self.gen_custrev()
            self.expect_ltv()
        if p["signups"]:
            self.gen_signups()
            self.expect_plg()
        self.write_files()
        self.register()
