#!/usr/bin/env python3
"""Audit generated bench worlds, their exports and keys before any skill runs (DESIGN section 5).

For each company it checks, in order:
  schema       world.json validates against bench/schema/world.v1.json
  refs         foreign keys resolve, ids unique, plant record ids exist (bench/gen/validate.py)
  dates        created <= stage dates <= close, ordered stage history, close-date and field-change chains
  snapshots    stored snapshots equal the world replayed to each snapshot date
  billing      recurring invoices (+/- credit notes, amendments, uplift, free months) equal the contract rate
  arr          ARR bridge foots month to month and equals the active contracts at each month end
  pricing      line items follow the price book (list at date, net = list x (1 - discount)), amounts foot,
               cpq total plants equal price-book arithmetic
  documents    every document's ground truth equals its contract and its own blocks
  events       every roster event is in the world and leaves its traces
  realism      archetype bands from bench/archetypes.json (warn near an edge, fail outside)
  privacy      only *.example and the designated free-mail domains, brand blocklist, secret-like strings,
               forbidden project names
  exports      every export row traces to a world entity (bench/data/<slug>/)
  keys         key validates, fingerprint = world, plant ids exist, every record id it names is in the exports
  determinism  the generator run twice gives byte-identical world.json, equal to the committed one

A failure whose records belong to a registered plant of a skill that plants that kind of break (for
example a duplicate invoice planted for deal-desk) is reported as 'planted', not as a failure.

Usage:
  python3 bench/audit_world.py                       # every world under bench/worlds (+ roster check)
  python3 bench/audit_world.py --slug lumenquay --skip-determinism
  python3 bench/audit_world.py --world bench/fixtures/tiny/world.json --key bench/fixtures/tiny/key.json \
      --skip-exports --skip-determinism --out /tmp/audit
Writes <out>/AUDIT.md and <out>/audit.json (default out: bench/reports/audit). Exit 0 = no hard failure,
1 = hard failures, 2 = usage error.
"""
import argparse
import codecs
import concurrent.futures
import csv
import datetime
import hashlib
import importlib.util
import io
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import zipfile

BENCH = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BENCH)
REL_TOL = 0.005
SECTIONS = ["schema", "refs", "dates", "snapshots", "billing", "arr", "pricing", "documents", "events", "realism",
            "privacy", "exports", "keys", "determinism"]
MAX_FINDINGS_PER_CHECK = 25
DEFAULT_GEN_CMD = "python3 bench/gen/world.py --only {slug} --out {out}"

# Which plants may legitimately break which audit check: (plant skill, finding_type regex). A failure is
# 'planted' only when it shares a record with such a plant.
EXEMPT = {
    "dates": (("data-audit", r"."),),
    "billing": (("deal-desk", r"bill|invoice|uplift|credit|amend|reconcil|rebill"),
                ("renewals", r"uplift_not_applied")),
    "arr_tie": (("renewals", r"conflict|disagree|mismatch"), ("claim-check", r"conflict|disagree|mismatch")),
    "pricing": (("deal-desk", r"discount|price|sku|bunch|approv|amount"),
                ("cpq", r"discount|price|sku|catalog|problem|missing|inactive")),
    "documents": (("renewals", r"conflict|disagree|mismatch"), ("doc-extract", r"conflict|disagree|mismatch")),
    "refs": (("data-audit", r"orphan|owner|depart|missing|dangling|duplicate"),
             ("territories", r"orphan|owner|depart")),
}


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def validator():
    return _load_module("bench_validate", os.path.join(BENCH, "gen", "validate.py"))


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- dates and numbers

def D(s):
    if not s or not isinstance(s, str):
        return None
    try:
        return datetime.date.fromisoformat(s[:10])
    except ValueError:
        return None


def midx(d):
    """Month index of a date (or 'YYYY-MM')."""
    if isinstance(d, str):
        return int(d[:4]) * 12 + int(d[5:7]) - 1
    return d.year * 12 + d.month - 1


def mlabel(i):
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def month_end(i):
    y, m = i // 12, i % 12 + 1
    nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
    return nxt - datetime.timedelta(days=1)


def period_months(ps, pe):
    """Month indexes a billing period covers (aligned periods give whole months)."""
    end_excl = pe + datetime.timedelta(days=1)
    if end_excl.day == ps.day:
        n = midx(end_excl) - midx(ps)
    else:
        n = max(1, int(round((end_excl - ps).days / 30.4375)))
    return list(range(midx(ps), midx(ps) + max(n, 1)))


def close(a, b, rel=REL_TOL, abs_tol=0.01):
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= max(abs_tol, rel * max(abs(float(a)), abs(float(b))))


def fnum(x):
    if isinstance(x, bool) or x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x).replace(",", "").strip())
    except ValueError:
        return None


# ---------------------------------------------------------------- findings

class Audit:
    def __init__(self, slug, world):
        self.slug = slug
        self.world = world
        self.findings = []
        self.ran = {}
        self.metrics = {}
        self._count = {}
        self._plant_by_record = {}
        for p in (world or {}).get("plants", []) or []:
            for rid in p.get("record_ids", []):
                self._plant_by_record.setdefault(rid, []).append((p["id"], p["skill"], p.get("finding_type", "")))

    def planted(self, records, exempt_key):
        rules = EXEMPT.get(exempt_key, ())
        out = []
        for rid in records:
            for pid, skill, ftype in self._plant_by_record.get(rid, []):
                if pid not in out and any(skill == s and re.search(rx, ftype) for s, rx in rules):
                    out.append(pid)
        return sorted(out)

    def add(self, section, check, severity, message, records=(), exempt_key=None):
        records = [r for r in records if r]
        plants = self.planted(records, exempt_key) if (exempt_key and severity == "fail") else []
        if plants:
            severity = "planted"
        key = (section, check, severity)
        self._count[key] = self._count.get(key, 0) + 1
        if self._count[key] > MAX_FINDINGS_PER_CHECK:
            return
        f = {"section": section, "check": check, "severity": severity, "message": message,
             "records": sorted(set(records))}
        if plants:
            f["plants"] = plants
        self.findings.append(f)

    def fail(self, section, check, message, records=(), exempt_key=None):
        self.add(section, check, "fail", message, records, exempt_key)

    def warn(self, section, check, message, records=()):
        self.add(section, check, "warn", message, records)

    def info(self, section, check, message, records=()):
        self.add(section, check, "info", message, records)

    def mark(self, section, status=None):
        self.ran[section] = status or "ran"

    def counts(self):
        out = {}
        for (section, check, sev), n in self._count.items():
            out.setdefault(section, {}).setdefault(sev, 0)
            out[section][sev] += n
        return out

    def section_status(self, section):
        if self.ran.get(section, "").startswith("skipped"):
            return "skipped"
        if section not in self.ran:
            return "not run"
        c = self.counts().get(section, {})
        if c.get("fail"):
            return "FAIL"
        if c.get("warn"):
            return "WARN"
        return "PASS"

    def hard_failures(self):
        return sum(c.get("fail", 0) for c in self.counts().values())

    def to_json(self):
        counts = self.counts()
        return {
            "slug": self.slug,
            "ok": self.hard_failures() == 0,
            "sections": {s: {"status": self.section_status(s), "note": self.ran.get(s, ""),
                             "fail": counts.get(s, {}).get("fail", 0), "warn": counts.get(s, {}).get("warn", 0),
                             "planted": counts.get(s, {}).get("planted", 0)} for s in SECTIONS},
            "metrics": self.metrics,
            "findings": sorted(self.findings, key=lambda f: (SECTIONS.index(f["section"]) if f["section"] in SECTIONS
                                                            else 99, f["check"], f["severity"], f["message"])),
        }


# ---------------------------------------------------------------- world helpers

def by_id(rows, key="id"):
    return {r[key]: r for r in rows or [] if isinstance(r, dict) and key in r}


def group(rows, key):
    out = {}
    for r in rows or []:
        out.setdefault(r.get(key), []).append(r)
    return out


def fx(world, amount, frm, to):
    rates = world["company"].get("fx_to_home") or {}
    if frm == to or amount is None:
        return amount
    if frm in rates and to in rates and rates[to]:
        return amount * rates[frm] / rates[to]
    return amount


def list_price_at(world, sku, day, currency=None):
    """Product list price in effect on `day` (price_changes replay), converted to `currency`."""
    prod = by_id(world.get("products"), "sku").get(sku)
    if prod is None:
        return None
    changes = sorted([c for c in world.get("price_changes", []) if c["sku"] == sku],
                     key=lambda c: c["effective_date"])
    price, cur = prod.get("list_price"), prod.get("currency")
    if changes:
        before = [c for c in changes if D(c["effective_date"]) <= day] if day else changes
        if before:
            price, cur = before[-1]["list_price"], before[-1]["currency"]
        else:
            price, cur = changes[0]["old_list_price"], changes[0]["currency"]
    if price is None:
        return None
    return fx(world, float(price), cur, currency or cur)


# ---------------------------------------------------------------- sections

def check_schema(a, world, schema_path):
    V = validator()
    schema = read_json(schema_path)
    errors = V.validate(world, schema)
    for e in errors:
        a.fail("schema", "world.v1", str(e))
    a.mark("schema")
    return V, schema


def check_refs(a, world, V, schema):
    for e in V.check_refs(world, schema):
        rid = re.findall(r"'([^']+)' not found", e)
        a.fail("refs", "foreign_key", e, rid, exempt_key="refs")
    c = world.get("company", {})
    if c.get("domain") != f"{c.get('slug')}.example":
        a.fail("refs", "company_domain", f"company domain {c.get('domain')!r} is not <slug>.example")
    a.mark("refs")


