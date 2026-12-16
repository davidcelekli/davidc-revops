"""Shared parts of the new-outputs lane: the ledger writer, check builders and the arithmetic every area uses.

The arithmetic is written from the wiki pages in WIKI (new_outputs.py) and the spec of the new outputs. No skill is imported
or run. A generator that would put an expected value on a rounding tie, or within 2% of the look-alike it is meant to be told
apart from, raises Retry and is drawn again, so a check never turns on how a tool rounds .5."""
import csv
import datetime as dt
import io
import json
import math
import statistics
from pathlib import Path

import common as cm

SUB = "x-new"
TOL = 0.005
SCRIPTS = {"pipeline-forecast": "revops-pipeline-health-forecast/scripts/pipeline_forecast.py", "renewals": "revops-renewals/scripts/renewals.py",
           "deal-desk": "revops-deal-desk/scripts/deal_check.py", "data-audit": "revops-crm-data-audit/scripts/data_audit.py",
           "territories": "revops-territories/scripts/territories.py", "icp-scoring": "revops-icp-scoring/scripts/icp_score.py",
           "lead-lifecycle": "revops-lead-lifecycle/scripts/lead_lifecycle.py", "win-loss": "revops-win-loss/scripts/win_loss.py",
           "billing-collections": "revops-billing-collections/scripts/billing_collections.py",
           "marketing-performance": "revops-marketing-performance/scripts/marketing_performance.py"}
EXTRA_PEOPLE = ("Wrenna Ostqual", "Tavi Brelloux", "Jorrit Nyvane", "Sela Quorrin", "Maren Holtvik", "Idris Palloway", "Runa Teskell", "Corin Dasquet",
                "Petra Lindomar", "Anselm Crake", "Vesna Orrick", "Hollin Marsk")
STYLES = ("plain", "spaced headers", "day-first dates", "amounts with a code")


class Retry(Exception):
    pass


# ------------------------------------------------------------------ arithmetic

def rnd(x, places):
    """x rounded; a tie is drawn again because tools round .5 both ways."""
    scaled = x * 10 ** places
    if abs(abs(scaled) % 1 - 0.5) < 1e-6:
        raise Retry(f"{x} ties at {places} decimals")
    return round(x, places)


def apart(value, lookalike, share=0.02):
    """The plant only counts if the wrong reading gives another number."""
    if value is not None and lookalike is not None and abs(value - lookalike) <= share * max(abs(value), abs(lookalike), 1e-9):
        raise Retry(f"{value} looks like {lookalike}")


def median(xs):
    return statistics.median(xs)


def p90(xs):
    """Nearest rank as the spec writes it: sorted[min(n - 1, int(0.9 n))]."""
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(0.9 * len(xs) + 1e-9))]


def business_hours(a, b, opens=9, closes=17):
    """Hours from a to b, Monday to Friday, opens to closes; both stamps are local wall times."""
    total, day = 0.0, a.date()
    while day <= b.date():
        if day.weekday() < 5:
            lo, hi = max(a, dt.datetime.combine(day, dt.time(opens))), min(b, dt.datetime.combine(day, dt.time(closes)))
            total += max(0.0, (hi - lo).total_seconds() / 3600)
        day += dt.timedelta(days=1)
    return total


def wilson(k, n, z=1.959964):
    p, zz = k / n, z * z
    mid, half = (p + zz / (2 * n)) / (1 + zz / n), z / (1 + zz / n) * math.sqrt(p * (1 - p) / n + zz / (4 * n * n))
    return max(0.0, mid - half), min(1.0, mid + half)


def two_proportions(k1, n1, k2, n2):
    """Two-sided p of the pooled two-proportion z-test."""
    p = (k1 + k2) / (n1 + n2)
    if p in (0, 1):
        return 1.0
    z = (k2 / n2 - k1 / n1) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return math.erfc(abs(z) / math.sqrt(2))


def month(day, k=0):
    """YYYY-MM of the month k months from the one that holds `day`."""
    return cm.month_key(cm.add_months(cm.month_start(day), k))


def first(mon):
    return cm.day(mon + "-01")


def last(mon):
    return cm.add_months(first(mon), 1) - 1


