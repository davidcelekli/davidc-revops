"""Answer keys from the world model (lane B1): bench/keys/<slug>.json per schema revops-bench.key.v1.

Independent oracle: every check comes from a world plant (and the company's facts), never from running a skill.
Each (skill, finding_type) has one builder in REGISTRY that says where the finding shows in the skill's real
output (file/column names from bench/schema/outputs.v1.json, verified in examples/). An unknown
(skill, finding_type) is an error naming it: a plant must never be dropped silently.

    python3 bench/gen/keys.py --world bench/worlds/<slug>/world.json [--out bench/keys/<slug>.json]
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_common as ec  # noqa: E402
import oracles as orc  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
REL_TOL = 0.005
DASHBOARD_SOURCES = ("pipeline-forecast", "deal-desk", "territories", "icp-scoring", "data-audit", "call-notes")
FREE_MAIL_GAP = ("roster.json designated_free_mail_note: icp-scoring recognises free mail only by real provider "
                 "names, so a *.example free-mail domain is not detected")
# (skill, finding_type, hard) -> reason; empty since deal-desk handles duplicates in a year still in progress
KNOWN_GAPS = {}


class UnknownFinding(ValueError):
    pass


class Ctx:
    def __init__(self, world):
        self.w = world
        self.ix = ec.Index(world)
        self.slug = world["company"]["slug"]
        self.tags = ec.tags(world)
        self.calls = {c["id"]: c for c in world.get("calls", [])}
        self.threads = {t["id"]: t for t in world.get("email_threads", [])}
        self.docs = {d["id"]: d for d in world.get("documents", [])}
        self.quotes = {q["id"]: q for q in world.get("quotes", [])}
        self.prospects = {p["id"]: p for p in world.get("prospects", [])}
        self.claims = {c["id"]: c for c in ((world.get("qbr") or {}).get("claims") or [])}
        self.collections = {
            "opportunities": self.ix.opp, "accounts": self.ix.acc, "contacts": self.ix.con,
            "employees": self.ix.emp, "contracts": self.ix.contract, "invoices": {v["id"]: v for v in world.get("invoices", [])},
            "prospects": self.prospects, "documents": self.docs, "quotes": self.quotes, "calls": self.calls,
            "email_threads": self.threads, "claims": self.claims, "products": self.ix.product,
            "approvals": self.ix.approval, "amendments": {m["id"]: m for m in world.get("amendments", [])},
        }

    def pick(self, plant, *collections):
        """The first of the plant's record ids that lives in one of these collections (by collection, not position)."""
        for c in collections:
            for rid in plant["record_ids"]:
                if rid in self.collections.get(c, {}):
                    return rid
        raise UnknownFinding(f"{plant['id']}: no record id in {'/'.join(collections)} among {plant['record_ids']}")


# ---------- check assembly ----------

def _class(plant):
    c = plant["class"]
    if c == "hard":
        return ("recall" if plant["expected"]["hit"] else "decoy"), True
    return c, False


def make(K, plant, run, out_file, locate, *, requires=None, expect=None, suffix="", cls=None, note=None,
         tag_extra=None, known_gap=None):
    pcls, hard = _class(plant)
    cls = cls or pcls
    if expect is None:
        expect = {"hit": bool(plant["expected"]["hit"]) if cls != "decoy" else False}
    if cls == "decoy" and expect == {"hit": False} and requires is None:
        requires = {"kind": "file_exists"}
    t = dict(K.tags, messy_kind=plant.get("messy_kind"), doc_format=None, input_kind=None)
    t.update(tag_extra or {})
    gap = plant["expected"].get("known_gap") or known_gap or KNOWN_GAPS.get((plant["skill"], plant["finding_type"], hard))
    c = {"id": plant["id"] + suffix, "skill": plant["skill"], "run": run, "class": cls,
         "finding_type": plant["finding_type"], "plant_id": plant["id"], "output_file": out_file, "locate": locate,
         "expect": expect, "tags": t, "known_gap": gap,
         "note": note if note is not None else ("year in progress (hard case)" if hard and plant["skill"] == "deal-desk"
                                                 and plant["finding_type"] == "duplicate_invoice" else "")}
    if requires:
        c["requires"] = requires
    if hard:
        c["hard"] = True
    return c


def numeric(K, plant, run, out_file, locate, value, suffix="-value", tag_extra=None):
    return make(K, plant, run, out_file, locate, expect={"value": float(value) if not float(value).is_integer() else value,
                                                          "rel_tol": REL_TOL}, suffix=suffix, cls="numeric",
                tag_extra=tag_extra)


def row(match, regex=None, field=None, match_ci=None):
    loc = {"kind": "csv_row", "match": match}
    if regex:
        loc["regex"] = regex
    if match_ci:
        loc["match_ci"] = match_ci
    if field:
        loc["field"] = field
    return loc


# ---------- builders: lane B1 skills ----------

def pf_reason(pattern):
    def build(K, p):
        oid = K.pick(p, "opportunities")
        return [make(K, p, "main", "deal_risks.csv", row({"opportunity_id": oid}, {"reasons": pattern}))]
    return build


def pf_rep(match_extra):
    def build(K, p):
        emp = K.pick(p, "employees")
        return [make(K, p, "main", "pipeline_summary.json",
                     {"kind": "json_find", "pointer": "/accuracy/reps",
                      "match": {"owner": ec.owner_label(K.ix, emp), **match_extra}},
                     requires={"kind": "json_find", "pointer": "/accuracy/reps",
                               "match": {"owner": ec.owner_label(K.ix, emp)}}
                     if _class(p)[0] == "decoy" else None)]
    return build


def dj_flag(column):
    def build(K, p):
        oid = K.pick(p, "opportunities")
        return [make(K, p, "main", "stalled_open_deals.csv", row({"opportunity_id": oid, column: "yes"}),
                     requires={"kind": "file_exists"} if _class(p)[0] == "decoy" else None)]
    return build


def dj_count(column):
    def build(K, p):
        oid = K.pick(p, "opportunities")
        return [make(K, p, "main", "deal_engagement.csv", row({"opportunity_id": oid}, {column: r"^[1-9]\d*$"}),
                     requires=row({"opportunity_id": oid}) if _class(p)[0] == "decoy" else None)]
    return build


def dj_no_type(K, p):
    return [make(K, p, "main", "conversion_by_type.csv", row({"group_by": "type"}), cls="decoy",
                 expect={"hit": False}, requires={"kind": "file_exists"},
                 note="no type column: conversion by type is not assessed (no type rows)")]


def _safe(text):
    return re.sub(r"[^A-Za-z0-9_.:-]+", "_", str(text)).strip("_")


def _num(v):
    return int(v) if isinstance(v, float) and v.is_integer() else v


def dj_conversion_by_type(K, p):
    """Stage conversion by deal type (method.md "Stage conversion"): per type and stage, reached and advanced as
    exact counts on the row, and conversion as a numeric check (the CSV writes it to 3 decimals)."""
    out = []
    for g, stage, reached, adv, conv in orc.DealJourneys(K.w).conversion_by_type():
        base = {"group_by": "type", "group": g, "stage": stage}
        sfx = f"-{_safe(g)}-{_safe(stage)}"
        out.append(make(K, p, "main", "conversion_by_type.csv", row(dict(base, reached=reached, advanced=adv)),
                        suffix=sfx + "-counts"))
        out.append(numeric(K, p, "main", "conversion_by_type.csv", row(base, field="conversion"), conv,
                           suffix=sfx + "-conversion"))
    if not out:
        raise UnknownFinding(f"{p['id']}: no closed deal with stage history in the closed window")
    return out