def check_dates(a, world):
    as_of = D(world["company"]["as_of"])
    stages = by_id(world.get("stages"), "name")
    ev_by_opp = group(world.get("stage_events"), "opportunity_id")
    for o in world.get("opportunities", []):
        oid, created = o["id"], D(o["created_date"])
        if created and created > as_of:
            a.fail("dates", "created_after_as_of", f"{oid} created {o['created_date']} after as_of", [oid], "dates")
        evs = ev_by_opp.get(oid, [])
        if not evs:
            a.fail("dates", "no_stage_history", f"{oid} has no stage events", [oid], "dates")
            continue
        days = [D(e["entered_date"]) for e in evs]
        if any(days[i] < days[i - 1] for i in range(1, len(days))):
            a.fail("dates", "stage_history_order", f"{oid} stage events are not time-ordered", [oid], "dates")
        if created and min(days) > created:
            a.warn("dates", "first_stage_after_created", f"{oid} created {created} but first enters a stage on "
                   f"{min(days)}", [oid])
        if created and min(days) < created:
            a.fail("dates", "stage_before_created", f"{oid} enters a stage on {min(days)} before created {created}",
                   [oid], "dates")
        last = max(range(len(evs)), key=lambda i: (days[i], i))
        if evs[last]["stage"] != o["stage"]:
            a.fail("dates", "final_stage", f"{oid} stage {o['stage']!r} but latest stage event is "
                   f"{evs[last]['stage']!r}", [oid], "dates")
        st = stages.get(o["stage"])
        if st is not None:
            want = ("won" if st["is_won"] else "lost") if st["is_closed"] else "open"
            if o["status"] != want:
                a.fail("dates", "status_vs_stage", f"{oid} status {o['status']} but stage {o['stage']} means {want}",
                       [oid], "dates")
        closed_days = [days[i] for i, e in enumerate(evs) if stages.get(e["stage"], {}).get("is_closed")]
        if o["status"] in ("won", "lost"):
            cd = D(o["close_date"])
            if cd and max(days) > cd:
                a.fail("dates", "stage_after_close", f"{oid} stage event {max(days)} after close {cd}", [oid], "dates")
            if cd and closed_days and closed_days[-1] != cd:
                a.fail("dates", "close_date_vs_closing_stage",
                       f"{oid} close_date {cd} but closing stage entered {closed_days[-1]}", [oid], "dates")
            if cd and created and cd < created:
                a.fail("dates", "close_before_created", f"{oid} closes {cd} before created {created}", [oid], "dates")
        elif max(days) > as_of:
            a.fail("dates", "stage_after_as_of", f"{oid} stage event after as_of", [oid], "dates")
    # close-date chains
    opps = by_id(world.get("opportunities"))
    for oid, rows in sorted(group(world.get("close_date_changes"), "opportunity_id").items()):
        o = opps.get(oid)
        if o is None:
            continue
        rows = sorted(rows, key=lambda r: r["changed_at"])
        prev = o["original_close_date"]
        for r in rows:
            if r["from_close_date"] != prev:
                a.fail("dates", "close_date_chain", f"{oid} change on {r['changed_at']} moves from "
                       f"{r['from_close_date']} but the close date was {prev}", [oid], "dates")
            if D(r["changed_at"]) and D(o["created_date"]) and D(r["changed_at"]) < D(o["created_date"]):
                a.fail("dates", "change_before_created", f"{oid} close date changed before creation", [oid], "dates")
            if D(r["changed_at"]) and D(r["changed_at"]) > as_of:
                a.fail("dates", "change_after_as_of", f"{oid} close date changed after as_of", [oid], "dates")
            prev = r["close_date"]
        if prev != o["close_date"]:
            a.fail("dates", "close_date_chain", f"{oid} close_date {o['close_date']} but last change sets {prev}",
                   [oid], "dates")
    for o in world.get("opportunities", []):
        if o["id"] not in group(world.get("close_date_changes"), "opportunity_id") and \
                o["close_date"] != o["original_close_date"]:
            a.fail("dates", "close_date_chain", f"{o['id']} close_date differs from original with no change logged",
                   [o["id"]], "dates")
    # field-change chains
    chains = {}
    for r in world.get("opportunity_changes", []):
        chains.setdefault((r["opportunity_id"], r["field"]), []).append(r)
    for (oid, field), rows in sorted(chains.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        o = opps.get(oid)
        if o is None:
            continue
        rows = sorted(rows, key=lambda r: r["changed_at"])
        for prev, cur in zip(rows, rows[1:]):
            if not _same(prev["new"], cur["old"]):
                a.fail("dates", "field_change_chain", f"{oid}.{field} change on {cur['changed_at']} starts from "
                       f"{cur['old']!r}, previous set {prev['new']!r}", [oid], "dates")
        if field in o and not _same(rows[-1]["new"], o[field]):
            a.fail("dates", "field_change_chain", f"{oid}.{field} is {o[field]!r} but last change sets "
                   f"{rows[-1]['new']!r}", [oid], "dates")
        for r in rows:
            if D(r["changed_at"]) and D(r["changed_at"]) > as_of:
                a.fail("dates", "change_after_as_of", f"{oid}.{field} changed after as_of", [oid], "dates")
    for e in world.get("employees", []):
        h, r, d = D(e["hire_date"]), D(e.get("ramp_end_date")), D(e.get("departure_date"))
        if h and r and r < h:
            a.fail("dates", "employee_dates", f"{e['id']} ramp ends before hire", [e["id"]], "dates")
        if h and d and d < h:
            a.fail("dates", "employee_dates", f"{e['id']} leaves before hire", [e["id"]], "dates")
        if h and h > as_of:
            a.fail("dates", "employee_dates", f"{e['id']} hired after as_of", [e["id"]], "dates")
    for c in world.get("contracts", []):
        s, e = D(c["start_date"]), D(c["end_date"])
        if s and e and e < s:
            a.fail("dates", "contract_dates", f"{c['id']} ends before it starts", [c["id"]], "dates")
        elif s and e:
            months = midx(e + datetime.timedelta(days=1)) - midx(s)
            if abs(months - c["term_months"]) > 1:
                a.fail("dates", "contract_term", f"{c['id']} runs {months} months but term_months is "
                       f"{c['term_months']}", [c["id"]], "dates")
    for inv in world.get("invoices", []):
        ps, pe = D(inv.get("period_start")), D(inv.get("period_end"))
        if ps and pe and pe < ps:
            a.fail("dates", "invoice_period", f"{inv['id']} period ends before it starts", [inv["id"]], "dates")
        if D(inv["invoice_date"]) and D(inv["invoice_date"]) > as_of:
            a.fail("dates", "invoice_after_as_of", f"{inv['id']} dated after as_of", [inv["id"]], "dates")
    for acc in world.get("accounts", []):
        cs, ch = D(acc.get("customer_since")), D(acc.get("churn_date"))
        if D(acc["created_date"]) and D(acc["created_date"]) > as_of:
            a.fail("dates", "account_dates", f"{acc['id']} created after as_of", [acc["id"]], "dates")
        if cs and ch and ch < cs:
            a.fail("dates", "account_dates", f"{acc['id']} churns before becoming a customer", [acc["id"]], "dates")
    for act in world.get("activities", []):
        if D(act["date"]) and D(act["date"]) > as_of:
            a.fail("dates", "activity_after_as_of", f"{act['id']} dated after as_of", [act["id"]], "dates")
    sd = world.get("snapshot_dates", [])
    if sd != sorted(set(sd)) or (sd and D(sd[-1]) > as_of):
        a.fail("dates", "snapshot_dates", "snapshot_dates must be sorted, unique and <= as_of")
    a.mark("dates")


def _same(x, y):
    if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
        return close(x, y)
    return x == y


def replay(world):
    """Return f(opp, day) -> state dict per the opportunity_change replay rule (None before creation)."""
    stages = by_id(world.get("stages"), "name")
    ev = {}
    for e in world.get("stage_events", []):
        ev.setdefault(e["opportunity_id"], []).append((D(e["entered_date"]), e["stage"]))
    for k in ev:
        ev[k].sort(key=lambda t: t[0])
    cdc = {}
    for c in world.get("close_date_changes", []):
        cdc.setdefault(c["opportunity_id"], []).append((D(c["changed_at"]), c["close_date"]))
    for k in cdc:
        cdc[k].sort(key=lambda t: t[0])
    ch = {}
    for c in world.get("opportunity_changes", []):
        ch.setdefault((c["opportunity_id"], c["field"]), []).append((D(c["changed_at"]), c["old"], c["new"]))
    for k in ch:
        ch[k].sort(key=lambda t: t[0])

    def field(o, name, t):
        rows = ch.get((o["id"], name))
        if not rows:
            return o.get(name)
        before = [r for r in rows if r[0] <= t]
        return before[-1][2] if before else rows[0][1]

    def state(o, t):
        stage = None
        for d, s in ev.get(o["id"], []):
            if d <= t:
                stage = s
        cd = o["original_close_date"]
        for d, v in cdc.get(o["id"], []):
            if d <= t:
                cd = v
        st = stages.get(stage, {})
        status = ("won" if st.get("is_won") else "lost") if st.get("is_closed") else "open"
        return {"stage": stage, "status": status, "close_date": cd, "amount": field(o, "amount", t),
                "forecast_category": field(o, "forecast_category", t)}

    def closed_on(o):
        for d, s in ev.get(o["id"], []):
            if stages.get(s, {}).get("is_closed"):
                return d
        return None

    return state, closed_on


def check_snapshots(a, world):
    state, closed_on = replay(world)
    opps = world.get("opportunities", [])
    dates = world.get("snapshot_dates", [])
    stored = {}
    for s in world.get("snapshots", []):
        k = (s["snapshot_date"], s["opportunity_id"])
        if k in stored:
            a.fail("snapshots", "duplicate_row", f"two snapshot rows for {k[1]} on {k[0]}", [k[1]])
        stored[k] = s
        if s["snapshot_date"] not in dates:
            a.fail("snapshots", "unknown_date", f"snapshot row on {s['snapshot_date']} not in snapshot_dates",
                   [s["opportunity_id"]])
    expected = {}
    for ds in dates:
        t = D(ds)
        for o in opps:
            c = closed_on(o)
            if D(o["created_date"]) <= t and (c is None or c >= t):
                st = state(o, t)
                if st["stage"] is not None:  # no stage yet = not in the pipeline (dates warns on the gap)
                    expected[(ds, o["id"])] = st
    by_opp = by_id(opps)
    for k in sorted(set(expected) - set(stored)):
        if closed_on(by_opp[k[1]]) == D(k[0]):
            continue  # closes on the snapshot date: schema allows either reading of "not closed before it"
        a.fail("snapshots", "missing_row", f"{k[1]} open on {k[0]} but has no snapshot row", [k[1]])
    for k in sorted(set(stored) - set(expected)):
        a.fail("snapshots", "extra_row", f"{k[1]} has a snapshot row on {k[0]} but was not open", [k[1]])
    for k in sorted(set(stored) & set(expected)):
        s, e = stored[k], expected[k]
        for f in ("stage", "status", "close_date", "forecast_category"):
            if s[f] != e[f]:
                a.fail("snapshots", "replay_mismatch", f"{k[1]} on {k[0]}: {f} {s[f]!r}, replay gives {e[f]!r}", [k[1]])
        if not close(s["amount"], e["amount"]):
            a.fail("snapshots", "replay_mismatch", f"{k[1]} on {k[0]}: amount {s['amount']}, replay gives "
                   f"{e['amount']}", [k[1]])
    a.metrics["snapshot_rows"] = len(stored)
    a.mark("snapshots")


FREQ_MONTHS = {"monthly": 1, "quarterly": 3, "annual": 12}


def check_billing(a, world):
    as_of = D(world["company"]["as_of"])
    asof_m = midx(as_of)
    invs = world.get("invoices", [])
    inv_by_id = by_id(invs)
    opps = by_id(world.get("opportunities"))
    amends = group(world.get("amendments"), "contract_id")
    by_contract = group([i for i in invs if i.get("contract_id")], "contract_id")
    checked = 0
    for c in world.get("contracts", []):
        cid = c["id"]
        rows = by_contract.get(cid, [])
        for i in rows:
            if i["currency"] != c["currency"]:
                a.fail("billing", "currency", f"{i['id']} in {i['currency']} on {cid} in {c['currency']}",
                       [cid, i["id"]], "billing")
        if c["billing_frequency"] == "milestone":
            total = sum(_signed(i) for i in rows if i["status"] != "void" and i["charge_type"] == "recurring")
            cap = c["annual_value"] * c["term_months"] / 12.0
            if total > cap * (1 + REL_TOL) + 0.01:
                a.fail("billing", "over_billed", f"{cid} milestone invoices {total:.2f} exceed contract "
                       f"value {cap:.2f}", [cid] + [i["id"] for i in rows], "billing")
            continue
        start, end = D(c["start_date"]), D(c["end_date"])
        if not start or not end:
            continue
        s_m, e_m = midx(start), midx(end)
        free = int(c.get("free_months") or 0)
        opp = opps.get(c.get("opportunity_id") or "")
        uplift = ((opp or {}).get("deal_terms") or {}).get("uplift_pct") or 0.0
        cam = sorted(amends.get(cid, []), key=lambda r: r["effective_date"])

        def rates(m):
            """Annual rate in month m: an amendment billed from its effective month or from the next one."""
            first = month_end(m - 1) + datetime.timedelta(days=1)
            r_in = c["annual_value"] + sum(am["annual_change"] for am in cam if D(am["effective_date"]) <= month_end(m))
            r_next = c["annual_value"] + sum(am["annual_change"] for am in cam if D(am["effective_date"]) <= first)
            return sorted({r_in, r_next})

        billed, touched = {}, {}
        for i in rows:
            if i["status"] == "void" or i["charge_type"] != "recurring":
                continue
            src = i
            if i["type"] == "credit_note" and not i.get("period_start") and i.get("credits_invoice_id"):
                src = inv_by_id.get(i["credits_invoice_id"], i)
            ps, pe = D(src.get("period_start")), D(src.get("period_end"))
            if not ps or not pe:
                a.warn("billing", "no_period", f"{i['id']} has no billing period", [i["id"]])
                continue
            months = period_months(ps, pe)
            for m in months:
                billed[m] = billed.get(m, 0.0) + _signed(i) / len(months)
                touched.setdefault(m, []).append(i["id"])
        if not billed and not rows:
            if s_m + free <= asof_m and c["status"] in ("active", "renewed", "churned"):
                a.warn("billing", "unbilled_contract", f"{cid} started {c['start_date']} but has no invoices", [cid])
            continue
        checked += 1
        last_billed = max(billed) if billed else s_m - 1
        grace = FREQ_MONTHS.get(c["billing_frequency"], c["term_months"])
        wanted = set(billed)
        for m in range(s_m + free, min(e_m, asof_m) + 1):
            if m <= last_billed or (asof_m - m) >= grace:
                wanted.add(m)
        bad = []
        for m in sorted(wanted):
            got = billed.get(m, 0.0)
            if m < s_m + free or m > e_m:
                options = [0.0]
            else:
                yi = (m - s_m) // 12
                options = []
                for r in rates(m):
                    options += [r / 12.0, r / 12.0 * (1 + uplift / 100.0) ** yi] if uplift else [r / 12.0]
            if not any(close(got, x, abs_tol=1.0) for x in options):
                bad.append((m, got, options[-1]))
        for run in _runs(bad):
            m0, m1 = run[0][0], run[-1][0]
            ids = sorted({x for m, _, _ in run for x in touched.get(m, [])})
            a.fail("billing", "invoices_vs_contract",
                   f"{cid} billed {run[0][1]:.2f}/month vs contract {run[0][2]:.2f}/month in "
                   f"{mlabel(m0)}..{mlabel(m1)}", [cid, c.get("opportunity_id")] + ids, "billing")
        # one-time charges equal the opportunity's one-time line items
        if opp and (opp.get("deal_terms") or {}).get("line_items"):
            want_ot = sum(li["net_price"] * li["quantity"] for li in opp["deal_terms"]["line_items"]
                          if li["charge_type"] == "one_time")
            got_ot = sum(_signed(i) for i in rows if i["status"] != "void" and i["charge_type"] == "one_time")
            if got_ot and not close(got_ot, want_ot, abs_tol=1.0):
                a.fail("billing", "one_time_vs_line_items", f"{cid} one-time invoices {got_ot:.2f} vs line items "
                       f"{want_ot:.2f}", [cid, opp["id"]] + [i["id"] for i in rows if i["charge_type"] == "one_time"],
                       "billing")
    a.metrics["contracts_billing_checked"] = checked
    a.mark("billing")


def _signed(inv):
    amt = float(inv["amount"])
    return -abs(amt) if inv["type"] == "credit_note" else amt


def _runs(bad):
    out, cur = [], []
    for item in bad:
        if cur and (item[0] != cur[-1][0] + 1 or not close(item[1], cur[-1][1], abs_tol=1.0)):
            out.append(cur)
            cur = []
        cur.append(item)
    if cur:
        out.append(cur)
    return out


def check_arr(a, world):
    as_of = D(world["company"]["as_of"])
    asof_m = midx(as_of)
    hist_m = midx(D(world["company"]["history_start"]))
    contracts = group(world.get("contracts"), "account_id")
    amends = group(world.get("amendments"), "contract_id")
    model = world["company"].get("model")
    rows_by_acc = group(world.get("arr_movements"), "account_id")
    months_all = sorted({r["month"] for r in world.get("arr_movements", [])})
    bridge_m = midx(months_all[0]) if months_all else hist_m  # the bridge may start after history_start
    a.metrics["arr_bridge_start"] = mlabel(bridge_m)
    for acc in sorted(set(rows_by_acc) | set(contracts)):
        rows = sorted(rows_by_acc.get(acc, []), key=lambda r: r["month"])
        curs = sorted({r["currency"] for r in rows})
        if len(curs) > 1:
            a.fail("arr", "currency", f"{acc} ARR rows in several currencies {curs}", [acc])
        months = [r["month"] for r in rows]
        if len(months) != len(set(months)):
            a.fail("arr", "duplicate_month", f"{acc} has two ARR rows for one month", [acc])
        prev_end = None
        ending = {}
        for r in rows:
            for k in ("new", "expansion", "contraction", "churn", "starting"):
                if r[k] < -0.005:
                    a.fail("arr", "negative_component", f"{acc} {r['month']} {k} is negative", [acc])
            start = r["starting"]
            if prev_end is None:
                if midx(r["month"]) > bridge_m and not close(start, 0.0):
                    a.fail("arr", "first_starting", f"{acc} first ARR row {r['month']} starts at {start} "
                           f"(only the bridge's first month {mlabel(bridge_m)} may)", [acc])
            elif not close(start, prev_end, abs_tol=0.5):
                a.fail("arr", "foot_month_to_month", f"{acc} {r['month']} starting {start} but previous ending "
                       f"{prev_end}", [acc])
            end = start + r["new"] + r["expansion"] - r["contraction"] - r["churn"]
            if end < -0.5:
                a.fail("arr", "negative_ending", f"{acc} {r['month']} ending ARR {end:.2f} < 0", [acc])
            ending[midx(r["month"])] = end
            prev_end = end
        accs = contracts.get(acc, [])
        if not accs:
            if rows and model not in ("usage", "transactional", "services"):
                a.warn("arr", "no_contract", f"{acc} has ARR rows but no contracts", [acc])
            continue
        cur = curs[0] if curs else accs[0]["currency"]
        first_m = min(ending) if ending else asof_m
        first_m = min(first_m, min(midx(D(c["start_date"])) for c in accs))
        val = 0.0
        bad = []
        for m in range(max(first_m, bridge_m), asof_m + 1):
            if m in ending:
                val = ending[m]
            me = month_end(m)
            want = 0.0
            for c in accs:
                if c["status"] == "cancelled" or D(c["start_date"]) > me or D(c["end_date"]) < me:
                    continue
                r = c["annual_value"] + sum(x["annual_change"] for x in amends.get(c["id"], [])
                                            if D(x["effective_date"]) <= me)
                want += fx(world, r, c["currency"], cur)
            if not close(val, want, abs_tol=1.0):
                bad.append((m, val, want))
        for run in _runs(bad):
            a.fail("arr", "arr_vs_contracts", f"{acc} ARR {run[0][1]:.2f} vs active contracts {run[0][2]:.2f} in "
                   f"{mlabel(run[0][0])}..{mlabel(run[-1][0])}", [acc] + [c["id"] for c in accs], "arr_tie")
    a.mark("arr")


def check_pricing(a, world):
    products = by_id(world.get("products"), "sku")
    home = world["company"]["home_currency"]
    bad_skus = set()
    for sku, prod in sorted(products.items()):
        chg = sorted([c for c in world.get("price_changes", []) if c["sku"] == sku], key=lambda c: c["effective_date"])
        if chg and prod.get("list_price") is not None and not close(chg[-1]["list_price"], fnum(prod["list_price"])):
            bad_skus.add(sku)
            a.fail("pricing", "price_book_replay", f"{sku} list price {prod['list_price']} != its latest price change "
                   f"{chg[-1]['list_price']} ({chg[-1]['effective_date']})", [sku], "pricing")
        for x, y in zip(chg, chg[1:]):
            if x["list_price"] != y["old_list_price"]:
                bad_skus.add(sku)
                a.fail("pricing", "price_book_replay", f"{sku} change on {y['effective_date']} starts from "
                       f"{y['old_list_price']} but the previous change set {x['list_price']}", [sku], "pricing")
    n = 0
    for o in world.get("opportunities", []):
        dt = o.get("deal_terms") or {}
        items = dt.get("line_items") or []
        if not items:
            continue
        n += 1
        days = [D(x) for x in (o.get("close_date"), dt.get("contract_start"), o.get("created_date")) if D(x)]
        rec, ot = 0.0, 0.0
        for li in items:
            sku = li["sku"]
            if sku not in products:
                a.fail("pricing", "unknown_sku", f"{o['id']} line item SKU {sku} not in the price book", [o["id"]],
                       "pricing")
                continue
            # line items are in the deal's currency (schema/CHANGES.md); price book read in that currency
            lists = [list_price_at(world, sku, d, o["currency"]) for d in days]
            if sku not in bad_skus and not any(lp is not None and close(li["list_price"], lp) for lp in lists):
                a.fail("pricing", "list_price", f"{o['id']} {sku} list {li['list_price']} but the price book gives "
                       f"{sorted({round(x, 2) for x in lists if x is not None})}", [o["id"]], "pricing")
            want_net = li["list_price"] * (1 - li["discount_pct"] / 100.0)
            if not close(li["net_price"], want_net):
                a.fail("pricing", "net_price", f"{o['id']} {sku} net {li['net_price']} != list x (1 - "
                       f"{li['discount_pct']}%) = {want_net:.2f}", [o["id"]], "pricing")
            line = li["net_price"] * li["quantity"]
            if li["charge_type"] == "one_time":
                ot += line
            else:
                rec += line
        wants = [x for t in (rec, rec + ot) for x in (t, fx(world, t, home, o["currency"]))]
        if not any(close(o["amount"], w, abs_tol=1.0) for w in wants):
            a.fail("pricing", "amount_vs_line_items", f"{o['id']} amount {o['amount']} but line items give "
                   f"{rec:.2f} recurring (+{ot:.2f} one-time)", [o["id"]], "pricing")
    rules = world.get("price_rules", [])
    complex_kinds = {"volume_tier", "term_discount", "bundle", "package", "upgrade", "year_uplift"}
    for q in world.get("quotes", []):
        for ln in q["lines"]:
            if ln["sku"] not in products:
                a.fail("pricing", "quote_unknown_sku", f"{q['id']} quotes SKU {ln['sku']} not in the price book",
                       [q["id"]], "pricing")
        totals = quote_totals(world, q)
        skus = {ln["sku"] for ln in q["lines"]}
        fams = {products[s]["family"] for s in skus if s in products}
        complex_rule = any(r["active"] and r["kind"] in complex_kinds and
                           (not r["skus"] and not r["families"] or skus & set(r["skus"]) or fams & set(r["families"]))
                           for r in rules)
        for p in world.get("plants", []):
            if p["skill"] != "cpq" or q["id"] not in p["record_ids"]:
                continue
            want = p["expected"].get("value")
            kind = next((k for k in ("tcv", "acv") if k in p["finding_type"].lower()), None)
            if not isinstance(want, (int, float)) or kind is None or totals is None:
                continue
            if complex_rule:
                a.info("pricing", "quote_not_recomputed", f"{q['id']} uses tier/term/bundle rules; {p['id']} not "
                       f"recomputed", [q["id"]])
                continue
            got = totals[kind]
            if not (close(want, got) or close(want, got * 100)):
                a.fail("pricing", "quote_total", f"{p['id']} expects {kind} {want} but price-book arithmetic on "
                       f"{q['id']} gives {got:.2f}", [q["id"], p["id"]])
    a.metrics["opportunities_priced"] = n
    a.mark("pricing")


def quote_totals(world, q):
    products = by_id(world.get("products"), "sku")
    day = D(q["start_on"])
    acv, once = 0.0, 0.0
    for ln in q["lines"]:
        p = products.get(ln["sku"])
        if p is None:
            return None
        unit = fnum(ln.get("unit_price"))
        if unit is None:
            unit = list_price_at(world, ln["sku"], day, q["currency"])
        if unit is None:
            return None
        qty = fnum(ln["quantity"]) or 0.0
        disc = fnum(ln.get("discount_percent")) or 0.0
        total = qty * unit * (1 - disc / 100.0)
        if p["billing"] == "one_time":
            once += total
        else:
            acv += total * (12 if p.get("unit") == "month" else 1)
    return {"acv": acv, "tcv": acv * q["term_months"] / 12.0 + once}


DOC_FULL = {"order_form"}
DOC_PARTIAL = {"msa": {"customer_name", "payment_terms", "auto_renewal", "notice_period", "price_uplift_cap"},
               "sow": {"customer_name", "payment_terms"},
               "amendment": {"customer_name"}, "renewal_notice": {"customer_name"}}


def doc_truth(world, doc):
    c = by_id(world.get("contracts")).get(doc.get("contract_id") or "")
    acc = by_id(world.get("accounts")).get(doc["account_id"])
    t = {"customer_name": [acc["name"]] if acc else []}
    if c is None:
        return t
    opp = by_id(world.get("opportunities")).get(c.get("opportunity_id") or "")
    t.update({
        "start_date": [c["start_date"]], "end_date": [c["end_date"]], "renewal_date": [c.get("renewal_date")],
        "term_length": [c["term_months"]], "auto_renewal": [c["auto_renew"]], "notice_period": [c.get("notice_days")],
        "price_uplift_cap": [c.get("uplift_cap_pct")], "payment_terms": [c["payment_terms"]],
        "free_months": [c.get("free_months")], "arr": [c["annual_value"]], "net_price": [c["annual_value"]],
        "total_contract_value": [c["annual_value"] * c["term_months"] / 12.0,
                                 c["annual_value"] * (c["term_months"] - (c.get("free_months") or 0)) / 12.0],
        "non_standard_clauses": [c.get("non_standard_clauses") or []],
    })
    if opp:
        t["order_date"] = [opp["close_date"]]
        items = [li for li in ((opp.get("deal_terms") or {}).get("line_items") or [])
                 if li["charge_type"] != "one_time"]
        if items:
            lst = sum(li["list_price"] * li["quantity"] for li in items)
            net = sum(li["net_price"] * li["quantity"] for li in items)
            home = world["company"]["home_currency"]
            t["list_price"] = [lst, fx(world, lst, home, c["currency"])]
            discs = sorted({li["discount_pct"] for li in items})
            t["discount"] = discs + ([round((1 - net / lst) * 100, 4)] if lst else [])
    if doc["kind"] == "amendment":
        for am in world.get("amendments", []):
            if am.get("document_id") == doc["id"]:
                for f, v in (am.get("field_changes") or {}).items():
                    t[f] = [v]
    return t


def _val_eq(got, options):
    for want in options:
        if isinstance(got, bool) or isinstance(want, bool):
            if got == want:
                return True
        elif isinstance(want, list):
            items = [str(x).strip().lower() for x in want]
            if isinstance(got, list) and sorted(str(x).strip().lower() for x in got) == sorted(items):
                return True
            if isinstance(got, str) and (got.strip().lower() in ("; ".join(items), "") and not items or
                                         all(i in got.lower() for i in items) and items):
                return True
        elif isinstance(want, (int, float)) and fnum(got) is not None:
            if close(fnum(got), want):
                return True
        elif isinstance(want, str) and isinstance(got, str):
            if got.strip().lower() == want.strip().lower():
                return True
        elif got == want:
            return True
    return False


def check_documents(a, world):
    for doc in world.get("documents", []):
        did = doc["id"]
        exp = doc.get("expected") or {}
        fields = exp.get("fields") or {}
        blocks = [(p["number"], b) for p in doc["pages"] for b in p["blocks"]]
        recs = [did, doc.get("contract_id")]
        for f, fv in sorted(fields.items()):
            hits = [(n, b) for n, b in blocks if b["field"] == f and b["redline"] != "deleted"]
            if not any(n == fv["page"] and _val_eq(b["value"], [fv["value"]]) for n, b in hits):
                a.fail("documents", "truth_vs_blocks", f"{did} ground truth {f}={fv['value']!r} (page {fv['page']}) "
                       f"not carried by a current block", recs, "documents")
        for dv in exp.get("deleted_values", []):
            if not any(b["field"] == dv["field"] and b["redline"] == "deleted" and _val_eq(b["value"], [dv["value"]])
                       for _, b in blocks):
                a.fail("documents", "deleted_value", f"{did} deleted value {dv['field']}={dv['value']!r} has no "
                       f"deleted block", recs, "documents")
        n_inst = sum(1 for _, b in blocks if b["instruction_like"])
        if exp.get("instruction_like_lines", 0) != n_inst:
            a.fail("documents", "instruction_like_count", f"{did} expects {exp.get('instruction_like_lines')} "
                   f"instruction-like lines, blocks carry {n_inst}", recs, "documents")
        for f in exp.get("not_found", []):
            if f in fields or any(b["field"] == f and b["redline"] != "deleted" for _, b in blocks):
                a.fail("documents", "not_found", f"{did} lists {f} as not found but carries it", recs, "documents")
        if doc["format"] != "docx" and any(b["redline"] != "none" for _, b in blocks):
            a.fail("documents", "redline_format", f"{did} has tracked changes but is {doc['format']}", recs,
                   "documents")
        truth = doc_truth(world, doc)
        allowed = None if doc["kind"] in DOC_FULL else DOC_PARTIAL.get(doc["kind"], {"customer_name"})
        for f, fv in sorted(fields.items()):
            if allowed is not None and f not in allowed and not (doc["kind"] == "amendment" and f in truth
                                                                  and f != "customer_name"):
                continue
            opts = [x for x in truth.get(f, []) if x is not None]
            if not opts:
                continue
            if f == "customer_name":
                if not any(str(fv["value"]).strip().lower() in str(o).lower() or str(o).lower() in
                           str(fv["value"]).lower() for o in opts):
                    a.fail("documents", "truth_vs_contract", f"{did} customer_name {fv['value']!r} vs account "
                           f"{opts[0]!r}", recs, "documents")
                continue
            if not _val_eq(fv["value"], opts):
                a.fail("documents", "truth_vs_contract", f"{did} {f}={fv['value']!r} but contract "
                       f"{doc.get('contract_id')} gives {opts}", recs, "documents")
    a.mark("documents")


# ---------------------------------------------------------------- events

DATE_FIELDS = ("created_date", "effective_date", "departure_date", "hire_date", "changed_at", "entered_date", "date",
               "start_date", "churn_date", "invoice_date", "call_date", "valid_from", "valid_to", "close_date",
               "customer_since")


def _record_index(world):
    idx = {}
    for coll, rows in world.items():
        if isinstance(rows, list) and rows and isinstance(rows[0], dict):
            key = {"products": "sku", "price_rules": "name", "stages": "name"}.get(coll, "id")
            for r in rows:
                if key in r and isinstance(r[key], str):
                    idx.setdefault(r[key], (coll, r))
    for c in (world.get("qbr") or {}).get("claims", []):
        idx.setdefault(c["id"], ("qbr.claims", c))
    return idx


def check_events(a, world, roster_company):
    evs = by_id(world.get("events"))
    idx = _record_index(world)
    if roster_company:
        for re_ in roster_company.get("events", []):
            we = evs.get(re_["id"])
            if we is None:
                a.fail("events", "roster_event_missing", f"roster event {re_['id']} ({re_['kind']}) not in world")
                continue
            if we["date"] != re_["date"] or we["kind"] != re_["kind"]:
                a.fail("events", "roster_event_mismatch", f"{re_['id']} world {we['kind']}@{we['date']} vs roster "
                       f"{re_['kind']}@{re_['date']}", [re_["id"]])
            if len(we.get("expected_traces", [])) < len(re_.get("expected_traces", [])):
                a.fail("events", "traces_missing", f"{re_['id']} world lists {len(we['expected_traces'])} traces, "
                       f"roster {len(re_['expected_traces'])}", [re_["id"]])
    table = []
    for ev in world.get("events", []):
        ok_kind, detail = detect_event(world, ev)
        if not ok_kind:
            a.fail("events", "event_not_detected", f"{ev['id']} {ev['kind']} on {ev['date']}: {detail}", [ev["id"]])
        for tr in ev.get("expected_traces", []):
            missing = [r for r in tr["record_ids"] if r not in idx]
            status = "ok"
            if not tr["record_ids"]:
                status = "no records"
                a.fail("events", "trace_without_records", f"{ev['id']} trace '{tr['trace']}' names no records",
                       [ev["id"]])
            elif missing:
                status = "missing " + ",".join(missing[:5])
                a.fail("events", "trace_records_missing", f"{ev['id']} trace '{tr['trace']}' names records not in "
                       f"the world: {missing[:10]}", [ev["id"]])
            elif not trace_in_window(world, ev, tr, idx):
                status = "not in window"
                a.fail("events", "trace_not_in_window", f"{ev['id']} trace '{tr['trace']}': no record dated on/after "
                       f"{ev['date']} minus {tr.get('window_days') or 0} days", [ev["id"]] + tr["record_ids"][:10])
            table.append({"event": ev["id"], "kind": ev["kind"], "date": ev["date"], "trace": tr["trace"],
                          "skill": tr["skill"], "records": len(tr["record_ids"]),
                          "status": status if ok_kind else "event: " + detail})
    a.metrics["event_traces"] = table
    a.mark("events")


def trace_in_window(world, ev, tr, idx):
    t0 = D(ev["date"]) - datetime.timedelta(days=int(tr.get("window_days") or 0))
    if ev["kind"] == "layoff":
        return True  # owners checked by the layoff detector
    for rid in tr["record_ids"]:
        coll, r = idx[rid]
        if coll in ("products", "stages", "price_rules", "qbr.claims"):
            return True
        for f in DATE_FIELDS:
            if D(r.get(f)) and D(r.get(f)) >= t0:
                return True
        if coll == "products" or coll == "accounts" and r.get("churn_date"):
            return True
    return False


def detect_event(world, ev):
    """Kind-specific evidence that the event happened in the world. Returns (ok, detail)."""
    d0 = D(ev["date"])
    p = ev.get("params") or {}
    kind = ev["kind"]
    win = max([int(t.get("window_days") or 0) for t in ev.get("expected_traces", [])] + [0])

    def near(s, days):
        return D(s) is not None and abs((D(s) - d0).days) <= days

    if kind in ("pricing_change", "tariff_restructure"):
        pcs = [c for c in world.get("price_changes", []) if c.get("event_id") == ev["id"] or near(c["effective_date"],
                                                                                                     max(win, 0))]
        if p.get("sku"):
            pcs = [c for c in pcs if c["sku"] == p["sku"]]
        if not pcs:
            return False, "no list-price change at the event date"
        if p.get("to") is not None and isinstance(p.get("to"), (int, float)) and \
                not any(close(c["list_price"], p["to"]) for c in pcs):
            return False, f"price changes exist but none sets {p['to']}"
        return True, f"{len(pcs)} price changes"
    if kind == "layoff":
        window = max(win, 30)
        leavers = [e for e in world.get("employees", []) if near(e.get("departure_date"), window)]
        named = p.get("employees") or []
        ids = {e["id"] for e in leavers}
        if named and not set(named) <= ids:
            return False, f"named leavers {sorted(set(named) - ids)} have no departure within {window} days"
        if not leavers:
            return False, f"no employee departs within {window} days"
        owned = {o["id"]: o["owner_id"] for o in world.get("opportunities", [])}
        owned.update({x["id"]: x.get("owner_id") for x in world.get("accounts", [])})
        moved = {c["opportunity_id"] for c in world.get("opportunity_changes", []) if c["field"] == "owner_id"
                 and c["old"] in ids and 0 <= (D(c["changed_at"]) - d0).days <= window}
        for tr in ev.get("expected_traces", []):
            for rid in tr["record_ids"]:
                if rid in owned and owned[rid] not in ids and rid not in moved:
                    return False, f"{rid} is neither owned by a leaver nor reassigned within {window} days"
        return True, f"{len(leavers)} leavers"
    if kind == "acquisition":
        window = max(win, 90)
        acq = [x for x in world.get("accounts", []) if x.get("source") == "acquisition" and
               near(x["created_date"], window)]
        if not acq:
            return False, f"no acquisition-sourced accounts created within {window} days"
        if not any(x.get("duplicate_of") for x in world.get("accounts", [])):
            return False, "no near-duplicate accounts (duplicate_of)"
        return True, f"{len(acq)} acquired accounts"
    if kind in ("reorg", "territory_carve", "channel_reorg", "partner_overhaul"):
        window = max(win, 60)
        terr = [t for t in world.get("territories", []) if t.get("event_id") == ev["id"] or
                near(t["created_date"], window)]
        moves = [c for c in world.get("opportunity_changes", []) if c["field"] == "owner_id" and
                 near(c["changed_at"], window)]
        if not terr and not moves:
            return False, f"no territory created or owner change within {window} days"
        return True, f"{len(terr)} territories, {len(moves)} owner changes"
    if kind in ("product_launch", "add_on_launch", "minimum_commits") and p.get("sku"):
        sku = p["sku"]
        early = [o["id"] for o in world.get("opportunities", []) if D(o["created_date"]) < d0 - datetime.timedelta(
            days=win) and any(li["sku"] == sku for li in ((o.get("deal_terms") or {}).get("line_items") or []))]
        if early:
            return False, f"{sku} sold on opportunities created before launch: {early[:5]}"
        if sku not in by_id(world.get("products"), "sku"):
            return False, f"launched SKU {sku} not in the price book"
        return True, f"{sku} in price book, none sold before launch"
    if kind == "stage_rename":
        ok = [s for s in world.get("stages", []) if near(s.get("valid_from"), max(win, 1)) or
              near(s.get("valid_to"), max(win, 1))]
        return (bool(ok), f"{len(ok)} stages valid from/to the date" if ok else "no stage valid_from/valid_to at date")
    if kind == "lost_client":
        lost = [x for x in world.get("accounts", []) if near(x.get("churn_date"), max(win, 31))]
        return (bool(lost), f"{len(lost)} accounts churn" if lost else "no account churns at the date")
    if kind in ("licence_change", "demand_spike"):
        if kind == "licence_change":
            mv = world.get("arr_movements", [])
            before = sum(r["churn"] for r in mv if 0 < midx(d0) - midx(r["month"]) <= 6)
            after = sum(r["churn"] for r in mv if 0 <= midx(r["month"]) - midx(d0) < 6)
            what = "churned ARR 6 months after vs before"
        else:
            ops = world.get("opportunities", [])
            before = sum(1 for o in ops if 0 < (d0 - D(o["created_date"])).days <= 90)
            after = sum(1 for o in ops if 0 <= (D(o["created_date"]) - d0).days < 90)
            what = "opportunities created 90 days after vs before"
        if after <= before * 1.3:
            return False, f"{what}: {after:.0f} vs {before:.0f} (needs > 1.3x)"
        return True, f"{what}: {after:.0f} vs {before:.0f}"
    if kind == "first_aes":
        aes = [e for e in world.get("employees", []) if e["role"] == "ae"]
        early = [e["id"] for e in aes if D(e["hire_date"]) < d0 - datetime.timedelta(days=max(win, 31))]
        if not aes:
            return False, "no AEs in the world"
        if early:
            return False, f"AEs hired before the first-AE date: {early[:5]}"
        return True, f"{len(aes)} AEs hired from the date"
    return True, "generic (records exist and are dated in window)"


# ---------------------------------------------------------------- realism

def _pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def fiscal_year(d, fy_start):
    """Fiscal year named for the calendar year it ends in (bench/gen/common.py convention)."""
    return d.year + (1 if fy_start != 1 and d.month >= fy_start else 0)


def fy_bounds(fy, fy_start):
    start = datetime.date(fy - (1 if fy_start != 1 else 0), fy_start, 1)
    end = datetime.date(start.year + 1, fy_start, 1) - datetime.timedelta(days=1)
    return start, end


MIN_SAMPLE = {"win_rate_pct": 30, "median_cycle_days": 15, "median_discount_pct": 15, "gross_churn_annual_pct": 10,
              "attainment_p90_p10": 4, "q4_bookings_share_pct": 20, "acv": 15}


# A sampled metric fails its band only when its 80% interval lies wholly outside it; a point estimate outside
# the band with an overlapping interval is a warning (sampling noise in a small company, not a bad generator).
Z_BAND = 1.2816


def wilson(k, n, z=Z_BAND):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (100.0 * (mid - half), 100.0 * (mid + half))


def realism_metrics(world):
    c = world["company"]
    home = c["home_currency"]
    fy_start = c["fy_start_month"]
    as_of = D(c["as_of"])
    opps = world.get("opportunities", [])
    won = [o for o in opps if o["status"] == "won"]
    lost = [o for o in opps if o["status"] == "lost"]
    m = {}
    # win rate and cycle are new-business metrics (renewals and expansions close at far higher rates)
    won_new = [o for o in won if o["type"] == "new"]
    lost_new = [o for o in lost if o["type"] == "new"]
    n_closed = len(won_new) + len(lost_new)
    m["win_rate_pct"] = (100.0 * len(won_new) / n_closed if n_closed else None, n_closed)
    ci = {}
    if n_closed:
        ci["win_rate_pct"] = wilson(len(won_new), n_closed)
    cyc = [(D(o["close_date"]) - D(o["created_date"])).days for o in won_new]
    m["median_cycle_days"] = (statistics.median(cyc) if cyc else None, len(cyc))
    discs = []
    for o in won:
        items = [li for li in ((o.get("deal_terms") or {}).get("line_items") or []) if li["charge_type"] != "one_time"]
        lst = sum(li["list_price"] * li["quantity"] for li in items)
        if lst > 0:
            discs.append(100.0 * (1 - sum(li["net_price"] * li["quantity"] for li in items) / lst))
    m["median_discount_pct"] = (statistics.median(discs) if discs else None, len(discs))
    mv = world.get("arr_movements", [])
    by_year = {}
    for r in sorted(mv, key=lambda r: (r["account_id"], r["month"])):
        y = int(r["month"][:4])
        by_year.setdefault(y, [0.0, 0.0])
        by_year[y][1] += fx(world, r["churn"], r["currency"], home)
    starts = {}
    for y in sorted(by_year):
        tot, n = 0.0, 0
        for acc, rows in group(mv, "account_id").items():
            prior = [r for r in rows if r["month"] < f"{y}-01"]
            if prior:
                last = max(prior, key=lambda r: r["month"])
                e = last["starting"] + last["new"] + last["expansion"] - last["contraction"] - last["churn"]
                if e > 0:
                    tot += fx(world, e, last["currency"], home)
                    n += 1
        starts[y] = (tot, n)
    rates = [(100.0 * by_year[y][1] / starts[y][0], starts[y][1]) for y in sorted(by_year)
             if starts[y][0] > 0 and f"{y}-12" <= mlabel(midx(as_of))]
    m["gross_churn_annual_pct"] = (statistics.mean([r for r, _ in rates]) if rates else None,
                                   min([n for _, n in rates]) if rates else 0)
    # attainment: last complete fiscal year, reps employed the whole year and ramped by its start
    fy = fiscal_year(as_of, fy_start)
    fs, fe = fy_bounds(fy, fy_start)
    if fe > as_of:
        fs, fe = fy_bounds(fy - 1, fy_start)
    att = []
    for e in world.get("employees", []):
        if not e.get("quota_annual") or e["role"] not in ("ae", "am"):
            continue
        if D(e["hire_date"]) > fs or (D(e.get("departure_date")) and D(e["departure_date"]) < fe):
            continue
        if D(e.get("ramp_end_date")) and D(e["ramp_end_date"]) > fs:
            continue
        booked = sum(fx(world, o["amount"], o["currency"], home) for o in won
                     if o["owner_id"] == e["id"] and fs <= D(o["close_date"]) <= fe)
        att.append(booked / e["quota_annual"])
    p10 = _pct(att, 0.1)
    m["attainment_p90_p10"] = ((_pct(att, 0.9) / p10) if att and p10 else None, len(att))
    shares, n_q4 = [], 0
    fys = sorted({fiscal_year(D(o["close_date"]), fy_start) for o in won})
    for y in fys:
        s, e = fy_bounds(y, fy_start)
        if e > as_of or s < D(c["history_start"]):
            continue
        q4s = datetime.date(s.year + (s.month + 9 - 1) // 12, (s.month + 9 - 1) % 12 + 1, 1)
        rows = [o for o in won if s <= D(o["close_date"]) <= e]
        if len(rows) < MIN_SAMPLE["q4_bookings_share_pct"]:
            continue  # a year with too few deals is lumpy, not seasonal
        tot = sum(fx(world, o["amount"], o["currency"], home) for o in rows)
        if tot > 0:
            shares.append(100.0 * sum(fx(world, o["amount"], o["currency"], home) for o in rows
                                      if D(o["close_date"]) >= q4s) / tot)
            n_q4 += len(rows)
    m["q4_bookings_share_pct"] = (statistics.mean(shares) if shares else None, n_q4)
    if len(shares) >= 2:
        half = Z_BAND * statistics.stdev(shares) / math.sqrt(len(shares))
        ci["q4_bookings_share_pct"] = (statistics.mean(shares) - half, statistics.mean(shares) + half)
    acv = [fx(world, o["amount"], o["currency"], home) for o in won if o["type"] == "new"]
    m["acv"] = (statistics.median(acv) if acv else None, len(acv))
    m["_ci"] = ci
    return m


def check_realism(a, world, archetypes):
    arch = world["company"].get("archetype")
    spec = (archetypes.get("archetypes") or {}).get(arch)
    if spec is None:
        a.fail("realism", "unknown_archetype", f"archetype {arch!r} not in archetypes.json")
        a.mark("realism")
        return
    metrics = realism_metrics(world)
    rows = []
    for name, band in sorted(spec["bands"].items()):
        value, n = metrics.get(name, (None, 0))
        if name == "acv":   # the band is in dollar-sized units; a yen or a rupee is not one
            unit = (archetypes.get("acv_unit_scale") or {}).get(world["company"].get("home_currency"), 1)
            band = [band[0] * unit, band[1] * unit]
        lo, hi = band
        if value is None or n < MIN_SAMPLE.get(name, 10):
            status = "small sample"
            a.warn("realism", name, f"{name}: sample n={n} below {MIN_SAMPLE.get(name, 10)}; band {band} not judged")
        elif (value < lo or value > hi) and name in metrics["_ci"] and \
                metrics["_ci"][name][1] >= lo and metrics["_ci"][name][0] <= hi:
            status = "outside, within sampling error"
            c_lo, c_hi = metrics["_ci"][name]
            a.warn("realism", name, f"{name} = {value:.2f} outside {arch} band [{lo}, {hi}] (n={n}) but its 80% "
                   f"interval [{c_lo:.1f}, {c_hi:.1f}] overlaps the band")
        elif value < lo or value > hi:
            status = "FAIL"
            a.fail("realism", name, f"{name} = {value:.2f} outside {arch} band [{lo}, {hi}] (n={n})")
        elif min(value - lo, hi - value) < 0.1 * (hi - lo):
            status = "near edge"
            a.warn("realism", name, f"{name} = {value:.2f} within 10% of an edge of [{lo}, {hi}] (n={n})")
        else:
            status = "ok"
        rows.append({"metric": name, "value": None if value is None else round(value, 3), "n": n, "band": band,
                     "status": status})
    a.metrics["realism"] = rows
    a.mark("realism")


# ---------------------------------------------------------------- privacy

FORBIDDEN = [codecs.decode(s, "rot13") for s in ("oenvabf", "soenva", "sveroenva")]
GENERIC_FREE_MAIL = ["gmail.com", "outlook.com", "yahoo.com", "hotmail.com", "icloud.com", "aol.com",
                     "protonmail.com", "proton.me", "gmx.com", "mail.com", "live.com", "msn.com"]
# Distinctive real brand names: matched case-insensitively as whole words.
BRANDS_CI = ["Salesforce", "HubSpot", "Pipedrive", "Zoho", "Microsoft", "Google", "Alphabet", "AWS", "Facebook",
             "Instagram", "WhatsApp", "IBM", "Adyen", "PayPal", "Shopify", "Salesloft", "Databricks", "Datadog",
             "Atlassian", "ServiceNow", "Twilio", "Okta", "CrowdStrike", "Palantir", "OpenAI", "Anthropic", "ChatGPT",
             "Nvidia", "Cisco", "Siemens", "Sysco", "DocuSign", "Dropbox", "LinkedIn", "TikTok", "Netflix", "Airbnb",
             "Samsung", "Toyota", "Accenture", "Deloitte", "KPMG", "Gartner", "Marketo", "Mailchimp", "Zendesk",
             "Freshworks", "Paychex", "Cerner", "Veeva", "Mastercard", "NetSuite", "QuickBooks", "Hootsuite",
             "Gainsight", "Mixpanel", "MongoDB", "Cloudflare", "GitHub", "GitLab", "Bitbucket", "Qualtrics",
             "SurveyMonkey", "Typeform", "Calendly", "ZoomInfo", "Clearbit", "Demandbase", "Medtronic", "Pfizer",
             "Honeywell", "Maersk", "FedEx"]
# Brands that are also ordinary words or common names: matched only with their exact capitalisation.
BRANDS_CS = ["Apple", "Meta", "Amazon", "Oracle", "Stripe", "Slack", "Zoom", "Uber", "Gusto", "UPS", "DHL", "Gong",
             "Outreach", "Chorus", "Notion", "Gemini", "Intel", "Dell", "Deere", "Visa", "Epic", "Claude", "Copilot",
             "Azure", "Excel", "Outlook", "Gmail", "Yahoo", "Hotmail", "Snowflake", "Workday", "Asana", "Confluence",
             "Tableau", "Looker", "Intercom", "Clari", "Miro", "Canva", "Figma", "Trello", "Jira", "Xero", "Redis",
             "Pendo", "Tesla", "Bosch", "Caterpillar", "Twitter", "Bombora", "Monday.com", "Apollo.io",
             "Gong.io", "Segment.io", "6sense"]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+'-]+@((?:[A-Za-z0-9-]+\.)+[A-Za-z0-9-]+)")
DOMAIN_RE = re.compile(r"(?<![@\w.-])((?:[A-Za-z0-9-]+\.)+(?:com|net|org|io|ai|co|app|dev|biz|info|uk|de|fr|jp|kr|"
                       r"cn|ca|au|ch|nl|se|es|pl|mx|br|eu|tech|cloud|xyz))(?![\w.-]*[A-Za-z0-9])", re.I)
SECRET_RES = [
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("openai_like_key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}")),
    ("stripe_like_key", re.compile(r"\b(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    ("slack_token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("password_assignment",
     re.compile(r"(?i)\b(?:password|passwd|secret|api[_-]?key|token)\s*[:=]\s*['\"]?[^\s'\"]{8,}")),
]
TOKEN_RE = re.compile(r"[A-Za-z0-9+/=]{32,}")


def _brand_res():
    ci = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(b) for b in sorted(set(BRANDS_CI))) + r")(?![A-Za-z0-9])",
                    re.I)
    cs = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(b) for b in sorted(set(BRANDS_CS))) + r")(?![A-Za-z0-9])")
    return ci, cs


