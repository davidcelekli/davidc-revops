"""Expected values computed from a world model, for the value checks in bench/gen/keys.py.

Independent oracle: each function follows the skill's documented method (SKILL.md, references/method.md) on
the world records the exporter writes, and never imports or runs skill code.

- deal-journeys (skills/revops-stage-conversion/references/method.md): the deals, stage history and activities
  as the skill reads them (as of the export date, exit stages dropped, nothing after close), stage conversion
  by deal type and the per-deal engagement variables.
- pipeline-forecast (skills/revops-pipeline-health-forecast/references/method.md): the current quarter's won
  bookings and team target, and the history window's win-rate counts.
- display formats: the dashboards' numeral subset (skills/revops-dashboards/references/method.md, "Format
  strings") and claim-check's builder formats (skills/revops-board-deck-check/references/method.md, "The builder").
  A rendered figure whose exact value sits within 5% of a rounding step's half-way point, or that rounds
  onto an abbreviation boundary, gets no check (None): the skills round values more than once on the way
  (4-decimal fractions, 2-decimal KPI cells), so a figure that close to the line could print either way.

Standard library only, Python 3.10.
"""

import datetime as dt
import re
import statistics

TYPE_TEXT = {"new": "New business", "expansion": "Expansion", "renewal": "Renewal"}
# deal-journeys method.md, config defaults: comm_types; whole words, case and separators ignored
COMM_TYPES = {"email": ["email", "e-mail", "mail"], "call": ["call", "phone", "dial"],
              "meeting": ["meeting", "demo", "visit", "onsite", "video", "zoom"]}
EARLY_WINDOW_DAYS = 30
HALF_STEP_MARGIN = 0.05   # fraction of a display step around its half-way point that gets no check


def d(s):
    return dt.date.fromisoformat(s[:10]) if s else None


def as_of(world):
    return d(world["company"].get("as_of") or "2026-11-30")


def stage_label(world, stage):
    return ((world["company"].get("crm") or {}).get("stage_labels") or {}).get(stage, stage)


def to_home(world, amount, currency):
    """The exporters' home-currency amount: amount x fx_to_home, rounded to cents."""
    if amount is None:
        return None
    fx = world["company"].get("fx_to_home") or {}
    return round(float(amount) * float(fx.get(currency or world["company"]["home_currency"], 1.0)), 2)


# ---------------------------------------------------------------- fiscal calendar

def quarter_start(day, fy_start):
    months = (day.month - fy_start) % 12 // 3 * 3
    m = (fy_start - 1 + months) % 12 + 1
    return dt.date(day.year if m <= day.month else day.year - 1, m, 1)


def quarter_label(day, fy_start):
    """'YYYY-Qn', the fiscal year named for the calendar year it ends in (both skills' method.md)."""
    start_year = day.year if day.month >= fy_start else day.year - 1
    fy = start_year if fy_start == 1 else start_year + 1
    return f"{fy}-Q{(day.month - fy_start) % 12 // 3 + 1}"


def closed_window(world):
    """The 4 full fiscal quarters before the as-of date's quarter: (first day, last day)."""
    fy = world["company"]["fy_start_month"]
    qs = quarter_start(as_of(world), fy)
    start = qs
    for _ in range(4):
        start = quarter_start(start - dt.timedelta(days=1), fy)
    return start, qs - dt.timedelta(days=1)


# ---------------------------------------------------------------- deal-journeys: the data as read

def comm_kind(activity_type):
    t = re.sub(r"[\s_\-/]+", " ", (activity_type or "").strip().lower())
    for kind in ("email", "call", "meeting"):
        for w in COMM_TYPES[kind]:
            if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", t):
                return kind
    return None


def direction(value):
    t = (value or "").strip().lower()
    return "inbound" if t.startswith("in") else ("outbound" if t.startswith("out") else None)