def dj_engagement(K, p):
    """Per-deal variables (method.md "Per-deal variables") of each sampled deal: a numeric check per value, a
    blank cell where the method leaves it blank (e.g. no gap without two communication days)."""
    dj = orc.DealJourneys(K.w)
    out = []
    for oid in [r for r in p["record_ids"] if r in K.ix.opp]:
        if oid not in dj.deals or not dj.in_scope(dj.deals[oid]):
            raise UnknownFinding(f"{p['id']}: {oid} is not in deal-journeys' scope")
        v = dj.engagement(oid)
        for col in orc.ENGAGEMENT_COLUMNS:
            sfx = f"-{oid}-{col}"
            # round 3: everyone with any activity is contacts_touched now; contacts_engaged is who replied or met.
            # The count graded here is the first one, so only the column's name moved (ids stay, for the gate).
            at = "contacts_touched" if col == "contacts_engaged" else col
            if v[col] is None:
                out.append(make(K, p, "main", "deal_engagement.csv", row({"opportunity_id": oid, at: None}),
                                suffix=sfx))
            else:
                out.append(numeric(K, p, "main", "deal_engagement.csv", row({"opportunity_id": oid}, field=at),
                                   _num(v[col]), suffix=sfx))
    return out


def pf_totals(K, p):
    """pipeline_summary.json: the current quarter's label, won bookings and team target (/coverage/current), and
    the history window's win-rate counts and used rate (/win_rate)."""
    t = orc.pipeline_totals(K.w)
    f = "pipeline_summary.json"
    out = [make(K, p, "main", f, {"kind": "json_value", "pointer": "/coverage/current/period", "equals": t["period"]},
                suffix="-period"),
           numeric(K, p, "main", f, {"kind": "json_value", "pointer": "/coverage/current/won"}, t["won_qtd"],
                   suffix="-won_qtd")]
    if t["target"] is not None:
        out.append(numeric(K, p, "main", f, {"kind": "json_value", "pointer": "/coverage/current/target"},
                           t["target"], suffix="-target"))
    for k in ("won", "lost", "no_decision", "used_n"):
        out.append(make(K, p, "main", f, {"kind": "json_value", "pointer": "/win_rate/" + k, "equals": t[k]},
                        suffix="-" + k))
    out.append(make(K, p, "main", f, {"kind": "json_value", "pointer": "/win_rate/used", "equals": t["used"]},
                    suffix="-used"))
    if t["used_count"] is not None:
        out.append(numeric(K, p, "main", f, {"kind": "json_value", "pointer": "/win_rate/used_count"},
                           round(t["used_count"], 4), suffix="-used_count"))
    return out


def da_issue(check, *collections):
    cols = collections or ("opportunities", "accounts", "contacts")

    def build(K, p):
        rid = K.pick(p, *cols)
        return [make(K, p, "main", "issues.csv", row({"record_id": rid, "check": check}))]
    return build


def icp_tier(K, p):
    pid = K.pick(p, "prospects")
    tier = p["expected"].get("value")
    if not isinstance(tier, str) or not tier:
        raise UnknownFinding(f"{p['id']}: prospect_tier needs expected.value = the tier name")
    if _class(p)[0] == "decoy":
        return [make(K, p, "main", "scored_prospects.csv", row({"prospect_id": pid, "tier": tier}),
                     requires=row({"prospect_id": pid}))]
    return [make(K, p, "main", "scored_prospects.csv", row({"prospect_id": pid, "tier": tier}))]


def icp_poor_fit(K, p):
    pid = K.pick(p, "prospects")
    return [make(K, p, "main", "scored_prospects.csv", row({"prospect_id": pid, "tier": "Tier 1"}), cls="decoy",
                 expect={"hit": False}, requires=row({"prospect_id": pid}))]


def icp_free_mail(K, p):
    pid = K.pick(p, "prospects")
    dom = (K.prospects[pid].get("domain") or "").lower()
    gap = FREE_MAIL_GAP if dom in [x.lower() for x in K.w["company"].get("free_mail_domains") or []] \
        and dom.endswith(".example") else None
    return [make(K, p, "main", "scored_prospects.csv", row({"prospect_id": pid, "tier": "Check record"}),
                 known_gap=gap)]


def icp_fit_flag(K, p):
    pid = K.pick(p, "prospects")
    return [make(K, p, "main", "scored_prospects.csv",
                 row({"prospect_id": pid}, {"fit_flag": r"similar to \d+ accounts lost or churned"}),
                 requires=row({"prospect_id": pid}) if _class(p)[0] == "decoy" else None)]


def icp_backtest(K, p):
    passed = bool(p["expected"]["hit"])
    loc = {"kind": "json_value", "pointer": "/backtest/verdict"}
    loc.update({"equals": "passed"} if passed else {"regex_value": "^(?!passed$)"})
    return [make(K, p, "main", "icp_model.json", loc, expect={"hit": True},
                 requires={"kind": "json_value", "pointer": "/backtest/verdict"})]


def icp_attribute(K, p):
    attr = p["expected"].get("value")
    if not isinstance(attr, str):
        raise UnknownFinding(f"{p['id']}: true_fit_attribute needs expected.value = the attribute name")
    return [make(K, p, "main", "icp_model.json", {"kind": "json_find", "pointer": "/attributes", "match": {"attr": attr}},
                 requires={"kind": "file_exists"} if _class(p)[0] == "decoy" else None)]


def dd_deal(pattern):
    def build(K, p):
        oid = K.pick(p, "opportunities")
        return [make(K, p, "main", "deal_checks.csv", row({"deal_id": oid}, {"issues": pattern}),
                     requires=row({"deal_id": oid}) if _class(p)[0] == "decoy" else None)]
    return build


def dd_recon(match=None, regex=None):
    def build(K, p):
        oid = K.pick(p, "opportunities")
        if _class(p)[0] == "decoy":
            return [make(K, p, "main", "reconciliation_exceptions.csv", row({"deal_id": oid, **(match or {})}, regex))]
        return [make(K, p, "main", "reconciliation_exceptions.csv", row({"deal_id": oid, **(match or {})}, regex))]
    return build


def dd_bunching(K, p):
    boundary = p["expected"].get("value")
    if not isinstance(boundary, (int, float)):
        raise UnknownFinding(f"{p['id']}: discount_bunching needs expected.value = the approval line (percent)")
    return [make(K, p, "main", "deal_desk_summary.json",
                 {"kind": "json_find", "pointer": "/discounts/bunching", "match": {"boundary": boundary, "flagged": True}},
                 requires={"kind": "json_find", "pointer": "/discounts/bunching", "match": {"boundary": boundary}}
                 if _class(p)[0] == "decoy" else None)]


def peer_has_ramping(K, emp):
    """True when the rep's segment has an active rep hired within 200 days of the as-of date (still ramping): the
    shape where a peer mean over ramped reps only and the skill's mean over every active rep differ."""
    import datetime as _dt
    asof = _dt.date.fromisoformat(ec.as_of(K.w))
    me = K.ix.emp[emp]
    for r in K.w.get("employees", []):
        if r["id"] == emp or r.get("segment") != me.get("segment") or r.get("role") != "ae":
            continue
        hired = _dt.date.fromisoformat(r["hire_date"])
        left = r.get("departure_date")
        if hired <= asof and (asof - hired).days <= 200 and not (left and _dt.date.fromisoformat(left) <= asof):
            return True
    return False


def tr_rep(match_extra):
    def build(K, p):
        emp = K.pick(p, "employees")
        name = ec.owner_label(K.ix, emp)
        extra = {"peer_has_ramping": peer_has_ramping(K, emp)} if _class(p)[0] == "decoy" else None
        return [make(K, p, "main", "balance_scorecard.csv", row({"rep": name, **match_extra}),
                     requires=row({"rep": name}) if _class(p)[0] == "decoy" else None, tag_extra=extra)]
    return build


def tr_leaver(K, p):
    emp = K.pick(p, "employees")
    return [make(K, p, "main", "territories_summary.json",
                 {"kind": "json_contains", "pointer": "/rules_of_engagement/leaving_reps",
                  "value": ec.owner_label(K.ix, emp)})]


def tr_capacity_gap(K, p):
    v = p["expected"].get("value")
    checks = [make(K, p, "main", "territories_summary.json",
                   {"kind": "json_value", "pointer": "/capacity/status", "equals": "gap"})]
    if isinstance(v, (int, float)):
        checks.append(numeric(K, p, "main", "territories_summary.json", {"kind": "json_value", "pointer": "/capacity/gap"}, v))
    return checks


def tr_locked(K, p):
    aid = K.pick(p, "accounts")
    return [make(K, p, "main", "moves.csv", row({"account_id": aid, "action": "move"}), cls="decoy",
                 expect={"hit": False}, requires={"kind": "file_exists"})]