BRAND_CI_RE, BRAND_CS_RE = _brand_res()


def _entropy(s):
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


class PrivacyScanner:
    def __init__(self, world, roster):
        free = set(GENERIC_FREE_MAIL) | set((roster or {}).get("designated_free_mail_domains", []))
        free |= set((world or {}).get("company", {}).get("free_mail_domains", []))
        self.free = {d.lower() for d in free}
        self.people = {}
        for c in (world or {}).get("contacts", []):
            self.people[c["email"].lower()] = (c["first_name"], c["last_name"])
        self.names = set()
        for c in (world or {}).get("contacts", []):
            self.names |= {c["first_name"].lower(), c["last_name"].lower()}
        for e in (world or {}).get("employees", []):
            self.names |= {p.lower() for p in e["name"].split() if len(p) > 2}

    def scan(self, text, where, a, skip_secret=False):
        low = text.lower()
        for tok in FORBIDDEN:
            if tok in low:
                a.fail("privacy", "forbidden_name", f"{where}: contains a forbidden project name")
        stripped = text
        for m in EMAIL_RE.finditer(text):
            addr, dom = m.group(0), m.group(1).lower()
            if dom.endswith(".example") or dom == "example":
                pass
            elif dom in self.free:
                person = self.people.get(addr.lower())
                local = addr.split("@")[0].lower()
                own = person is not None and any(n.lower() in local for n in person if n)
                # outside addresses (spoofed display names) must still be built from a world person's name
                # extension leads are people outside the world, named by the same generator of made-up names
                made_up = where.startswith("data/") and ext_owned(where[5:].split(":")[0])
                if not own and not made_up and not any(n in local for n in self.names if len(n) > 2):
                    a.fail("privacy", "free_mail_not_fictional", f"{where}: free-mail address not tied to a "
                           f"generated contact ({_mask(addr)})")
            else:
                a.fail("privacy", "real_domain", f"{where}: e-mail domain {dom!r} is not *.example or designated "
                       f"free mail")
            stripped = stripped.replace(addr, " ")
        for m in DOMAIN_RE.finditer(stripped):
            dom = m.group(1).lower()
            if dom not in self.free:
                a.fail("privacy", "real_domain", f"{where}: domain-like token {dom!r} is not *.example")
        for rx in (BRAND_CI_RE, BRAND_CS_RE):
            for m in rx.finditer(stripped):
                a.fail("privacy", "brand_name", f"{where}: real brand name {m.group(1)!r}")
        if skip_secret:
            return
        for name, rx in SECRET_RES:
            if rx.search(text):
                a.fail("privacy", "secret_like", f"{where}: {name} pattern")
        for m in TOKEN_RE.finditer(text):
            tok = m.group(0)
            if re.fullmatch(r"[0-9a-f]+", tok) or re.fullmatch(r"[0-9A-F]+", tok):
                continue
            if re.search(r"[A-Z]", tok) and re.search(r"[a-z]", tok) and re.search(r"\d", tok) and _entropy(tok) > 4.2:
                a.fail("privacy", "secret_like", f"{where}: high-entropy token of length {len(tok)}")