def fy_label(day, fy):
    """2026-Q1 for a calendar year, FY2027-Q1 for any other, named for the year the fiscal year ends in."""
    return ("" if fy == 1 else "FY") + cm.fiscal_quarter(day, fy)


# ------------------------------------------------------------------ cells that a company writes its own way

class Day(int):
    pass


class Money(float):
    """An amount, with the currency its cell would carry. `coded`: the cell always shows the code, because no column does."""
    def __new__(cls, value, cur, coded=False):
        x = float.__new__(cls, round(value, 2))
        x.cur, x.coded = cur, coded
        return x


def cell(v, style):
    if isinstance(v, Day):
        y, m, d = cm.ymd(v)
        return f"{d:02d}/{m:02d}/{y}" if style == "day-first dates" else cm.iso(v)
    if isinstance(v, Money):
        if style == "amounts with a code" and v.cur:
            return f"{v.cur} {v:,.2f}"
        return f"{v.cur} {v:.2f}" if v.coded and v.cur else f"{v:.2f}"
    return "" if v is None else v


class Lane:
    def __init__(self, world, data_dir):
        self.w, self.c = world, world["company"]
        self.slug, self.dir = self.c["slug"], Path(data_dir)
        self.cur, self.fy, self.asof = self.c["home_currency"], self.c["fy_start_month"], cm.day(self.c["as_of"])
        self.others = [x for x in self.c["currencies"] if x != self.cur]
        self.scale = {"micro": 1, "small": 1, "mid": 2, "large": 3, "mega": 4}[self.c["size_band"]]
        won = [o["amount"] for o in world["opportunities"] if o["status"] == "won" and o["currency"] == self.cur and o["amount"]]
        self.unit = max(1000.0, float(round(median(won) if won else 10000.0, -2)))
        self.accounts = [a for a in world["accounts"] if not a.get("duplicate_of")]
        self.names = list(dict.fromkeys(a["name"] for a in self.accounts))
        sellers = [e["name"] for e in world["employees"] if e["role"] == "ae" and not e.get("departure_date")]
        self.sellers = list(dict.fromkeys(sellers + [n for n in EXTRA_PEOPLE if n not in {e["name"] for e in world["employees"]}]))
        self.boss = next((e for e in world["employees"] if e["role"] == "exec" and not e.get("departure_date")), None)
        self.stages = [s["name"] for s in sorted(world["stages"], key=lambda s: s["order"]) if not s["is_closed"] and not s.get("valid_to")]
        self.style = STYLES[int(cm.sha(self.slug + "/new")[:8], 16) % len(STYLES)]
        self.odd = int(cm.sha(self.slug + "/new-odd")[:8], 16) % 2 == 1
        self.jobs, self.checks, self.attempt = [], [], 0

    def money(self, v, cur=None):
        return Money(v, self.cur if cur is None else cur)

    def run(self, part):
        """Draw `part` until no expected value is ambiguous."""
        jobs, checks, why = len(self.jobs), len(self.checks), []
        for self.attempt in range(400):
            try:
                return part(self, cm.stream(self.c["seed"], f"{self.slug}/new_outputs/{part.__name__}/{self.attempt}"))
            except Retry as e:
                why.append(str(e))
                del self.jobs[jobs:], self.checks[checks:]
        raise RuntimeError(f"{self.slug} {part.__name__}: no clean draw; {why[-3:]}")

    def quarters(self, n):
        """The current fiscal quarter and the n before it, newest first: [(label, first day, last day)]."""
        out, d = [], self.asof
        for _ in range(n + 1):
            q = cm.fiscal_quarter(d, self.fy)
            s, e = cm.fiscal_quarter_bounds(q, self.fy)
            out.append((q, s, e))
            d = s - 1
        return out

    def write(self, skill, run, name, rows, cols=None, style=None):
        """One input file. Returns its path as a job sees it."""
        path, style = self.dir / skill / SUB / run / name, style or self.style
        path.parent.mkdir(parents=True, exist_ok=True)
        if name.endswith(".json"):
            path.write_text(json.dumps(rows, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
            return f"{{data}}/{skill}/{SUB}/{run}/{name}"
        cols, days = cols or list(rows[0]), [v for r in rows for v in r.values() if isinstance(v, Day)]
        if style == "day-first dates" and days and not any(cm.ymd(d)[2] > 12 for d in days):
            style = "plain"  # nothing in the file would show which way its dates read
        buf = io.StringIO()
        out = csv.writer(buf, lineterminator="\r\n" if style == "spaced headers" else "\n")
        out.writerow([c.replace("_", " ").title() for c in cols] if style == "spaced headers" else cols)
        for r in rows:
            extra = set(r) - set(cols)
            if extra:
                raise ValueError(f"{name}: columns not named: {extra}")
            out.writerow([cell(r.get(c), style) for c in cols])
        bom = "﻿" if style == "amounts with a code" else ""
        path.write_bytes((bom + buf.getvalue()).encode("utf-8"))
        return f"{{data}}/{skill}/{SUB}/{run}/{name}"

    def job(self, skill, run, args):
        argv = ["python3", "{skills}/" + SCRIPTS[skill]]
        for k, v in args.items():
            argv += [f"--{k}"] + ([] if v is None else [str(v)])
        if skill != "icp-scoring":  # its as-of date is a config key
            argv += ["--as-of", "{as_of}"]
        self.jobs.append({"skill": skill, "run": f"x-new-{run}", "phase": 4, "steps": [{"name": "run", "argv": argv + ["--out", "{run}"]}]})


class Grader:
    """Checks of one run, all about one skill and one finding type."""
    def __init__(self, o, kind, skill, run, page, gaps):
        self.o, self.kind, self.skill, self.run_, self.page, self.gap = o, kind, skill, run, page, gaps.get(kind)

    def add(self, cls, tag, file, loc, expect, note, requires=None, hard=False):
        c = {"id": f"{self.kind[4:].replace('_', '-')}-{self.run_}-{tag}", "skill": self.skill, "run": f"x-new-{self.run_}", "class": cls, "finding_type": self.kind,
             "output_file": file, "locate": loc, "expect": expect, "note": f"{note}; wiki={self.page}" + (f"; spec differs: {self.gap}" if self.gap else "")}
        if requires:
            c["requires"] = requires
        if hard:
            c["hard"] = True
        self.o.checks.append(c)

    def num(self, tag, file, loc, value, note, **kw):
        """A value of 0 is matched exactly: a relative tolerance means nothing there."""
        if abs(value) < 1e-9:
            return self.add("recall", tag, file, exactly(loc, 0), {"hit": True}, note, **kw)
        self.add("numeric", tag, file, loc, {"value": round(float(value), 6), "rel_tol": TOL}, note, **kw)

    def yes(self, tag, file, loc, note, **kw):
        self.add("recall", tag, file, loc, {"hit": True}, note, **kw)

    def no(self, tag, file, loc, note, requires, **kw):
        self.add("decoy", tag, file, loc, {"hit": False}, note, requires=requires, **kw)

    def not_assessed(self, tag, file, status, value, note, present=None):
        """A missing input: the status says so and the figure is not a 0. status and value are locators."""
        self.yes(tag, file, status, f"not assessed: {note}")
        self.no(f"{tag}-not-zero", file, exactly(value, 0), f"no figure, and never a 0: {note}", present or status)


# ------------------------------------------------------------------ locators

def ptr(p, **kw):
    return {"kind": "json_value", "pointer": p, **kw}


def row(field=None, regex=None, **match):
    out = {"kind": "csv_row", "match": match}
    if regex:
        out["regex"] = regex
    return {**out, "field": field} if field else out


def find(p, match, field=None, regex=None):
    out = {"kind": "json_find", "pointer": p, "match": match}
    if regex:
        out["regex"] = regex
    return {**out, "field": field} if field else out


def exactly(loc, value):
    """The same place, holding exactly `value`."""
    out = {k: v for k, v in loc.items() if k != "field"}
    if loc["kind"] == "json_value":
        return {**{k: v for k, v in out.items() if k != "regex_value"}, "equals": value}
    return {**out, "match": {**loc.get("match", {}), loc["field"]: value}}


def na(p):
    """The desk's shape of a missing input: an object with the reason."""
    return ptr(p + "/not_assessed", regex_value=r"\w")


YES = "(?i)^(yes|true|1)$"