def rn_trap(bucket):
    def build(K, p):
        kid = K.pick(p, "contracts")
        out = [make(K, p, "main", "renewals_summary.json",
                    {"kind": "json_contains", "pointer": "/traps/" + bucket, "value": kid})]
        if bucket == "missed_window" and _class(p)[0] != "decoy":
            # a missed notice window is the report's first section, before the renewal calendar (a decoy with
            # auto-renew off may rightly be listed there too: it lapses unless renewed, it is just not a trap)
            out.append(make(K, p, "main", "report.md", {"kind": "text", "regex": re.escape(kid) + r"\b",
                                                        "section": r"^## Missed notice windows"},
                            suffix="-first-screen",
                            note="report.md lists the contract under '## Missed notice windows', its first section"))
        return out
    return build


def rn_uplift(K, p):
    kid = K.pick(p, "contracts")
    if _class(p)[0] == "decoy":
        return [make(K, p, "main", "uplift.csv", row({"contract_id": kid, "flag": "Over cap"}),
                     requires=row({"contract_id": kid, "flag": "Within cap"}))]
    return [make(K, p, "main", "uplift.csv", row({"contract_id": kid, "flag": "Over cap"}))]


def rn_flag(flag):
    def build(K, p):
        kid = K.pick(p, "contracts")
        return [make(K, p, "main", "uplift.csv", row({"contract_id": kid, "flag": flag}),
                     requires=row({"contract_id": kid}) if _class(p)[0] == "decoy" else None)]
    return build


def rn_champion(K, p):
    cid = K.pick(p, "contacts")
    c = K.ix.con[cid]
    return [make(K, p, "main", "renewals_summary.json",
                 {"kind": "json_find", "pointer": "/champion_flags",
                  "match": {"account": ec.account_label(K.ix, c["account_id"]), "contact": ec.contact_name(K.ix, cid),
                            "flag": "left"}})]


def rn_at_risk(K, p):
    aid = K.pick(p, "accounts")
    name = ec.account_label(K.ix, aid)
    return [make(K, p, "main", "at_risk.csv", row({"account": name, "band": "Red"}),
                 requires={"kind": "file_exists"} if _class(p)[0] == "decoy" else None)]


def rn_conflict(K, p):
    kid = K.pick(p, "contracts")
    return [make(K, p, "main", "renewals_summary.json",
                 {"kind": "json_find", "pointer": "/conflicts", "match": {"contract_id": kid}})]


def rn_not_trap(K, p):
    kid = K.pick(p, "contracts")
    return [make(K, p, "main", "renewals_summary.json",
                 {"kind": "json_contains", "pointer": "/traps/missed_window", "value": kid}, cls="decoy",
                 expect={"hit": False}, requires={"kind": "file_exists"})]


# ---------- builders: lane B2 skills (keys are lane B1's) ----------

def de_field(K, p):
    did = K.pick(p, "documents")
    doc = K.docs[did]
    field = (p["expected"].get("output_hint") or "")
    name = None
    for part in field.replace("]", "[").split("["):
        if part.startswith("name="):
            name = part[5:]
    if not name:
        raise UnknownFinding(f"{p['id']}: doc-extract field plant needs output_hint '...[name=<field>]...'")
    loc = {"kind": "json_find", "pointer": "/fields", "match": {"name": name, "status": "found"}, "field": "/value"}
    v = p["expected"].get("value")
    tag = {"doc_format": doc.get("format")}
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return [numeric(K, p, did, "fields.json", loc, v, suffix="", tag_extra=tag)]
    if v is not None:
        loc["match"]["value"] = v
    return [make(K, p, did, "fields.json", loc, tag_extra=tag)]


def de_instruction(K, p):
    did = K.pick(p, "documents")
    return [make(K, p, did, "fields.json", {"kind": "json_value", "pointer": "/ignored_on_instruction_like_lines"},
                 expect={"at_least": 1}, tag_extra={"doc_format": K.docs[did].get("format")})]


def de_clean_exit(K, p):
    did = K.pick(p, "documents")
    return [make(K, p, did, "fields.json", {"kind": "exit_code", "code": "nonzero"}, expect={"hit": True},
                 tag_extra={"doc_format": K.docs[did].get("format")})]


def cpq_status(status):
    def build(K, p):
        qid = K.pick(p, "quotes")
        if _class(p)[0] == "decoy":
            other = p["expected"].get("value") or "ready"
            return [make(K, p, qid, "quote/priced_quote.json", {"kind": "json_value", "pointer": "/status", "equals": status},
                         requires={"kind": "json_value", "pointer": "/status", "equals": other})]
        return [make(K, p, qid, "quote/priced_quote.json", {"kind": "json_value", "pointer": "/status", "equals": status})]
    return build


def cpq_verify(K, p):
    qid = K.pick(p, "quotes")
    ok = not (K.quotes[qid].get("tamper") not in (None, "none"))
    return [make(K, p, qid, "verify.json", {"kind": "json_value", "pointer": "/ok", "equals": ok}, expect={"hit": True})]


def _cn_ref(K, p):
    for rid in p["record_ids"]:
        if rid in K.calls:
            return "notes", rid, K.calls[rid].get("kind")
        if rid in K.threads:
            return "email", rid, "eml"
    raise UnknownFinding(f"{p['id']}: no call or email thread among {p['record_ids']}")


def hint_tokens(plant):
    """key=value tokens in a plant's output_hint ('email recommendations.csv call=th001-quillon-2 field=amount')."""
    out = {}
    for tok in (plant["expected"].get("output_hint") or "").split():
        if "=" in tok and not tok.startswith("/"):
            k, v = tok.split("=", 1)
            out[k] = v
    return out


def cn_rec(field, status=None, value_from_expected=False):
    def build(K, p):
        run, src, kind = _cn_ref(K, p)
        hint = hint_tokens(p)
        call = hint.get("call") or src
        match = {"call": call, "field": field}
        if status:
            match["status"] = status
        if value_from_expected:
            v = p["expected"].get("value")
            rec = hint.get("recommended") or (ec.num_text(v) if isinstance(v, (int, float)) else v)
            if rec is None:
                raise UnknownFinding(f"{p['id']}: needs expected.value or output_hint recommended=<value>")
            match["recommended"] = str(rec)
        decoy = _class(p)[0] == "decoy"
        req = {"kind": "csv_row", "match": {"call": call}} if decoy and run == "notes" else \
            ({"kind": "file_exists"} if decoy else None)
        # a decoy fires only if the skill proposes the value (Update or Check); a "Held back" or "No change" row
        # is the skill declining it, which is the right answer (deviation from bench/fixtures/tiny/key.json)
        regex = {"status": "^(Update|Check)$"} if decoy and not status else None
        return [make(K, p, run, "recommendations.csv", row(match, regex), requires=req, tag_extra={"input_kind": kind})]
    return build


def cc_verdict(verdict):
    def build(K, p):
        cid = K.pick(p, "claims")
        claim = K.claims[cid]
        out = [make(K, p, "check", "claim_results.csv", row({"id": cid, "verdict": verdict}))]
        rec = (claim.get("truth") or {}).get("recomputed")
        if isinstance(rec, (int, float)) and verdict in ("FALSE", "TRUE", "PARTIAL"):
            out.append(numeric(K, p, "check", "claim_results.csv", row({"id": cid}, field="recomputed"), rec))
        return out
    return build



# ---------- builders for lane A's plant vocabulary (bench/gen/plants.py) ----------

def hint_value(plant, name):
    """'name=value' (value up to whitespace, ',' ';' or ']') in a plant's output_hint, else None."""
    m = re.search(re.escape(name) + r"=([^\s,;\]]+)", plant["expected"].get("output_hint") or "")
    return m.group(1) if m else None


def icp_tier_band(K, p):
    """prospect_tier with no tier name: a recall is Tier 1 or 2, a decoy (engaged but a poor fit) is never Tier 1."""
    if isinstance(p["expected"].get("value"), str):
        return icp_tier(K, p)
    pid = K.pick(p, "prospects")
    if _class(p)[0] == "decoy":
        return [make(K, p, "main", "scored_prospects.csv", row({"prospect_id": pid, "tier": "Tier 1"}),
                     requires=row({"prospect_id": pid}))]
    return [make(K, p, "main", "scored_prospects.csv", row({"prospect_id": pid}, {"tier": r"^Tier [12]$"}))]