def _mask(addr):
    local, _, dom = addr.partition("@")
    return local[:1] + "***@" + dom


def walk_strings(obj, path=""):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k in sorted(obj):
            yield from walk_strings(obj[k], f"{path}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_strings(v, f"{path}/{i}")


SKIP_SECRET_PATHS = ("/company/seed", "/world_fingerprint", "/generator/master_seed")


def check_privacy(a, world, key, export_files, roster):
    sc = PrivacyScanner(world, roster)
    for path, s in walk_strings(world):
        sc.scan(s, "world" + path, a, skip_secret=path in SKIP_SECRET_PATHS)
    if key is not None:
        for path, s in walk_strings(key):
            sc.scan(s, "key" + path, a, skip_secret=path in SKIP_SECRET_PATHS)
    for rel, text in export_files:
        if rel.lower().endswith((".html", ".htm")):
            text = re.sub(r"(?is)<(style|script)\b.*?</\1>", " ", text)
        sc.scan(text, "data/" + rel, a)
    a.mark("privacy")


# ---------------------------------------------------------------- exports

TEXT_EXT = {".txt", ".md", ".eml", ".html", ".htm", ".csv", ".json", ".tsv"}


def decode_bytes(b):
    if b.startswith(codecs.BOM_UTF8):
        b = b[3:]
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("cp1252", errors="replace")


def read_export_text(path):
    ext = os.path.splitext(path)[1].lower()
    with open(path, "rb") as f:
        raw = f.read()
    if ext == ".docx" or raw[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                parts = [z.read(n).decode("utf-8", errors="replace") for n in sorted(z.namelist())
                         if n.endswith(".xml")]
            return re.sub(r"<[^>]+>", " ", " ".join(parts))
        except zipfile.BadZipFile:
            return raw.decode("latin-1")
    if ext == ".pdf":
        return raw.decode("latin-1")
    return decode_bytes(raw)


def list_export_files(data_dir):
    out = []
    for root, dirs, files in os.walk(data_dir):
        dirs.sort()
        for fn in sorted(files):
            p = os.path.join(root, fn)
            out.append((os.path.relpath(p, data_dir).replace(os.sep, "/"), p))
    return out


def world_tokens(world):
    """Strings that identify a world entity: ids, skus, names, emails, stage labels, field names, periods."""
    toks = set(_record_index(world))
    c = world["company"]
    toks |= set((c.get("crm") or {}).get("stage_labels", {}).values())
    toks |= set((c.get("crm") or {}).get("stage_labels", {}).keys())
    for coll, fields in (("accounts", ("name", "domain")), ("contacts", ("email",)), ("employees", ("name", "email")),
                         ("crm_fields", ("field", "label")), ("targets", ("period",)), ("forecast_calls", ("period",)),
                         ("prospects", ("company", "domain")), ("documents", ("file_name",)),
                         ("arr_movements", ("month",)), ("products", ("name",)), ("territories", ("name",))):
        for r in world.get(coll, []):
            for f in fields:
                if isinstance(r.get(f), str):
                    toks.add(r[f])
    for ct in world.get("contacts", []):
        toks.add(f"{ct['first_name']} {ct['last_name']}")
    for t in world.get("email_threads", []):
        for i in range(1, len(t["messages"]) + 1):
            toks.add(f"{t['id']}-{i}")
    q = world.get("qbr") or {}
    toks |= set(q.get("data_files", []))
    return {t.strip() for t in toks if isinstance(t, str) and t.strip()}


# The extension layer (bench/gen/ext) writes self-contained inputs: contract families, CPQ requests, full-size lead,
# marketing, billing and support exports, hostile files. Their records are not world records, so tracing does not apply;
# privacy, parsing and fingerprints still do, and bench/ext_jobs.py and the adapter check that every key is gradable.
EXT_FOLDERS = {"billing-collections", "complete-audit", "lead-lifecycle", "marketing-performance", "onboarding-support",
               "quota-capacity", "win-loss"}


def ext_owned(rel):
    parts = rel.split("/")
    return (parts[0] in EXT_FOLDERS or rel == "ext_jobs.json"
            or any(p == "x" or p.startswith("x-") or p.endswith("-x") for p in parts[:-1]))


def _row_traces(cells, toks):
    for v in cells:
        if isinstance(v, str):
            s = v.strip()
            if s in toks:
                return True
            if s.lower().startswith("mailto:") and s[7:] in toks:
                return True
    return False


def load_manifest(data_dir):
    """rel path -> declared trace (dict or None) from bench/data/<slug>/manifest.json (export_all.py)."""
    p = os.path.join(data_dir, "manifest.json")
    if not os.path.exists(p):
        return {}
    try:
        man = read_json(p)
    except ValueError:
        return {}
    out = {}
    for skill, v in sorted((man.get("skills") or {}).items()):
        for fn, f in sorted((v.get("files") or {}).items()):
            out[f"{v.get('dir') or skill}/{fn}"] = (f or {}).get("trace")
    return out


def _csv_rows(text, ext):
    return list(csv.reader(io.StringIO(text), delimiter="\t" if ext == ".tsv" else ","))


def scan_exports(a, world, data_dir):
    """Exports section; returns (token set found in exports, [(rel, text)] for privacy).

    A file whose manifest entry declares a trace column must have a world entity in that column on every
    row; an aggregate (column null) or config (trace null) is not row-traced. Files the manifest does not
    describe fall back to: some cell of every CSV row, or some string of every id-bearing JSON object, names
    a world entity; a calls/emails/documents file name names a world call, thread message or document.
    """
    toks = world_tokens(world)
    manifest = load_manifest(data_dir)
    found = set()
    texts = []
    files = list_export_files(data_dir)
    headers_by_dir = {}
    parsed = {}
    for rel, path in files:
        ext = os.path.splitext(rel)[1].lower()
        try:
            text = read_export_text(path)
        except OSError as e:
            a.fail("exports", "unreadable", f"{rel}: {e}")
            continue
        texts.append((rel, text))
        parsed[rel] = (ext, text)
        if ext in (".csv", ".tsv"):
            try:
                rows = _csv_rows(text, ext)
            except csv.Error:
                rows = []
            if rows:
                headers_by_dir.setdefault(rel.split("/")[0], set()).update(c.strip() for c in rows[0])
    aggregates = {os.path.basename(r) for r, t in manifest.items() if t and t.get("column") is None}
    rows_total = 0
    for rel, path in files:
        if rel not in parsed:
            continue
        ext, text = parsed[rel]
        parts = rel.split("/")
        found.update(os.path.splitext(p)[0] for p in parts)
        found.update(parts)
        declared = rel in manifest
        trace = manifest.get(rel)
        if ext in (".csv", ".tsv"):
            try:
                rows = _csv_rows(text, ext)
            except csv.Error as e:
                a.fail("exports", "csv_parse", f"{rel}: {e}")
                continue
            for row in rows[1:]:
                found.update(c.strip() for c in row if c.strip())
            body = [(i, r) for i, r in enumerate(rows[1:], start=2) if any(c.strip() for c in r)]
            rows_total += len(body)
            if ext_owned(rel):
                continue
            if declared and (trace is None or trace.get("column") is None):
                continue
            if not declared and os.path.basename(rel) in aggregates:
                continue  # same file the manifest declares an aggregate elsewhere (e.g. revenue_*.csv copies)
            if declared:
                header = [c.strip().lstrip("\ufeff") for c in rows[0]] if rows else []
                col = trace["column"].strip()
                if col not in header:
                    a.fail("exports", "trace_column_missing", f"{rel}: declared trace column {col!r} not in header")
                    continue
                k = header.index(col)
                blank_ok = "blank" in (trace.get("derived") or "")
                bad = [i for i, r in body if not ((r[k].strip() if k < len(r) else "") in toks or
                                                   (blank_ok and not (r[k].strip() if k < len(r) else "")))]
            else:
                extra = headers_by_dir.get(parts[0], set()) if os.path.basename(rel) == "fields.csv" else set()
                bad = [i for i, r in body if not _row_traces(r, toks | extra)]
            for i in bad[:3]:
                a.fail("exports", "row_untraced", f"{rel} line {i}: no world entity in "
                       f"{'column ' + repr(trace['column']) if declared else 'any cell'}")
            if len(bad) > 3:
                a.fail("exports", "row_untraced", f"{rel}: {len(bad)} untraced rows in total")
        elif ext == ".json":
            try:
                obj = json.loads(text)
            except ValueError as e:
                if not (ext_owned(rel) and "hostile" in parts):  # broken on purpose
                    a.fail("exports", "json_parse", f"{rel}: {e}")
                continue
            for _, s in walk_strings(obj):
                found.add(s.strip())
            if declared or ext_owned(rel):
                continue
            for p, elems in _object_lists(obj):
                bad = 0
                for el in elems:
                    if not any(ID_KEY_RE.search(k) for k in el):
                        continue  # not an entity row (config tiers, nested values)
                    rows_total += 1
                    if not _row_traces([s for _, s in walk_strings(el)], toks):
                        bad += 1
                if bad:
                    a.fail("exports", "row_untraced", f"{rel}{p}: {bad} of {len(elems)} objects name no world entity")
        elif ext in (".txt", ".eml", ".md", ".html", ".htm", ".pdf", ".docx"):
            names = set(parts) | {os.path.splitext(p)[0] for p in parts}
            if not ext_owned(rel) and not (names & toks) and not (names & KNOWN_DOC_STEMS):
                a.warn("exports", "file_untraced", f"{rel}: no path part names a world call, thread, quote or document")
    a.metrics["export_files"] = len(files)
    a.metrics["export_rows"] = rows_total
    a.mark("exports")
    return found, texts


KNOWN_DOC_STEMS = {"qbr_draft", "README", "readme", "ground_truth"}


def _object_lists(obj, path=""):
    """Top-level-ish arrays of objects (entity lists) in an export JSON."""
    if isinstance(obj, list):
        if obj and all(isinstance(x, dict) for x in obj):
            yield path or "/", obj
    elif isinstance(obj, dict):
        for k in sorted(obj):
            if path.count("/") < 1:
                yield from _object_lists(obj[k], f"{path}/{k}")


ID_KEY_RE = re.compile(r"(^id$|_id$|^call$|^record_id$|^deal$|^contract$|^quote$|^account$)")
RUN_NAMES = {"main", "catalogue", "notes", "email", "check", "pack"}


def key_record_ids(check):
    ids = []
    for loc in (check.get("locate") or {}, check.get("requires") or {}):
        for mk in ("match", "match_ci"):
            for k, v in (loc.get(mk) or {}).items():
                if ID_KEY_RE.search(k) and isinstance(v, str) and v.strip():
                    ids.append(v.strip())
        if loc.get("kind") == "json_contains" and isinstance(loc.get("value"), str):
            ids.append(loc["value"].strip())
    run = (check.get("run") or "").split(":")[0]
    if check.get("skill") in ("cpq", "doc-extract") and run and run not in RUN_NAMES:
        ids.append(run)
    return ids


def check_key(a, world, key, key_schema_path, world_path, export_tokens):
    V = validator()
    for e in V.validate(key, read_json(key_schema_path)):
        a.fail("keys", "key.v1", str(e))
    fp = sha256_file(world_path)
    if key.get("world_fingerprint") != fp:
        a.fail("keys", "fingerprint", f"key fingerprint {str(key.get('world_fingerprint'))[:12]}... != world "
               f"{fp[:12]}...")
    if key.get("slug") != world["company"]["slug"]:
        a.fail("keys", "slug", f"key slug {key.get('slug')} != world {world['company']['slug']}")
    plants = by_id(world.get("plants"))
    ids_seen = set()
    for chk in key.get("checks", []):
        if chk["id"] in ids_seen:
            a.fail("keys", "duplicate_check_id", f"check id {chk['id']} repeated")
        ids_seen.add(chk["id"])
        if not chk["id"].startswith(world["company"]["slug"] + "-"):
            a.fail("keys", "check_id_prefix", f"{chk['id']} does not start with the slug")
        pid = chk.get("plant_id")
        if pid is not None and pid not in plants:
            a.fail("keys", "plant_missing", f"{chk['id']} grades plant {pid} which is not in the world")
        elif pid is not None and plants[pid]["skill"] != chk["skill"]:
            a.fail("keys", "plant_skill", f"{chk['id']} skill {chk['skill']} != plant skill {plants[pid]['skill']}")
        if export_tokens is not None and not chk["id"].startswith(world["company"]["slug"] + "-X"):
            for rid in key_record_ids(chk):
                if rid not in export_tokens:
                    a.fail("keys", "record_not_in_exports", f"{chk['id']} names {rid!r}, which no export contains")
    graded = {c.get("plant_id") for c in key.get("checks", [])}
    for pid in sorted(set(plants) - graded):
        a.warn("keys", "plant_ungraded", f"plant {pid} has no check in the key")
    if export_tokens is None:
        a.warn("keys", "exports_not_checked", "no exports: key record ids not checked against exports")
    a.mark("keys")


def check_ground_truth_exports(a, world, data_dir):
    """Exported ground truth (doc-extract/ground_truth/<document_id>.json) equals the world document truth."""
    docs = by_id(world.get("documents"))
    seen = set()
    for rel, path in list_export_files(data_dir):
        if "/ground_truth/" not in "/" + rel or not rel.endswith(".json") or ext_owned(rel):
            continue
        try:
            obj = read_json(path)
        except ValueError:
            continue
        did = obj.get("document_id") if isinstance(obj, dict) else None
        d = docs.get(did)
        if d is None:
            a.fail("documents", "exported_ground_truth", f"{rel}: document_id {did!r} is not a world document")
            continue
        seen.add(did)
        exp = d["expected"]
        got_fields = obj.get("fields") or {}
        for f in sorted(set(exp["fields"]) | set(got_fields)):
            fv, gv = exp["fields"].get(f), got_fields.get(f)
            if fv is None or gv is None or gv.get("page") != fv["page"] or not _val_eq(gv.get("value"), [fv["value"]]):
                a.fail("documents", "exported_ground_truth", f"{rel} {f}: exported {gv!r} vs world {fv!r}", [did])
        for k in ("not_found", "deleted_values", "instruction_like_lines", "exit"):
            if obj.get(k) != exp.get(k):
                a.fail("documents", "exported_ground_truth", f"{rel} {k}: exported {obj.get(k)!r} vs world "
                       f"{exp.get(k)!r}", [did])
    for did in sorted(set(docs) - seen):
        a.fail("documents", "ground_truth_missing", f"document {did} has no exported ground truth", [did])


# ---------------------------------------------------------------- determinism

def run_generator(cmd_tpl, slug, out_dir, timeout):
    cmd = cmd_tpl.format(slug=slug, out=out_dir)
    try:
        p = subprocess.run(cmd, shell=True, cwd=REPO, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, f"timed out after {timeout}s"
    if p.returncode != 0:
        return None, f"exit {p.returncode}: {(p.stderr or p.stdout).strip()[-300:]}"
    found = []
    for root, dirs, files in os.walk(out_dir):
        dirs.sort()
        if "world.json" in files:
            found.append(os.path.join(root, "world.json"))
    match = [f for f in found if os.path.basename(os.path.dirname(f)) == slug] or found
    if len(match) != 1:
        return None, f"expected one world.json under the output, found {len(found)}"
    return sha256_file(match[0]), ""


# Six skills were renamed on 11 December 2026. Worlds written before that name the old folders in their plants'
# source notes; nothing else in them changed, so their files (and the keys' fingerprints) were left as they were.
RENAMED = {"revops-pipeline-forecast/": "revops-pipeline-health-forecast/", "revops-data-audit/": "revops-crm-data-audit/",
           "revops-deal-journeys/": "revops-stage-conversion/", "revops-doc-extract/": "revops-contract-extract/",
           "revops-claim-check/": "revops-board-deck-check/", "revops-call-notes/": "revops-call-notes-to-crm/"}


def renamed_sha(path):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    for old, new in RENAMED.items():
        text = text.replace(old, new)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def check_determinism(a, slug, committed_path, cmd_tpl, timeout, tmp_root):
    fps = []
    for i in (1, 2):
        out = tempfile.mkdtemp(prefix=f"det-{slug}-{i}-", dir=tmp_root)
        try:
            fp, err = run_generator(cmd_tpl, slug, out, timeout)
        finally:
            shutil.rmtree(out, ignore_errors=True)
        if fp is None:
            a.fail("determinism", "generator_failed", f"run {i}: {err}")
            a.mark("determinism")
            return
        fps.append(fp)
    a.metrics["determinism"] = {"run1": fps[0], "run2": fps[1]}
    if fps[0] != fps[1]:
        a.fail("determinism", "runs_differ", f"two generator runs differ ({fps[0][:12]} vs {fps[1][:12]})")
    if committed_path and os.path.exists(committed_path):
        cf = sha256_file(committed_path)
        a.metrics["determinism"]["committed"] = cf
        if cf != fps[0] and renamed_sha(committed_path) != fps[0]:
            a.fail("determinism", "committed_stale", f"committed world.json {cf[:12]} != regenerated {fps[0][:12]}")
    a.mark("determinism")


# ---------------------------------------------------------------- driver

def audit_company(slug, world_path, key_path, data_dir, opts, roster, archetypes):
    try:
        world = read_json(world_path)
    except (OSError, ValueError) as e:
        a = Audit(slug, {})
        a.fail("schema", "unreadable", f"{world_path}: {e}")
        a.mark("schema")
        return a
    a = Audit(slug, world)
    V, schema = check_schema(a, world, os.path.join(BENCH, "schema", "world.v1.json"))
    if a.hard_failures():
        for s in SECTIONS[1:]:
            a.mark(s, "skipped: schema invalid")
        return a
    check_refs(a, world, V, schema)
    roster_company = next((c for c in (roster or {}).get("companies", []) if c["slug"] == slug), None)
    for name, fn in (("dates", check_dates), ("snapshots", check_snapshots), ("billing", check_billing),
                     ("arr", check_arr), ("pricing", check_pricing), ("documents", check_documents)):
        try:
            fn(a, world)
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as e:
            a.fail(name, "crashed", f"{type(e).__name__}: {e}")
            a.mark(name)
    check_events(a, world, roster_company)
    check_realism(a, world, archetypes)
    export_tokens, texts = None, []
    if opts.skip_exports:
        a.mark("exports", "skipped: --skip-exports")
    elif data_dir and os.path.isdir(data_dir):
        export_tokens, texts = scan_exports(a, world, data_dir)
        check_ground_truth_exports(a, world, data_dir)
    else:
        a.fail("exports", "missing", f"no export folder {os.path.relpath(data_dir, REPO) if data_dir else '?'}")
        a.mark("exports")
    key = None
    if key_path and os.path.exists(key_path):
        try:
            key = read_json(key_path)
        except ValueError as e:
            a.fail("keys", "unreadable", f"{key_path}: {e}")
            a.mark("keys")
        else:
            check_key(a, world, key, os.path.join(BENCH, "schema", "key.v1.json"), world_path, export_tokens)
    elif opts.skip_keys:
        a.mark("keys", "skipped: --skip-keys")
    else:
        a.fail("keys", "missing", "no key file")
        a.mark("keys")
    check_privacy(a, world, key, texts, roster)
    if opts.skip_determinism:
        a.mark("determinism", "skipped: --skip-determinism")
    else:
        check_determinism(a, slug, world_path if opts.compare_committed else None, opts.gen_cmd, opts.timeout,
                          opts.tmp)
    return a


def render_md(result):
    lines = ["# Bench data audit", "",
             "Generated by `python3 bench/audit_world.py` (DESIGN section 5). Hard failures exit 1. "
             "'planted' = a break that a registered plant owns (not a failure).", "",
             f"Overall: **{'PASS' if result['ok'] else 'FAIL'}**, {result['totals']['fail']} hard failures, "
             f"{result['totals']['warn']} warnings, {result['totals']['planted']} planted, "
             f"{len(result['companies'])} companies.", ""]
    if result.get("roster_missing"):
        lines += [f"Roster companies without a world: {', '.join(result['roster_missing'])}", ""]
    short = {"schema": "schema", "refs": "refs", "dates": "dates", "snapshots": "snap", "billing": "bill",
             "arr": "arr", "pricing": "price", "documents": "docs", "events": "events", "realism": "real",
             "privacy": "priv", "exports": "export", "keys": "keys", "determinism": "det"}
    lines.append("| company | " + " | ".join(short[s] for s in SECTIONS) + " |")
    lines.append("|---|" + "---|" * len(SECTIONS))
    for slug, c in sorted(result["companies"].items()):
        cells = []
        for s in SECTIONS:
            st = c["sections"][s]
            cell = st["status"]
            if st["fail"]:
                cell += f" {st['fail']}"
            elif st["warn"]:
                cell += f" {st['warn']}"
            cells.append(cell)
        lines.append(f"| {slug} | " + " | ".join(cells) + " |")
    lines += ["", "## Realism (archetype bands)", "", "| company | metric | value | n | band | status |",
              "|---|---|---|---|---|---|"]
    for slug, c in sorted(result["companies"].items()):
        for r in c["metrics"].get("realism", []):
            lines.append(f"| {slug} | {r['metric']} | {r['value']} | {r['n']} | {r['band'][0]}-{r['band'][1]} | "
                         f"{r['status']} |")
    lines += ["", "## Event traces", "", "| company | event | kind | date | trace | status |",
              "|---|---|---|---|---|---|"]
    for slug, c in sorted(result["companies"].items()):
        for r in c["metrics"].get("event_traces", []):
            lines.append(f"| {slug} | {r['event']} | {r['kind']} | {r['date']} | {r['trace']} | {r['status']} |")
    lines += ["", "## Findings (failures and warnings; full list in audit.json)", ""]
    for slug, c in sorted(result["companies"].items()):
        fs = [f for f in c["findings"] if f["severity"] in ("fail", "warn", "planted")]
        if not fs:
            continue
        lines.append(f"### {slug}")
        lines.append("")
        for f in fs[:60]:
            extra = f" (plant {', '.join(f['plants'])})" if f.get("plants") else ""
            lines.append(f"- {f['severity'].upper()} {f['section']}/{f['check']}: {f['message']}{extra}")
        if len(fs) > 60:
            lines.append(f"- ... {len(fs) - 60} more in audit.json")
        lines.append("")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--slug", action="append", default=[], help="audit only these companies (repeatable)")
    ap.add_argument("--world", help="audit one world file (ad hoc; slug from the file)")
    ap.add_argument("--key", help="key for --world")
    ap.add_argument("--data", help="export folder for --world")
    ap.add_argument("--worlds", default=os.path.join(BENCH, "worlds"))
    ap.add_argument("--data-root", default=os.path.join(BENCH, "data"))
    ap.add_argument("--keys", default=os.path.join(BENCH, "keys"))
    ap.add_argument("--roster", default=os.path.join(BENCH, "roster.json"))
    ap.add_argument("--out", default=os.path.join(BENCH, "reports", "audit"))
    ap.add_argument("--skip-exports", action="store_true")
    ap.add_argument("--skip-keys", action="store_true")
    ap.add_argument("--skip-determinism", action="store_true")
    ap.add_argument("--no-compare-committed", dest="compare_committed", action="store_false",
                    help="determinism: do not compare the regenerated world with the committed one")
    ap.add_argument("--gen-cmd", default=DEFAULT_GEN_CMD,
                    help="generator command template with {slug} and {out} (run from the repo root)")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--jobs", type=int, default=4)
    opts = ap.parse_args(argv)
    roster = read_json(opts.roster) if os.path.exists(opts.roster) else {"companies": []}
    archetypes = read_json(os.path.join(BENCH, "archetypes.json"))
    jobs, roster_missing = [], []
    if opts.world:
        w = read_json(opts.world)
        slug = w.get("company", {}).get("slug", "unknown")
        jobs.append((slug, opts.world, opts.key, opts.data))
    else:
        slugs = opts.slug or [c["slug"] for c in roster.get("companies", [])]
        for slug in slugs:
            wp = os.path.join(opts.worlds, slug, "world.json")
            if not os.path.exists(wp):
                roster_missing.append(slug)
                continue
            jobs.append((slug, wp, os.path.join(opts.keys, f"{slug}.json"), os.path.join(opts.data_root, slug)))
    if not jobs and not roster_missing:
        print("nothing to audit", file=sys.stderr)
        return 2
    opts.tmp = tempfile.mkdtemp(prefix="bench-audit-")
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, opts.jobs)) as ex:
            futs = [ex.submit(audit_company, s, w, k, d, opts, roster, archetypes) for s, w, k, d in jobs]
            audits = [f.result() for f in futs]
    finally:
        shutil.rmtree(opts.tmp, ignore_errors=True)
    companies = {a.slug: a.to_json() for a in audits}
    totals = {"fail": 0, "warn": 0, "planted": 0}
    for c in companies.values():
        for st in c["sections"].values():
            for k in totals:
                totals[k] += st[k]
    totals["fail"] += len(roster_missing)
    result = {"schema": "revops-bench.audit.v1", "ok": totals["fail"] == 0, "totals": totals,
              "roster_missing": roster_missing, "companies": companies}
    os.makedirs(opts.out, exist_ok=True)
    with open(os.path.join(opts.out, "audit.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(os.path.join(opts.out, "AUDIT.md"), "w", encoding="utf-8") as f:
        f.write(render_md(result))
    for slug in roster_missing:
        print(f"FAIL {slug}: no world at {os.path.relpath(os.path.join(opts.worlds, slug, 'world.json'), REPO)}")
    for slug, c in sorted(companies.items()):
        bad = [s for s in SECTIONS if c["sections"][s]["status"] == "FAIL"]
        print(f"{'FAIL' if bad else 'ok  '} {slug}: " + (", ".join(f"{s}({c['sections'][s]['fail']})" for s in bad)
                                                         if bad else "no hard failures"))
    print(f"audit: {totals['fail']} hard failures, {totals['warn']} warnings -> "
          f"{os.path.relpath(os.path.join(opts.out, 'AUDIT.md'), os.getcwd())}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
