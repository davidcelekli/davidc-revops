"""The health matrix worked out from the method's text (revops-renewals references/method.md, "Health matrix") and the wiki
(templates/customer-health-score-spec.md, metrics/health-score-churn-lift.md). No skill is imported or run.

The text leaves some choices open: the day of the month a churn falls on, which percentile formula, how a term's elapsed
share is counted, what number "yellow" is. A Reading names one set of choices. health_options.py keys a value only when
every reading gives the same one (agreed), so no check depends on a choice the text does not make.
"""
import math
from collections import namedtuple

import common as cm

LEAD, WINDOW, TENURE, BAR_EVENTS, BAR_N = 120, 92, 4, 10, 30
GREEN, RED, MIN_COVERAGE = 80, 60, 0.5
Reading = namedtuple("Reading", "day pct burn colour")
READINGS = [Reading(d, p, b, c) for d in ("first", "last") for p, b, c in (
    ("below", "days", 50), ("mid", "days+1", 60), ("upto", "months", 70), ("spread", "days", 50))]

# signal -> (start weight, group of alternatives that make it fit: {dimension: values})
CATALOGUE = {
    "usage": (30, {}), "seat_utilisation": (25, {"pricing": ("seat", "hybrid")}), "support": (20, {}), "nps": (15, {}), "late_payment": (10, {}),
    "champion": (20, {}), "commitment_burn": (25, {"pricing": ("usage", "hybrid")}), "api_keys_active": (20, {"product": ("api", "data", "infrastructure")}),
    "products_used": (20, {"product": ("api", "data", "infrastructure")}), "integrations_live": (15, {"product": ("api", "data", "infrastructure")}),
    "milestone_progress": (25, {"pricing": ("services-heavy",)}), "active_users_trend": (25, {"motion": ("plg", "hybrid")}),
    "plan_limit_used": (10, {"motion": ("plg", "hybrid")}), "transaction_volume": (25, {"pricing": ("marketplace",)}),
    "support_by_tier": (0, {}), "contacts_engaged": (10, {}), "csm_sentiment": (10, {})}
PACK = {"usage": 30, "seat_utilisation": 25, "support": 20, "nps": 15, "late_payment": 10, "champion": 20}
OWN_WEIGHT = 10
LISTS = {"integrations_live": "key_integrations", "milestone_progress": "success_milestones"}


def fits(profile, signal):
    """False only when a stated dimension rules the signal out; True when one calls for it; None when nothing says."""
    rule = CATALOGUE.get(signal, (0, {}))[1]
    if signal in LISTS and profile.get(LISTS[signal]):
        return True
    stated = [(d, vals) for d, vals in rule.items() if profile.get(d)]
    return profile[stated[0][0]] in stated[0][1] if stated else None


def start_weights(profile, present):
    """What each signal in the data weighs at the start; 0 when the stated profile rules it out and does not weight it."""
    out = {}
    for s in present:
        own = profile.get("signals", {}).get(s, {}).get("weight")
        out[s] = own if own is not None else 0 if fits(profile, s) is False else CATALOGUE.get(s, (OWN_WEIGHT,))[0]
    return out


def band(score, coverage):
    if score is None or coverage < MIN_COVERAGE:
        return None
    return "Green" if score >= GREEN else "Yellow" if score >= RED else "Red"


def weighted(values, weights):
    """-> (score, coverage): the mean over the signals the account has; coverage is their share of all the weight."""
    total = sum(weights.values())
    have = {s: v for s, v in values.items() if v is not None and weights.get(s)}
    w = sum(weights[s] for s in have)
    return (sum(weights[s] * v for s, v in have.items()) / w if w else None), (w / total if total else 0.0)


def auc(pairs):
    """pairs: (score, left or shrank). The chance that one that left scored below one that stayed, ties half."""
    a, b = [s for s, e in pairs if e], [s for s, e in pairs if not e]
    return sum(1.0 if x < y - 1e-9 else 0.5 if abs(x - y) <= 1e-9 else 0.0 for x in a for y in b) / (len(a) * len(b)) if a and b else None


def coin_toss(events, others):
    half = 1.96 * math.sqrt((events + others + 1) / (12 * events * others))
    return 0.5 - half, 0.5 + half