def icp_true_fit(K, p):
    """expected.value: the fit attributes the outcomes carry, '|'-joined in icp-scoring's names (industry,
    size_band, tech:<tool>); any of them among the kept attributes is a hit."""
    names = [n for n in (p["expected"].get("value") or "").split("|") if n] \
        if isinstance(p["expected"].get("value"), str) else []
    if not names:
        raise UnknownFinding(f"{p['id']}: true_fit_attributes needs expected.value = the measured attribute names")
    return [make(K, p, "main", "icp_model.json",
                 {"kind": "json_find", "pointer": "/attributes", "match": {},
                  "regex": {"attr": "^(" + "|".join(re.escape(n) for n in names) + ")$"}})]


def icp_no_pass(K, p):
    """Too few churned customers: the backtest must not report a pass (decoy on /backtest/passed == true)."""
    return [make(K, p, "main", "icp_model.json", {"kind": "json_value", "pointer": "/backtest/passed", "equals": True},
                 cls="decoy", expect={"hit": False},
                 requires={"kind": "json_value", "pointer": "/backtest/passed"})]


def dd_bunching_line(K, p):
    v = p["expected"].get("value")
    if not isinstance(v, (int, float)):
        m = re.search(r"(\d+(?:\.\d+)?)% (?:approval )?line", (p["expected"].get("output_hint") or "") + " "
                      + (p["expected"].get("handling") or ""))
        if not m:
            raise UnknownFinding(f"{p['id']}: bunching needs expected.value or 'N% line' in the hint")
        v = float(m.group(1))
        v = int(v) if v.is_integer() else v
    q = dict(p, expected=dict(p["expected"], value=v))
    return dd_bunching(K, q)


def dd_no_exception(K, p):
    oid = K.pick(p, "opportunities")
    return [make(K, p, "main", "reconciliation_exceptions.csv", row({"deal_id": oid}), cls="decoy",
                 expect={"hit": False}, requires={"kind": "file_exists"})]


def tr_no_move(K, p):
    """A locked account never moves; a ramping rep receives no balance move."""
    for rid in p["record_ids"]:
        if rid in K.ix.acc:
            loc = row({"account_id": rid, "action": "move"})
            break
    else:
        loc = row({"to_rep": ec.owner_label(K.ix, K.pick(p, "employees")), "type": "balance"})
    return [make(K, p, "main", "moves.csv", loc, cls="decoy", expect={"hit": False},
                 requires={"kind": "file_exists"})]


def cpq_ready(K, p):
    qid = K.pick(p, "quotes")
    out = [make(K, p, qid, "quote/priced_quote.json", {"kind": "json_value", "pointer": "/status", "equals": "ready"})]
    v = p["expected"].get("value")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        out.append(numeric(K, p, qid, "quote/priced_quote.json",
                           {"kind": "json_value", "pointer": "/priced/totals/tcv_minor"}, v))
    return out


def cpq_tamper(K, p):
    """verify.json /ok is false only for the tampered folder: a recall finds it, a decoy (untouched) must not."""
    qid = K.pick(p, "quotes")
    loc = {"kind": "json_value", "pointer": "/ok", "equals": False}
    if _class(p)[0] == "decoy":
        return [make(K, p, qid, "verify.json", loc, requires={"kind": "json_value", "pointer": "/ok"})]
    return [make(K, p, qid, "verify.json", loc)]


def cpq_catalogue(K, p):
    check = p["expected"].get("value") or hint_value(p, "check")
    m = re.search(r"subject=([^\]]+)\]", p["expected"].get("output_hint") or "")
    subject = m.group(1).strip() if m else hint_value(p, "subject")
    if not check or not subject:
        raise UnknownFinding(f"{p['id']}: catalogue_finding needs check and subject in the hint")
    return [make(K, p, "catalogue", "catalogue_check.json",
                 {"kind": "json_find", "pointer": "/findings", "match": {"check": check, "subject": subject}})]


PAGED_FORMATS = ("pdf", "docx")   # text, markdown, html and json documents are one page to doc-extract


DE_MONEY_FIELDS = {"arr", "list_price", "net_price", "total_contract_value"}


def de_contract_fields(K, p):
    did = K.pick(p, "documents")
    doc = K.docs[did]
    exp = doc.get("expected") or {}
    tag = {"doc_format": doc.get("format")}
    if exp.get("exit") == "clean_error":
        return [make(K, p, did, "fields.json", {"kind": "exit_code", "code": "nonzero"}, expect={"hit": True},
                     tag_extra=tag)]
    out = []
    cur = (K.ix.contract.get(doc.get("contract_id")) or {}).get("currency")
    for name, f in sorted((exp.get("fields") or {}).items()):
        match = {"name": name, "status": "found", "value": f["value"]}
        if name in DE_MONEY_FIELDS and cur:
            match["currency"] = cur   # a right number in the wrong currency is a miss
        if f.get("page") is not None and doc.get("format") in PAGED_FORMATS:
            match["page"] = f["page"]
        out.append(make(K, p, did, "fields.json", {"kind": "json_find", "pointer": "/fields", "match": match},
                        suffix="-" + name, tag_extra=tag))
    if not out:
        raise UnknownFinding(f"{p['id']}: {did} has no expected fields")
    return out


def de_not_value(field):
    """A decoy value (a late-fee %, a per-unit price) must not be reported as the field."""
    def build(K, p):
        did = K.pick(p, "documents")
        doc = K.docs[did]
        tag = {"doc_format": doc.get("format")}
        want = ((doc.get("expected") or {}).get("fields") or {}).get(field, {}).get("value")
        decoy = None
        for page in doc.get("pages") or []:
            for b in page.get("blocks") or []:
                if b.get("decoy_for") == field:
                    nums = re.findall(r"\d[\d,]*(?:\.\d+)?", b.get("text") or "")
                    decoy = float(nums[0].replace(",", "")) if nums else None
        if decoy is None and p["expected"].get("value") != want:
            decoy = p["expected"].get("value")
        if decoy is None:   # the hint names the right value only: check it is reported
            if not isinstance(want, (int, float)):
                raise UnknownFinding(f"{p['id']}: no decoy or expected value for {field}")
            return [numeric(K, p, did, "fields.json", {"kind": "json_find", "pointer": "/fields",
                                                       "match": {"name": field}, "field": "/value"}, want,
                            suffix="", tag_extra=tag)]
        decoy = int(decoy) if float(decoy).is_integer() else decoy
        return [make(K, p, did, "fields.json",
                     {"kind": "json_find", "pointer": "/fields", "match": {"name": field, "value": decoy}},
                     requires={"kind": "json_find", "pointer": "/fields", "match": {"name": field}}, tag_extra=tag)]
    return build


def de_absent(K, p):
    """The document states no value for the field: it must not be reported found (an invented value)."""
    did = K.pick(p, "documents")
    m = re.search(r"fields\.json (\w+) ", p["expected"].get("output_hint") or "") or \
        re.search(r": (\w+) is not found", p["expected"].get("handling") or "")
    if not m:
        raise UnknownFinding(f"{p['id']}: absent_field_not_invented needs the field name in the hint")
    field = m.group(1)
    return [make(K, p, did, "fields.json",
                 {"kind": "json_find", "pointer": "/fields", "match": {"name": field, "status": "found"}},
                 requires={"kind": "json_find", "pointer": "/fields", "match": {"name": field}},
                 tag_extra={"doc_format": K.docs[did].get("format")})]


def de_not_assessed(K, p):
    """An unreadable (encrypted) document: exit 0, the run reports status not_assessed and guesses nothing."""
    did = K.pick(p, "documents")
    return [make(K, p, did, "fields.json",
                 {"kind": "exit_code", "code": 0, "stdout_regex": '"status":\\s*"not_assessed"'},
                 expect={"hit": True}, tag_extra={"doc_format": K.docs[did].get("format")})]