class DealJourneys:
    """The world as deal-journeys reads its export (method.md "Reading the data" and "Activities")."""

    def __init__(self, world):
        self.w = world
        self.as_of = as_of(world)
        self.ws, self.we = closed_window(world)
        self.order = [stage_label(world, s["name"]) for s in sorted(world["stages"], key=lambda s: s["order"])
                      if not s["is_closed"]]
        idx = {s: i for i, s in enumerate(self.order)}
        exit_labels = {stage_label(world, s["name"]) for s in world["stages"] if s["is_closed"]}
        self.deals = {}
        for o in sorted(world["opportunities"], key=lambda o: o["id"]):
            created = d(o["created_date"])
            if created > self.as_of:
                continue   # created after the as-of date (the export leaves it out too)
            status, close = o["status"], d(o["close_date"])
            if status in ("won", "lost") and close > self.as_of:
                status = "open"   # closed after the as-of date: open at as-of
            self.deals[o["id"]] = {"id": o["id"], "account": o["account_id"], "type": TYPE_TEXT[o["type"]],
                                   "created": created, "close": close, "status": status}
        # stage history: entries up to as-of, exit stages dropped, nothing after a closed deal's close date;
        # same-day entries in funnel order
        hist = {}
        for e in world["stage_events"]:
            dl = self.deals.get(e["opportunity_id"])
            day = d(e["entered_date"])
            label = stage_label(world, e["stage"])
            if dl is None or day > self.as_of or label in exit_labels:
                continue
            if dl["status"] in ("won", "lost") and day > dl["close"]:
                continue
            hist.setdefault(dl["id"], []).append((label, day))
        self.hist = {k: sorted(v, key=lambda x: (x[1], idx.get(x[0], len(idx)), x[0])) for k, v in hist.items()}
        # activities: an opportunity id names its deal; account-only rows go to the one deal of the account
        # open that day; nothing before created or after a closed deal's close
        by_account = {}
        for dl in self.deals.values():
            by_account.setdefault(dl["account"], []).append(dl)
        self.acts = {}
        for a in world["activities"]:
            day = d(a["date"])
            if day > self.as_of:
                continue
            if a["opportunity_id"]:
                dl = self.deals.get(a["opportunity_id"])
                if dl is None:
                    continue
            else:
                live = [x for x in by_account.get(a["account_id"], [])
                        if x["created"] <= day <= (x["close"] if x["status"] in ("won", "lost") else self.as_of)]
                if len(live) != 1:
                    continue
                dl = live[0]
            if day < dl["created"] or (dl["status"] in ("won", "lost") and day > dl["close"]):
                continue
            self.acts.setdefault(dl["id"], []).append({"date": day, "type": a["type"], "direction": a["direction"],
                                                       "contact": a.get("contact_id") or ""})

    def in_scope(self, dl):
        if dl["status"] == "open":
            return True
        return dl["status"] in ("won", "lost") and self.ws <= dl["close"] <= self.we

    # ---------- stage conversion (method.md "Stage conversion") ----------

    def conversion(self, deals):
        """{stage: (reached, advanced or None)} over closed deals with history; stages outside the order ignored."""
        idx = {s: i for i, s in enumerate(self.order)}
        reached = {s: 0 for s in self.order}
        for dl in deals:
            got = {s for s, _ in self.hist.get(dl["id"], []) if s in idx}
            if not got:
                continue
            top = max(idx[s] for s in got)
            for s in self.order[:top + 1]:
                reached[s] += 1
        out = {}
        for i, s in enumerate(self.order):
            nxt = self.order[i + 1] if i + 1 < len(self.order) else None
            out[s] = (reached[s], reached[nxt] if nxt else None)
        return out

    def conversion_by_type(self):
        """[(type, stage, reached, advanced, conversion rounded to 3 decimals as the CSV writes it)] for every
        type group and every stage with a next stage and at least one deal reaching it."""
        closed = [dl for dl in self.deals.values() if dl["status"] in ("won", "lost") and self.in_scope(dl)]
        rows = []
        for g in sorted({dl["type"] for dl in closed}):
            conv = self.conversion([dl for dl in closed if dl["type"] == g])
            for s in self.order:
                reached, adv = conv[s]
                if adv is None or not reached:
                    continue
                rows.append((g, s, reached, adv, round(adv / reached, 3)))
        return rows

    # ---------- per-deal variables (method.md "Per-deal variables") ----------

    def engagement(self, oid):
        dl = self.deals[oid]
        closed = dl["status"] in ("won", "lost")
        end = dl["close"] if closed else self.as_of
        life = (end - dl["created"]).days
        acts = self.acts.get(oid, [])
        kinds = [comm_kind(a["type"]) for a in acts]
        comm_days = sorted({a["date"] for a, k in zip(acts, kinds) if k})
        gaps = [(b - a).days for a, b in zip(comm_days, comm_days[1:])]
        marks = [dl["created"]] + comm_days + [end]
        # stage path: consecutive repeats are one visit
        path = []
        for s, day in self.hist.get(oid, []):
            if not path or path[-1][0] != s:
                path.append((s, day))
        changes = [(b - a).days for (_, a), (_, b) in zip(path, path[1:])]
        to_change = []
        for _, day in path[1:]:
            before = [c for c in comm_days if c <= day]
            if before:
                to_change.append((day - before[-1]).days)
        weeks = max(life, 7) / 7
        comms = sum(1 for k in kinds if k)
        return {
            "life_days": life,
            "contacts_engaged": len({a["contact"] for a in acts if a["contact"]}),
            "touchpoints": len(acts),
            "emails": kinds.count("email"), "calls": kinds.count("call"), "meetings": kinds.count("meeting"),
            "communications": comms,
            "inbound": sum(1 for a in acts if direction(a["direction"]) == "inbound"),
            "outbound": sum(1 for a in acts if direction(a["direction"]) == "outbound"),
            "median_gap_days": statistics.median(gaps) if gaps else None,
            "max_gap_days": max(gaps) if gaps else None,
            "longest_silence_days": max((b - a).days for a, b in zip(marks, marks[1:])),
            "days_since_last_comm": (end - comm_days[-1]).days if comm_days else None,
            "stage_entries": len(self.hist.get(oid, [])),
            "median_days_between_stage_changes": statistics.median(changes) if changes else None,
            "median_days_last_comm_to_stage_change": statistics.median(to_change) if to_change else None,
            "communications_per_week": comms / weeks,
        }