def third_lift(pairs):
    """Event rate of the lowest-scoring third over the rate of all; None when the third is not a clean cut."""
    n, rows = len(pairs), sorted(pairs, key=lambda p: p[0])
    k = n // 3
    if not n or n % 3 or rows[k][0] - rows[k - 1][0] <= 1e-9:
        return None
    return (sum(e for _, e in rows[:k]) / k) / (sum(e for _, e in rows) / n)


def verdict(pairs, margin=0.0):
    """The method's verdict, or None when the AUC is within `margin` of an edge of the coin-toss band."""
    events, n = sum(e for _, e in pairs), len(pairs)
    if events < BAR_EVENTS or n < BAR_N:
        return "small sample"
    a, (lo, hi) = auc(pairs), coin_toss(events, n - events)
    if min(abs(a - lo), abs(a - hi)) < margin:
        return None
    return "points the wrong way" if a < lo else "predicts" if a > hi else "predicts nothing"


def recommended(rows, start, current_only=("champion",), ruled_out=()):
    """rows: signal -> (auc, verdict). None when two ways of rounding would give different whole numbers."""
    edge = {s: a - 0.5 for s, (a, v) in rows.items() if v == "predicts" and s not in ruled_out}
    rough = {s: round(a, 2) - 0.5 for s, (a, v) in rows.items() if v == "predicts" and s not in ruled_out}
    out = {}
    for s in start:
        if s in edge:
            x, y = 100 * edge[s] / sum(edge.values()), 100 * rough[s] / sum(rough.values())
            if round(x) != round(y) or abs(x - math.floor(x) - 0.5) < 0.02:
                return None
            out[s] = round(x)
        elif s in current_only or (s in rows and rows[s][1] == "small sample" and s not in ruled_out):
            out[s] = start[s]
        else:
            out[s] = 0
    return out