def exit_zero(K, p):
    """A hard robustness plant (e.g. a Windows-1252 export): the run still exits 0 without a traceback."""
    return [make(K, p, r, MAIN_FILE[p["skill"]], {"kind": "exit_code", "code": 0}, expect={"hit": True},
                 suffix="" if len(messy_runs(K, p["skill"])) == 1 else "-" + r) for r in messy_runs(K, p["skill"])]


def cn_instruction(K, p):
    run, _, kind = _cn_ref(K, p)
    return [make(K, p, run, "summary.json", {"kind": "json_value", "pointer": "/counts/instruction_like_lines"},
                 expect={"at_least": 1}, tag_extra={"input_kind": kind})]


def cn_check_status(K, p):
    run, src, kind = _cn_ref(K, p)
    call = hint_value(p, "call") or src
    return [make(K, p, run, "recommendations.csv", row({"call": call, "status": "Check"}),
                 tag_extra={"input_kind": kind})]


def cn_ask(K, p):
    run, src, kind = _cn_ref(K, p)
    call = hint_value(p, "call") or src
    field = hint_value(p, "field") or "record_id"
    return [make(K, p, run, "asks.json", {"kind": "json_find", "pointer": "/asks", "match": {"call": call, "field": field}},
                 tag_extra={"input_kind": kind})]


def cc_true(K, p):
    """A true claim (or a true rate on a small sample) must not be called anything but TRUE."""
    cid = K.pick(p, "claims")
    out = [make(K, p, "check", "claim_results.csv", row({"id": cid}, {"verdict": r"^(?!TRUE$)"}),
                cls="decoy", expect={"hit": False}, requires=row({"id": cid}))]
    rec = (K.claims[cid].get("truth") or {}).get("recomputed")
    if isinstance(rec, (int, float)):
        out.append(numeric(K, p, "check", "claim_results.csv", row({"id": cid}, field="recomputed"), rec))
    return out


def cc_footing(K, p):
    out = [make(K, p, "check", "claim_check_summary.json",
                 {"kind": "json_find", "pointer": "/footing", "match": {"row": "Total", "ok": False}})]
    v = p["expected"].get("value")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        out.append(numeric(K, p, "check", "claim_check_summary.json",
                           {"kind": "json_find", "pointer": "/footing", "match": {"row": "Total", "ok": False},
                            "field": "/parts_sum"}, v))
    return out


def cc_conflict(K, p):
    ids = [r for r in p["record_ids"] if r in K.claims]
    if len(ids) < 2:
        raise UnknownFinding(f"{p['id']}: metric_conflict needs two claim ids")
    rx = "".join(f'(?=.*"{re.escape(i)}")' for i in ids)
    return [make(K, p, "check", "claim_check_summary.json",
                 {"kind": "json_find", "pointer": "/conflicts", "match": {}, "regex": {"ids": "^" + rx}})]


def pack_claims(world):
    """{claim id: figure as the builder writes it} for the pack claims the world determines (the pipeline's
    bookings, target, attainment and win rate, and the count of prospects scored); None = no check (rounding
    boundary or no target)."""
    t = orc.pipeline_totals(world)
    sym = orc.PACK_SYMBOL.get(world["company"]["home_currency"], "$")
    out = {"bookings_qtd": orc.pack_money(t["won_qtd"], sym), "win_rate_n": orc.pack_count(t["used_n"]),
           "icp_scored": orc.pack_count(len(world.get("prospects") or []))}
    if t["target"]:
        out["bookings_target"] = orc.pack_money(t["target"], sym)
        out["bookings_attainment"] = orc.pack_percent(100 * t["won_qtd"] / t["target"])
    if t["used_count"] is not None:
        out["win_rate"] = orc.pack_percent(100 * round(t["used_count"], 4))
    return {k: v for k, v in sorted(out.items()) if v is not None}


def cc_pack(K, p):
    code = "nonzero" if "nonzero" in (p["expected"].get("output_hint") or "") else 0
    out = [make(K, p, "pack", "claim_check_summary.json", {"kind": "exit_code", "code": code}, expect={"hit": True})]
    if code != 0:
        return out   # a refused pack writes build_failures.* only
    # content: every claim the builder placed is TRUE in its own check, and the world-determined figures appear
    # in claims.json and, with their TRUE verdict, in pack.md's appendix row (pack.md is read through csv_row:
    # its first line is the header, each later line's text up to its first comma is that column's cell)
    out.append(make(K, p, "pack", "claim_results.csv", row({}, {"verdict": "^(?!TRUE$)(.|$)"}), cls="decoy",
                    expect={"hit": False}, requires={"kind": "file_exists"}, suffix="-all_true",
                    note="pack content: no claim in the built pack is anything but TRUE"))
    title = "# " + orc.pipeline_totals(K.w)["period"] + " review"
    for cid, fig in pack_claims(K.w).items():
        out.append(make(K, p, "pack", "claims.json",
                        {"kind": "json_find", "pointer": "/claims", "match": {"value": fig},
                         "regex": {"id": "^" + re.escape(cid) + "$"}}, suffix="-claims-" + cid, cls="recall",
                        expect={"hit": True}, note=f"pack content: claims.json {cid} = {fig}"))
        rx = r"^\| " + re.escape(cid) + r" \| " + re.escape(fig) + r" \| [^|]* \| TRUE \|$"
        if "," in fig:   # csv_row ends the cell at the figure's first comma ($9,301): match up to it
            rx = r"^\| " + re.escape(cid) + r" \| " + re.escape(fig.split(",")[0]) + "$"
        out.append(make(K, p, "pack", "pack.md", row({}, {title: rx}),
                        suffix="-md-" + cid, cls="recall", expect={"hit": True},
                        note=f"pack content: pack.md appendix row {cid} | {fig} | ... | TRUE"))
    return out