# variables graded per sampled deal: (column, kind) - "count" exact, "days" exact, "rate" numeric
ENGAGEMENT_COLUMNS = ["contacts_engaged", "touchpoints", "communications", "meetings", "median_gap_days",
                      "max_gap_days", "longest_silence_days", "days_since_last_comm",
                      "median_days_between_stage_changes"]


# ---------------------------------------------------------------- pipeline-forecast

def pipeline_totals(world):
    """Current fiscal quarter's won bookings (home currency) and team bookings target; the history window's
    won / lost / no-decision counts and the used win rate (broad when no-decisions are identifiable)."""
    fy = world["company"]["fy_start_month"]
    a = as_of(world)
    qs = quarter_start(a, fy)
    q = quarter_label(a, fy)
    visible = [o for o in world["opportunities"] if d(o["created_date"]) <= a]
    won_qtd = round(sum(to_home(world, o["amount"], o["currency"]) for o in visible
                        if o["status"] == "won" and qs <= d(o["close_date"]) <= a), 2)
    target = [t for t in world.get("targets", []) if t["metric"] == "bookings" and t["period"] == q
              and not t["owner_id"]]
    ws, we = closed_window(world)
    closed = [o for o in visible if o["status"] in ("won", "lost") and ws <= d(o["close_date"]) <= we]
    won = sum(1 for o in closed if o["status"] == "won")
    nd = sum(1 for o in closed if o["status"] == "lost" and "no decision" in (o.get("loss_reason") or "").lower())
    lost = len(closed) - won - nd
    n = won + lost + nd if nd else won + lost
    return {"period": q, "won_qtd": won_qtd,
            "target": to_home(world, target[0]["target"], target[0]["currency"]) if target else None,
            "won": won, "lost": lost, "no_decision": nd, "used_n": n,
            "used_count": won / n if n else None, "used": "broad" if nd else "narrow"}


# ---------------------------------------------------------------- display formats

def _near_half(x, step):
    """True when x is within HALF_STEP_MARGIN of a step of the half-way point between two printed values."""
    r = abs(x) / step
    return abs(r - int(r) - 0.5) < HALF_STEP_MARGIN


def _half_up(x, step):
    n = int(abs(x) / step + 0.5)
    return n * step


def numeral_abbrev(x, decimals=1):
    """numeral.js '0.0a' (dashboards method.md: k, m, b, t lower case; half away from zero), without the
    currency prefix; None near a rounding boundary."""
    for unit, suffix in ((1e12, "t"), (1e9, "b"), (1e6, "m"), (1e3, "k"), (1.0, "")):
        if abs(x) >= unit:
            break
    step = 10 ** -decimals
    v = abs(x) / unit
    if _near_half(v, step) or _half_up(v, step) >= 1000 - step / 2 and suffix != "t":
        return None
    return ("-" if x < 0 else "") + f"{_half_up(v, step):.{decimals}f}" + suffix


def percent_1(x):
    """'0.0%' of a value already in percent units; None near a boundary."""
    if _near_half(x, 0.1):
        return None
    return f"{_half_up(x, 0.1):.1f}%"


PACK_SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£"}   # bench/gen/export_claims.py config currency_symbol; else '$'


def pack_money(x, symbol):
    """claim-check builder: '$1.22M' from 1,000,000, '$692k' from 10,000, else whole dollars with commas (half
    up); None near a rounding or format boundary."""
    a = abs(x)
    if a >= 1e6:
        if _near_half(a / 1e6, 0.01):
            return None
        body = f"{_half_up(a / 1e6, 0.01):.2f}M"
    elif a >= 1e4:
        if _near_half(a / 1e3, 1) or _half_up(a / 1e3, 1) >= 1000:
            return None
        body = f"{int(_half_up(a / 1e3, 1))}k"
    else:
        if _near_half(a, 1) or _half_up(a, 1) >= 10000:
            return None
        body = f"{int(_half_up(a, 1)):,}"
    return ("-" if x < 0 else "") + symbol + body


def pack_percent(x):
    if _near_half(x, 1):
        return None
    return f"{int(_half_up(x, 1))}%"


def pack_count(n):
    return f"{int(n):,}"