class Book:
    """Accounts, contracts, ARR movements and dated signals, with every scaled value read off the method's table."""

    def __init__(self, asof, profile):
        self.asof, self.profile = asof, profile
        self.accounts = {}   # name -> {value, start, months, commitment, rate, status, joined}
        self.raw = {}        # signal -> {account: {day: raw}}
        self.moves = {}      # account -> {"joined": month index day, "events": [(day first of month, kind, share, unavoidable)]}
        self.champion = {}   # account -> 0, 40 or 100
        self.scales = {}     # own signal -> (direction, scale)
        self._ranks = {}

    def forget(self):
        self._ranks = {}

    # ---- one scaled value

    def scaled(self, signal, account, day, reading):
        if signal == "champion":
            return self.champion.get(account)
        if signal == "commitment_burn":
            return self.burn(account, day, reading)
        raw = self.raw.get("support" if signal == "support_by_tier" else signal, {}).get(account, {})
        if day not in raw:
            return None
        v = raw[day]
        if signal in ("usage", "seat_utilisation"):
            return min(100.0, 100.0 * v[0] / v[1])
        if signal == "support":
            return 100.0 if v <= 0 else 70.0 if v <= 2 else 30.0
        if signal == "nps":
            return 100.0 if v >= 9 else 60.0 if v >= 7 else 10.0
        if signal == "late_payment":
            return 100.0 if v <= 0 else 50.0 if v <= 30 else 10.0
        if signal in LISTS and isinstance(v, (list, tuple)):
            return 100.0 * sum(v) / len(v)
        direction, scale = self.scales.get(signal, ("higher", None))
        if signal in ("api_keys_active", "active_users_trend", "transaction_volume"):
            scale = "trend"
        elif signal in ("milestone_progress", "plan_limit_used"):
            scale = "share"
        elif signal == "csm_sentiment":
            scale = "score"
        elif signal == "support_by_tier":
            direction = "lower"
        if scale == "trend":
            before = [d for d in raw if 20 <= day - d <= 45]
            if not before or not raw[max(before)]:
                return None
            out = min(100.0, 100.0 * v / raw[max(before)])
        elif scale == "share":
            out = 100.0 * v if v <= 1 else float(v)
        elif scale == "score":
            out = {"green": 100.0, "yellow": float(reading.colour), "red": 0.0}[v] if isinstance(v, str) else float(v)
        else:
            out = self.rank(signal, account, day, reading.pct)
        return out if out is None or direction == "higher" else 100.0 - out

    def rank(self, signal, account, day, how):
        tiered = signal == "support_by_tier"
        mine = self.tier(account) if tiered else 0
        key = (signal, day, mine)
        if key not in self._ranks:
            raw = self.raw["support" if tiered else signal]
            self._ranks[key] = sorted(days[day] for a, days in raw.items() if day in days and (not tiered or self.tier(a) == mine))
        vals = self._ranks[key]
        v, n = self.raw["support" if tiered else signal][account][day], len(vals)
        below, equal = sum(x < v for x in vals), sum(x == v for x in vals)
        if n < 2:
            return None
        return 100.0 * {"below": below / (n - 1), "mid": (below + equal / 2) / n, "upto": (below + equal) / n,
                        "spread": (below + (equal - 1) / 2) / (n - 1)}[how]

    def tier(self, account):
        order = sorted(self.accounts, key=lambda a: self.accounts[a]["value"])
        if "_tiers" not in self._ranks:
            self._ranks["_tiers"] = {a: 3 * i // len(order) for i, a in enumerate(order)}
        return self._ranks["_tiers"][account]

    def burn(self, account, day, reading):
        c = self.accounts[account]
        if not c.get("commitment"):
            return None
        months = min(c["months"], max(0, (cm.ymd(day + 1)[0] - cm.ymd(c["start"])[0]) * 12 + cm.ymd(day + 1)[1] - cm.ymd(c["start"])[1]))
        if not months:
            return None
        used = sum(self.used(account, i) for i in range(months)) / c["commitment"]
        term = cm.add_months(c["start"], c["months"]) - c["start"]
        share = {"days": (day - c["start"]) / term, "days+1": (day - c["start"] + 1) / term, "months": months / c["months"]}[reading.burn]
        return min(100.0, 100.0 * used / share)

    def used(self, account, i):
        c = self.accounts[account]
        return round(c["commitment"] / c["months"] * c["rate"], 1)

    # ---- outcomes

    def outcomes(self, share, only=None):
        """-> [(account, month start, event kind or None, left out because)]: one per account, its first churn or fall of ARR by `share`."""
        last, out = cm.month_start(self.asof), []
        for a, m in self.moves.items():
            if only is not None and a not in only:
                continue
            real = [e for e in m["events"] if e[1] == "churn" or e[2] >= share]
            if real:
                day, kind, _, unavoidable = min(real)
                out.append((a, day, kind, "unavoidable" if unavoidable else None))
            else:
                out.append((a, last, None, None))
        return out

    def lead_day(self, account, month, reading, signals):
        due = (month if reading.day == "first" else cm.add_months(month, 1) - 1) - LEAD
        days = {d for s in signals for d in self.raw.get(s, {}).get(account, {}) if due - WINDOW <= d <= due}
        return max(days) if days else None

    def history(self, signals, reading, share, only=None):
        """-> {account: (event?, {signal: scaled value at the lead})} and the counts left out."""
        out, counts = {}, {"churn": 0, "contraction": 0, "unavoidable": 0, "new": 0}
        dated = [s for s in self.raw]
        for a, month, kind, left_out in self.outcomes(share, only):
            if left_out:
                counts["unavoidable"] += 1
                continue
            day = self.lead_day(a, month, reading, dated)
            if day is None:
                continue
            if cm.add_months(self.moves[a]["joined"], TENURE) > day:
                counts["new"] += 1
                continue
            if kind:
                counts[kind] += 1
            out[a] = (bool(kind), {s: self.scaled(s, a, day, reading) for s in signals if s != "champion"})
        return out, counts

    def now(self, account, signals, reading):
        days = [d for s in self.raw for d in self.raw[s].get(account, {}) if d <= self.asof]
        return {s: self.scaled(s, account, max(days), reading) for s in signals} if days else {}


def pairs(history, signal):
    return [(v[signal], e) for e, v in history.values() if v.get(signal) is not None]


def score_pairs(history, weights):
    out = []
    for e, v in history.values():
        s, cov = weighted(v, {k: w for k, w in weights.items() if k != "champion"})
        if s is not None and cov >= MIN_COVERAGE:
            out.append((s, e))
    return out


def agreed(values, places=None, spread=0.0):
    """The one value every reading gives, else None."""
    values = list(values)
    if not values or any(v is None for v in values):
        return None
    if places is None:
        return values[0] if all(v == values[0] for v in values) else None
    lo, hi = min(values), max(values)
    if hi - lo > spread or (not spread and len({round(v - 1e-6, places) for v in values} | {round(v + 1e-6, places) for v in values}) > 1):
        return None
    return round(sum(values) / len(values), places)