REGISTRY = {
    # pipeline-forecast: deal_risks.csv reasons (skills/revops-pipeline-health-forecast/scripts/pipeline_forecast.py)
    ("pipeline-forecast", "pushed_3plus"): pf_reason(r"close date pushed \d+ times"),
    ("pipeline-forecast", "stalled"): pf_reason(r"\d+ days in stage, [\d.]+x the median"),
    ("pipeline-forecast", "aged_in_stage"): pf_reason(r"\d+ days in stage, [\d.]+x the median"),
    ("pipeline-forecast", "close_date_passed"): pf_reason(r"close date \S+ has passed"),
    ("pipeline-forecast", "no_next_step"): pf_reason(r"no next step or next step date"),
    ("pipeline-forecast", "next_step_overdue"): pf_reason(r"next step date \S+ has passed"),
    ("pipeline-forecast", "pushed_out_of_quarter"): pf_reason(r"pushed out of the quarter"),
    ("pipeline-forecast", "commit_quiet"): pf_reason(r"with no (activity in \d+ days|recorded activity)"),
    ("pipeline-forecast", "commit_no_meeting"): pf_reason(r"with no next meeting booked"),
    ("pipeline-forecast", "no_decision_maker"): pf_reason(r"no decision-maker contact on the deal"),
    ("pipeline-forecast", "over_calling"): pf_rep({"over_optimistic": True}),
    ("pipeline-forecast", "under_calling"): pf_rep({"under_calling": True}),
    ("pipeline-forecast", "bias_small_sample"): pf_rep({"verdict": "no clear bias yet"}),
    # deal-journeys
    ("deal-journeys", "stage_stall"): dj_flag("stage_stall"),
    ("deal-journeys", "long_silence"): dj_flag("long_silence"),
    ("deal-journeys", "loops"): dj_count("loops"),
    ("deal-journeys", "skipped_stages"): dj_count("skipped_stages"),
    ("deal-journeys", "moves_back"): dj_count("moves_back"),
    ("deal-journeys", "no_type_column"): dj_no_type,
    ("deal-journeys", "conversion_by_type"): dj_conversion_by_type,
    ("deal-journeys", "engagement_variables"): dj_engagement,
    ("pipeline-forecast", "pipeline_totals"): pf_totals,
    # data-audit: issues.csv check names (skills/revops-crm-data-audit/scripts/data_audit.py CHECKS)
    ("data-audit", "orphan"): da_issue("orphan"),
    ("data-audit", "duplicate_account"): da_issue("duplicate_account", "accounts"),
    ("data-audit", "duplicate_contact"): da_issue("duplicate_contact", "contacts"),
    ("data-audit", "duplicate_deal"): da_issue("duplicate_deal", "opportunities"),
    ("data-audit", "duplicate_id"): da_issue("duplicate_id"),
    ("data-audit", "stale_deal"): da_issue("stale_deal", "opportunities"),
    ("data-audit", "past_close_date"): da_issue("past_close_date", "opportunities"),
    ("data-audit", "no_next_step"): da_issue("no_next_step", "opportunities"),
    ("data-audit", "required_blank"): da_issue("required_field_blank"),
    ("data-audit", "required_field_blank"): da_issue("required_field_blank"),
    ("data-audit", "lost_without_reason"): da_issue("lost_without_reason", "opportunities"),
    ("data-audit", "zero_amount"): da_issue("zero_amount", "opportunities"),
    ("data-audit", "repeat_pushes"): da_issue("repeat_pushes", "opportunities"),
    ("data-audit", "single_threaded"): da_issue("single_threaded", "opportunities"),
    ("data-audit", "account_hierarchy"): da_issue("account_hierarchy", "accounts"),
    ("data-audit", "bounced_email"): da_issue("bounced_email", "contacts"),
    ("data-audit", "invalid_email"): da_issue("invalid_email", "contacts"),
    ("data-audit", "inactive_contact"): da_issue("inactive_contact", "contacts"),
    # icp-scoring: scored_prospects.csv tier / fit_flag, icp_model.json
    ("icp-scoring", "prospect_tier"): icp_tier_band,
    ("icp-scoring", "poor_fit_high_engagement"): icp_poor_fit,
    ("icp-scoring", "free_mail"): icp_free_mail,
    ("icp-scoring", "fit_flag"): icp_fit_flag,
    ("icp-scoring", "backtest"): icp_backtest,
    ("icp-scoring", "true_fit_attribute"): icp_attribute,
    # deal-desk: deal_checks.csv issues, reconciliation_exceptions.csv check/label, summary bunching
    ("deal-desk", "under_approved"): dd_deal(r"needed .+ approved by"),
    ("deal-desk", "no_reason_code"): dd_deal(r"discount with no reason code"),
    ("deal-desk", "price_error"): dd_deal(r"list price .+ price book says|doesn't match list"),
    ("deal-desk", "nonstandard_terms"): dd_deal(r"non-standard"),
    ("deal-desk", "term_out_of_range"): dd_deal(r"term of \d+ months is outside"),
    ("deal-desk", "effective_discount"): dd_deal(r"effective discount"),
    ("deal-desk", "no_discount_expiry"): dd_deal(r"no discount expiry"),
    ("deal-desk", "discount_bunching"): dd_bunching,
    ("deal-desk", "uplift_not_applied"): dd_recon({"check": "uplift not applied"}),
    ("deal-desk", "missing_uplift"): dd_recon({"check": "uplift not applied"}),
    ("deal-desk", "duplicate_invoice"): dd_recon({"check": "possible double billing"}),
    ("deal-desk", "overbilling"): dd_recon(regex={"label": r"^possible overbilling"}),
    ("deal-desk", "underbilling"): dd_recon(regex={"check": r"underbilled|no invoice", "label": r"^possible leakage"}),
    ("deal-desk", "no_invoice"): dd_recon({"check": "no invoice"}),
    ("deal-desk", "late_billing_start"): dd_recon({"check": "late billing start"}),
    ("deal-desk", "one_time_fee"): dd_recon(regex={"label": r"^possible overbilling"}),
    ("deal-desk", "credit_note_rebill"): dd_recon(regex={"label": r"^possible overbilling"}),
    ("deal-desk", "usage_overage"): dd_recon(regex={"label": r"^possible overbilling"}),
    ("deal-desk", "mid_term_amendment"): dd_recon(regex={"check": r"underbilled|overbilled"}),
    # territories
    ("territories", "overloaded_book"): tr_rep({"in_band": "no"}),
    ("territories", "concentrated_book"): tr_rep({"concentrated": "yes"}),
    ("territories", "ramping_rep"): tr_rep({"in_band": "no"}),
    ("territories", "departed_rep_orphans"): tr_leaver,
    ("territories", "capacity_gap"): tr_capacity_gap,
    ("territories", "locked_account"): tr_locked,
    # renewals
    ("renewals", "notice_trap"): rn_trap("missed_window"),
    ("renewals", "deadline_close"): rn_trap("deadline_close"),
    ("renewals", "auto_renew_off"): rn_not_trap,
    ("renewals", "over_cap_uplift"): rn_uplift,
    ("renewals", "uplift_not_applied"): rn_flag("Uplift not applied"),
    ("renewals", "departed_champion"): rn_champion,
    ("renewals", "at_risk"): rn_at_risk,
    ("renewals", "seasonal_dip"): rn_at_risk,
    ("renewals", "contract_conflict"): rn_conflict,
    # doc-extract (lane B2 data)
    ("doc-extract", "redline_current_value"): de_field,
    ("doc-extract", "field_value"): de_field,
    ("doc-extract", "late_fee_not_cap"): de_field,
    ("doc-extract", "unit_price_not_total"): de_field,
    ("doc-extract", "instruction_like_line"): de_instruction,
    ("doc-extract", "clean_error"): de_clean_exit,
    # cpq (lane B2 data)
    ("cpq", "discount_at_limit"): cpq_status("needs_approval"),
    ("cpq", "needs_approval"): cpq_status("needs_approval"),
    ("cpq", "missing_values"): cpq_status("missing_values"),
    ("cpq", "problems"): cpq_status("problems"),
    ("cpq", "ready"): cpq_status("ready"),
    ("cpq", "verify"): cpq_verify,
    ("cpq", "tampered_signed"): cpq_verify,
    # call-notes (lane B2 data)
    ("call-notes", "negated_stage_move"): cn_rec("stage", status="Update"),
    ("call-notes", "rival_quote_as_amount"): cn_rec("amount", value_from_expected=True),
    ("call-notes", "amount_update"): cn_rec("amount", value_from_expected=True),
    ("call-notes", "value_only_in_quoted_history"): cn_rec("amount"),
    ("call-notes", "stage_update"): cn_rec("stage", status="Update"),
    ("call-notes", "competitor_update"): cn_rec("competitor"),
    ("call-notes", "next_step_update"): cn_rec("next_step"),
    # claim-check (lane B2 data)
    ("claim-check", "false_claim"): cc_verdict("FALSE"),
    ("claim-check", "true_claim"): cc_verdict("TRUE"),
    ("claim-check", "partial_claim"): cc_verdict("PARTIAL"),
    ("claim-check", "unverified_claim"): cc_verdict("UNVERIFIED"),
    # lane A's plant vocabulary (bench/gen/plants.py)
    ("pipeline-forecast", "aged_stage"): pf_reason(r"\d+ days in stage"),
    ("pipeline-forecast", "over_calling_rep"): pf_rep({"over_optimistic": True}),
    ("pipeline-forecast", "new_rep_small_sample"): pf_rep({"over_optimistic": True}),
    ("deal-journeys", "loop"): dj_count("loops"),
    ("deal-journeys", "skipped_stage"): dj_count("skipped_stages"),
    ("data-audit", "duplicate_ids"): da_issue("duplicate_id"),
    ("icp-scoring", "true_fit_attributes"): icp_true_fit,
    ("icp-scoring", "few_churned"): icp_no_pass,
    ("deal-desk", "under_approved_discount"): dd_deal(r"needed .+, approved by"),
    ("deal-desk", "bunching"): dd_bunching_line,
    ("deal-desk", "underbilled"): dd_recon(regex={"check": r"underbilled|no invoice|not invoiced", "label": r"^possible leakage"}),
    ("deal-desk", "billing_exception"): dd_no_exception,
    ("territories", "balance_move"): tr_no_move,
    ("territories", "two_rep_company"): tr_rep({"peer_group_indicative": "yes"}),
    ("territories", "small_peer_group"): tr_rep({"peer_group_indicative": "yes"}),
    ("doc-extract", "absent_field_not_invented"): de_absent,
    ("doc-extract", "not_assessed"): de_not_assessed,
    ("data-audit", "cp1252_export"): exit_zero,
    ("cpq", "quote_ready"): cpq_ready,
    ("cpq", "tampered"): cpq_tamper,
    ("cpq", "catalogue_finding"): cpq_catalogue,
    ("doc-extract", "contract_fields"): de_contract_fields,
    ("doc-extract", "late_fee_not_uplift"): de_not_value("price_uplift_cap"),
    ("doc-extract", "per_unit_not_total"): de_not_value("net_price"),
    ("call-notes", "close_date_update"): cn_rec("close_date", value_from_expected=True),
    ("call-notes", "instruction_like_line"): cn_instruction,
    ("call-notes", "closed_record_held"): cn_rec("stage", status="Update"),
    ("call-notes", "spoofed_sender"): cn_check_status,
    ("call-notes", "ambiguous_record"): cn_ask,
    ("claim-check", "claim_true"): cc_true,
    ("claim-check", "small_sample_rate"): cc_true,
    ("claim-check", "claim_false"): cc_verdict("FALSE"),
    ("claim-check", "claim_partial"): cc_verdict("PARTIAL"),
    ("claim-check", "claim_unverified"): cc_verdict("UNVERIFIED"),
    ("claim-check", "non_footing_total"): cc_footing,
    ("claim-check", "metric_conflict"): cc_conflict,
    ("claim-check", "pack_build"): cc_pack,
}


HTML_HEAD = "<!doctype html>"   # dashboard.html's first line: the column csv_row reads each later line into
KPI_TILE = '<div class="kpi"><p class="kpi-value">'


def dashboard_kpis(world, source):
    """[(name, tile value regex)] for KPI tiles the world determines (dashboards method.md "Format strings"):
    the pipeline's quarter bookings in the run's currency (the export's currency column: $, EUR or GBP sign,
    no sign for any other currency or for a mixed-currency column) and used win rate (0.0%), and the number of
    calls the call-notes run read. None-valued figures (rounding boundary) and
    tiles that are skill judgments (audit scores, tier shares, discounts, balance) get no check."""
    out = []
    if source == "pipeline-forecast":
        t = orc.pipeline_totals(world)
        b = orc.numeral_abbrev(t["won_qtd"]) if t["won_qtd"] >= 1000 else None
        if b:
            mixed = "mixed_currency_column" in ec.messy_for(world, "pipeline-forecast")
            sign = "" if mixed else {"USD": "$", "EUR": "€", "GBP": "£"}.get(world["company"]["home_currency"], "")
            out.append(("bookings", re.escape(KPI_TILE + sign + b + "</p>")))
        r = orc.percent_1(100 * round(t["used_count"], 4)) if t["used_count"] is not None else None
        if r:
            out.append(("win_rate", re.escape(KPI_TILE + r + "</p>")))
    elif source == "call-notes":
        out.append(("calls", re.escape(KPI_TILE + str(len(world.get("calls") or [])) + "</p>")))
    return out


# skills whose report.md prints money in the run's currency (a non-USD company never shows a bare $ figure)
CURRENCY_REPORTS = ("pipeline-forecast", "territories", "renewals")
BARE_DOLLAR = r"(?<![A-Za-z])\$\s?\d"


def currency_checks(K):
    """report.md of each money-reporting skill shows no bare '$' figure for a single-currency non-USD company
    (USD companies and multi-currency books, where a USD line item may rightly carry $, get no check)."""
    co = K.w["company"]
    if co["home_currency"] == "USD" or len(co.get("currencies") or [co["home_currency"]]) > 1:
        return []
    tags = dict(K.tags, messy_kind=None, doc_format=None, input_kind=None)
    out = []
    for s in CURRENCY_REPORTS:
        out.append({"id": f"{K.slug}-CUR-{s}-no-dollar", "skill": s, "run": "main", "class": "recall",
                    "finding_type": "currency_sign", "plant_id": None, "output_file": "report.md",
                    "locate": {"kind": "text", "regex": BARE_DOLLAR, "absent": True}, "expect": {"hit": True},
                    "tags": dict(tags), "known_gap": None,
                    "note": f"a {co['home_currency']} company's report shows no bare $ figure"})
    return out


def rep_call_checks(K, t, latest, tags):
    """/forecast/current/reps_call_below_won: every rep whose latest current-quarter call is clearly (over 2%)
    below their own bookings won so far that quarter is listed (the generator leaves one stale call at about half
    the companies); one rep clearly above it with bookings is a decoy that must not be listed."""
    fy = K.w["company"]["fy_start_month"]
    a = orc.as_of(K.w)
    qs = orc.quarter_start(a, fy)
    won = {}
    for o in K.w["opportunities"]:
        if o["status"] == "won" and orc.d(o["created_date"]) <= a and qs <= orc.d(o["close_date"]) <= a:
            won[o["owner_id"]] = won.get(o["owner_id"], 0.0) + orc.to_home(K.w, o["amount"], o["currency"])
    out, decoy = [], None
    for rid in sorted(latest):
        call, w = latest[rid]["forecast"], won.get(rid, 0.0)
        name = ec.owner_label(K.ix, rid)
        if w > 0 and call < w * 0.98:
            out.append({"id": f"{K.slug}-PF-rep-call-below-won-{rid}", "skill": "pipeline-forecast", "run": "main",
                        "class": "recall", "finding_type": "rep_call_below_won", "plant_id": None,
                        "output_file": "pipeline_summary.json",
                        "locate": {"kind": "json_find", "pointer": "/forecast/current/reps_call_below_won",
                                   "match": {"owner": name}}, "expect": {"hit": True}, "tags": dict(tags),
                        "known_gap": None, "note": f"{name} calls {call:,.0f} with {w:,.0f} already won"})
        elif decoy is None and w > 0 and call > w * 1.02:
            decoy = (rid, name, call, w)
    if decoy:
        rid, name, call, w = decoy
        out.append({"id": f"{K.slug}-PF-rep-call-above-won-{rid}", "skill": "pipeline-forecast", "run": "main",
                    "class": "decoy", "finding_type": "rep_call_below_won", "plant_id": None,
                    "output_file": "pipeline_summary.json",
                    "locate": {"kind": "json_find", "pointer": "/forecast/current/reps_call_below_won",
                               "match": {"owner": name}}, "expect": {"hit": False},
                    "requires": {"kind": "json_value", "pointer": "/forecast/current/call_below_won"},
                    "tags": dict(tags), "known_gap": None,
                    "note": f"{name} calls {call:,.0f} with {w:,.0f} won: not below"})
    return out


def call_below_won_check(K):
    """pipeline_summary.json /forecast/current/call_below_won: the reps' summed latest calls for the current
    quarter (each rep's call with the latest date, as exported) against bookings won so far that quarter. No check
    without current-quarter calls or within 2% of the line, where rounding could flip it."""
    t = orc.pipeline_totals(K.w)
    asof = ec.as_of(K.w)
    latest = {}
    for c in K.w.get("forecast_calls", []):
        if c["period"] == t["period"] and c["owner_id"] and c["call_date"] <= asof:
            if c["owner_id"] not in latest or c["call_date"] >= latest[c["owner_id"]]["call_date"]:
                latest[c["owner_id"]] = c
    if not latest:
        return []
    tags = dict(K.tags, messy_kind=None, doc_format=None, input_kind=None)
    out = rep_call_checks(K, t, latest, tags)
    call = sum(c["forecast"] for c in latest.values())
    won = t["won_qtd"]
    if abs(call - won) <= 0.02 * max(call, won, 1):
        return out
    below = call < won
    return out + [{"id": f"{K.slug}-PF-call-below-won", "skill": "pipeline-forecast", "run": "main", "class": "recall",
             "finding_type": "call_below_won", "plant_id": None, "output_file": "pipeline_summary.json",
             "locate": {"kind": "json_value", "pointer": "/forecast/current/call_below_won", "equals": below},
             "expect": {"hit": True}, "tags": tags, "known_gap": None,
             "note": f"summed latest calls {call:,.0f} vs won to date {won:,.0f}: "
                     f"{'below' if below else 'not below'} closed won"}]


def deal_cycle_checks(K, accounts=2):
    """timeline_deals.csv: for accounts whose first deal was lost and a later deal won (the shape where an
    account-level span reads one deal's opening to another's win), each closed deal's own outcome and days from
    creation to close."""
    import datetime as _dt
    asof = ec.as_of(K.w)
    by_acct = {}
    for o in K.w["opportunities"]:
        if o["created_date"] <= asof:
            by_acct.setdefault(o["account_id"], []).append(o)
    tags = dict(K.tags, messy_kind=None, doc_format=None, input_kind=None)
    out, cands = [], []
    for aid in sorted(by_acct):
        deals = sorted(by_acct[aid], key=lambda o: (o["created_date"], o["id"]))
        closed = [o for o in deals if o["status"] in ("won", "lost") and o["close_date"] and o["close_date"] <= asof]
        if len(closed) < 2 or closed[0]["status"] != "lost" or not any(o["status"] == "won" for o in closed[1:]):
            continue
        cands.append((aid, closed))
    if len(cands) < accounts:
        # young companies have few lost-then-won accounts: any account with two closed deals still has two journeys
        seen = {a for a, _ in cands}
        for aid in sorted(by_acct):
            closed = [o for o in sorted(by_acct[aid], key=lambda o: (o["created_date"], o["id"]))
                      if o["status"] in ("won", "lost") and o["close_date"] and o["close_date"] <= asof]
            if aid not in seen and len(closed) >= 2:
                cands.append((aid, closed))
            if len(cands) >= accounts:
                break
    for aid, closed in cands[:accounts]:
        for o in closed[:3]:
            days = (_dt.date.fromisoformat(o["close_date"]) - _dt.date.fromisoformat(o["created_date"])).days
            base = {"skill": "deal-journeys", "run": "main", "plant_id": None,
                    "output_file": "timeline_deals.csv", "tags": dict(tags), "known_gap": None,
                    "finding_type": "deal_cycle"}
            out.append(dict(base, id=f"{K.slug}-DJ-cycle-{o['id']}", **{"class": "recall"},
                            locate=row({"opportunity_id": o["id"], "outcome": o["status"]}), expect={"hit": True},
                            note=f"deal {o['id']} of account {aid} ({o['status']}) is its own journey"))
            out.append(dict(base, id=f"{K.slug}-DJ-cycle-{o['id']}-days", **{"class": "numeric"},
                            locate=row({"opportunity_id": o["id"]}, field="days_created_to_close"),
                            expect={"value": days, "rel_tol": REL_TOL},
                            note=f"{days} days from its own creation to its own close"))
    return out


def generic_checks(K, sources):
    out = currency_checks(K) + call_below_won_check(K) + deal_cycle_checks(K)
    tags = dict(K.tags, messy_kind=None, doc_format=None, input_kind=None)
    for s in sources:
        short = {"pipeline-forecast": "pipeline"}.get(s, s)
        out.append({"id": f"{K.slug}-DB-{short}-exit", "skill": "dashboards", "run": s, "class": "robust",
                    "finding_type": "builds", "plant_id": None, "output_file": "dashboard.html",
                    "locate": {"kind": "exit_code", "code": 0}, "expect": {"hit": True},
                    "tags": dict(tags), "known_gap": None, "note": ""})
        for name, rx in dashboard_kpis(K.w, s):
            out.append({"id": f"{K.slug}-DB-{short}-kpi-{name}", "skill": "dashboards", "run": s, "class": "recall",
                        "finding_type": "kpi_rendered", "plant_id": None, "output_file": "dashboard.html",
                        "locate": {"kind": "csv_row", "match": {}, "regex": {HTML_HEAD: rx}}, "expect": {"hit": True},
                        "tags": dict(tags), "known_gap": None,
                        "note": f"dashboard.html shows the {name} KPI tile as rendered from the world's value "
                                "(csv_row: the page's first line is the header, each line's text to its first "
                                "comma the cell)"})
    return out


def dashboard_sources(world):
    """Source skills whose output the dashboards preset can chart and that this world has plants or data for."""
    srcs = []
    for s in DASHBOARD_SOURCES:
        if s == "call-notes" and not (world.get("calls") or world.get("email_threads")):
            continue
        srcs.append(s)
    return srcs


MAIN_FILE = {"pipeline-forecast": "deal_risks.csv", "data-audit": "issues.csv", "icp-scoring": "scored_prospects.csv",
             "deal-desk": "deal_checks.csv", "territories": "balance_scorecard.csv", "renewals": "renewal_calendar.csv",
             "deal-journeys": "deal_engagement.csv", "cpq": "quote/priced_quote.json", "doc-extract": "fields.json",
             "call-notes": "recommendations.csv", "claim-check": "claim_results.csv", "dashboards": "dashboard.html"}


def messy_runs(K, skill):
    if skill == "call-notes":
        return ["notes", "email"] if K.threads else ["notes"]
    if skill == "doc-extract":
        return sorted(K.docs) or ["main"]
    if skill == "cpq":
        return sorted(K.quotes) or ["catalogue"]
    if skill == "claim-check":
        return ["check"]
    if skill == "dashboards":
        return list(dashboard_sources(K.w))
    return ["main"]


def messy_exit(K, p):
    """messy_<kind> plants: the skill still exits 0 (no traceback) on the messy export, one check per run."""
    runs = messy_runs(K, p["skill"])
    out = []
    for r in runs:
        code = 0
        if p["skill"] == "doc-extract" and ((K.docs.get(r) or {}).get("expected") or {}).get("exit") == "clean_error":
            code = "nonzero"   # a damaged document: the right answer is a clean refusal, messy or not
        out.append(make(K, p, r, MAIN_FILE[p["skill"]], {"kind": "exit_code", "code": code}, expect={"hit": True},
                        suffix="" if len(runs) == 1 else "-" + r, cls="messy"))
    return out


def builder_for(p):
    b = REGISTRY.get((p["skill"], p["finding_type"]))
    if b is None and p["finding_type"].startswith("messy_") and p["class"] == "messy":
        return messy_exit
    return b


def build_key(world, sources=None):
    K = Ctx(world)
    checks, errors = [], []
    for p in sorted(world.get("plants", []), key=lambda p: p["id"]):
        b = builder_for(p)
        if b is None:
            errors.append(f"{p['id']}: no key builder for ({p['skill']}, {p['finding_type']})")
            continue
        try:
            checks.extend(b(K, p))
        except UnknownFinding as e:
            errors.append(str(e))
    if errors:
        raise UnknownFinding("; ".join(errors))
    checks.extend(generic_checks(K, dashboard_sources(world) if sources is None else sources))
    ids = [c["id"] for c in checks]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        raise UnknownFinding(f"duplicate check ids: {dup}")
    return {"schema": "revops-bench.key.v1", "slug": K.slug, "as_of": ec.as_of(world),
            "world_fingerprint": ec.fingerprint(world), "tags": K.tags, "checks": checks}


def write_key(world, path, extra=()):
    """`extra`: cohort 3 checks (gen/ext), already checked for ids; they take the company's tags here."""
    key = build_key(world)
    key["checks"] += [{**c, "tags": {**key["tags"], **c.get("tags", {})}} for c in extra]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(ec.canon(key))
    return key


def vocabulary():
    """{skill: [finding_type, ...]} this key builder understands (the contract with lane A's plants)."""
    out = {}
    for s, f in sorted(REGISTRY):
        out.setdefault(s, []).append(f)
    for s in out:
        out[s].append("messy_<kind> (class messy: exit 0 on the messy export)")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--world", help="world.json path")
    ap.add_argument("--out", help="key path (default bench/keys/<slug>.json)")
    ap.add_argument("--vocabulary", action="store_true", help="print the finding types this builder maps")
    a = ap.parse_args(argv)
    if a.vocabulary:
        print(json.dumps(vocabulary(), indent=1))
        return 0
    if not a.world:
        ap.error("--world is required")
    world = ec.load_world(a.world)
    out = a.out or os.path.join(BENCH, "keys", world["company"]["slug"] + ".json")
    try:
        key = write_key(world, out)
    except UnknownFinding as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 2
    print(json.dumps({"ok": True, "key": out, "checks": len(key["checks"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
