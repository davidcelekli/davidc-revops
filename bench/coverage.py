#!/usr/bin/env python3
"""Coverage matrix of the bench answer keys (DESIGN section 5) and the minimums they must meet.

Reads bench/keys/<slug>.json (what the harness grades), bench/roster.json (company slice tags) and, when
present, bench/worlds/<slug>/world.json (which messy kinds each skill's inputs carry). Rows are skill x
finding type; columns are the slices motion, era, model, size band, CRM style, currency, plus the skill-specific
slices doc format (doc-extract), input kind (call-notes), cpq status and claim verdict (claim-check).

Counting unit: a plant (key check plant_id; a check without one counts by its own id), counted once per
company even when several checks grade it. A finding type's count uses its non-decoy plants; a finding type
that only ever appears as a decoy counts its decoys.

Minimums (DESIGN section 5):
  skill x finding type: >= 8 plants across >= 6 companies; >= 3 per motion and per era value
  decoys: >= 1 per 2 plants per skill; >= 2 per company per skill (companies with plants of that skill)
  skill x messy kind it can meet: >= 3; hard cases: >= 6 per skill
  doc-extract x format (pdf docx html md txt firecrawl): >= 6 documents from >= 4 companies
  call-notes x input kind (note transcript eml): >= 12 inputs from >= 8 companies
  cpq x status (ready needs_approval missing_values problems): >= 6 quotes
  claim-check x verdict (TRUE FALSE PARTIAL UNVERIFIED) and footing: >= 8 claims; a pack per company, >= 3 refused
  dashboards x source skill: every company
  currency sign: >= 6 single-currency non-USD companies per money-reporting skill (pipeline-forecast,
    territories, renewals); territories decoys in a peer group with a ramping rep: >= 3 companies
Breadth (reported in its own section, from the companies that have a key): every wiki segment page
  (skills/revops-complete-audit/references/wiki/segments) has >= 2 companies; every non-USD currency in the roster is
  sold in by >= 2 companies and is the home currency of >= 1; every fiscal-year start month in use has >= 2;
  every org shape, RevOps maturity level, kind of price list and customer base in use (cohort 3 fields) has >= 2.
Cells an archetype cannot host are lowered or waived in bench/coverage_exemptions.json (with a reason).

Usage: python3 bench/coverage.py [--keys DIR] [--roster FILE] [--worlds DIR] [--exemptions FILE] [--out DIR]
Writes <out>/COVERAGE.md and coverage.json (default bench/reports/coverage). Exit 0 when every cell meets its
minimum, 1 naming each short cell with companies that could host the missing plant, 2 on a usage error.
"""
import argparse
import json
import re
import os
import sys

BENCH = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(BENCH)

MINIMUMS = {
    "ft_plants": 8, "ft_companies": 6, "ft_motion": 3, "ft_era": 3,
    "decoy_ratio": 0.5, "decoys_per_company": 2,
    "messy": 3, "hard": 6,
    "doc_format": 6, "doc_format_companies": 4,
    "input_kind": 12, "input_kind_companies": 8,
    "cpq_status": 6,
    "claim_verdict": 8, "claim_footing": 8, "claim_refused": 3,
    "currency_sign": 6, "peer_has_ramping": 3,
}
MOTIONS = ["plg", "sales_led", "hybrid"]
# company-level checks with their own cell below (only single-currency non-USD companies can host them)
OWN_CELL = ("currency_sign",)
COMPANY_CHECKS = ("currency_sign", "call_below_won", "rep_call_below_won", "deal_cycle")
ERAS = ["legacy", "scale_up", "ai_native"]
OTHER_SLICES = {"model": ["subscription", "usage", "hybrid", "services", "transactional", "hardware_service"],
                "size_band": ["micro", "small", "mid", "large", "mega"], "crm_style": ["SF", "HS", "X"],
                "currency": ["single", "multi"]}
DOC_FORMATS = ["pdf", "docx", "html", "md", "txt", "firecrawl"]
INPUT_KINDS = ["note", "transcript", "eml"]
CPQ_STATUSES = ["ready", "needs_approval", "missing_values", "problems"]
VERDICTS = ["TRUE", "FALSE", "PARTIAL", "UNVERIFIED"]
SKILLS = ["pipeline-forecast", "data-audit", "icp-scoring", "deal-desk", "territories", "renewals", "deal-journeys",
          "cpq", "doc-extract", "call-notes", "claim-check", "dashboards"]
ROSTER_TAG = {"motion": "motion", "era": "era", "model": "model", "size_band": "size_band", "crm_style": "crm_style",
              "currency": "currency_tag", "archetype": "archetype", "messy_kinds": "messy_kinds"}


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- per-check facts

def cpq_status(chk):
    if chk["skill"] != "cpq":
        return None
    loc, req = chk.get("locate") or {}, chk.get("requires") or {}
    hit = (chk.get("expect") or {}).get("hit")
    if loc.get("kind") == "json_value" and loc.get("pointer") == "/status" and hit is True:
        return loc.get("equals")
    if req.get("kind") == "json_value" and req.get("pointer") == "/status":
        return req.get("equals")
    if chk["finding_type"] in CPQ_STATUSES and hit is not False:
        return chk["finding_type"]
    return None


def claim_verdict(chk):
    if chk["skill"] != "claim-check":
        return None
    hit = (chk.get("expect") or {}).get("hit")
    for loc, ok in ((chk.get("locate") or {}, hit is True), (chk.get("requires") or {}, True)):
        for mk in ("match", "match_ci"):
            v = (loc.get(mk) or {}).get("verdict")
            if isinstance(v, str) and ok:
                return v.strip().upper()
    # a true claim is graded as "the verdict is anything but X" with hit false (bench/gen/keys.py cc_true)
    regex = (chk.get("locate") or {}).get("regex")  # a dict for rows, a plain string for text locators
    neg = regex.get("verdict") if isinstance(regex, dict) else None
    if hit is False and isinstance(neg, str):
        m = re.fullmatch(r"\^\(\?!([A-Z]+)\$\)", neg)
        if m:
            return m.group(1)
    return None


def input_id(chk):
    for loc in (chk.get("locate") or {}, chk.get("requires") or {}):
        v = (loc.get("match") or {}).get("call")
        if isinstance(v, str):
            return v
    return chk["id"]


def claim_id(chk):
    for loc in (chk.get("locate") or {}, chk.get("requires") or {}):
        v = (loc.get("match") or {}).get("id")
        if isinstance(v, str):
            return v
    return chk.get("plant_id") or chk["id"]


def facts(key):
    """Flatten a key into one fact dict per check. Cohort 3's extension checks (gen/ext: runs named x-, and skills
    outside the twelve) have their own minimums in gen/ext/README.md and wiki_coverage.py, so they get no cells here."""
    slug = key["slug"]
    out = []
    for chk in key.get("checks", []):
        if chk["skill"] not in SKILLS or (chk.get("run") or "").startswith("x-"):
            continue
        tags = dict(key.get("tags") or {})
        tags.update({k: v for k, v in (chk.get("tags") or {}).items() if v is not None})
        loc = chk.get("locate") or {}
        f = {"slug": slug, "id": chk["id"], "skill": chk["skill"], "finding_type": chk["finding_type"],
             "class": chk["class"], "hard": bool(chk.get("hard")), "unit": chk.get("plant_id") or chk["id"],
             "decoy": chk["class"] == "decoy", "tags": tags, "run": chk.get("run"),
             "messy_kind": tags.get("messy_kind"),
             "cpq_status": cpq_status(chk), "claim_verdict": claim_verdict(chk),
             "doc_format": tags.get("doc_format") if chk["skill"] == "doc-extract" else None,
             "input_kind": tags.get("input_kind") if chk["skill"] == "call-notes" else None,
             "input_id": input_id(chk) if chk["skill"] == "call-notes" else None,
             "claim_id": claim_id(chk) if chk["skill"] == "claim-check" else None,
             "footing": chk["skill"] == "claim-check" and "foot" in chk["finding_type"].lower(),
             "pack": None}
        is_pack = (chk.get("run") or "").startswith("pack")
        if chk["skill"] == "claim-check" and is_pack and loc.get("kind") == "exit_code":
            f["pack"] = "built" if loc.get("code") == 0 else "refused"
        out.append(f)
    return out


# ---------------------------------------------------------------- exemptions

def load_exemptions(path):
    if not path or not os.path.exists(path):
        return {"cells": [], "hosts": []}
    ex = read_json(path)
    ex.setdefault("cells", [])
    ex.setdefault("hosts", [])
    return ex


def _m(pat, val):
    return pat in (None, "*") or pat == val


def cell_minimum(ex, rule, skill, ftype, slice_, value, default):
    """Minimum after exemptions; returns (need, reason or None, exemption index or None)."""
    for i, e in enumerate(ex["cells"]):
        if _m(e.get("rule"), rule) and _m(e.get("skill"), skill) and _m(e.get("finding_type"), ftype) and \
                _m(e.get("slice"), slice_) and _m(e.get("value"), value):
            return e.get("min", 0), e.get("reason"), i
    return default, None, None


def _values(company, tag):
    v = company.get(ROSTER_TAG.get(tag, tag))
    return set(v) if isinstance(v, list) else {v}


def host_ok(ex, company, skill, ftype):
    for e in ex["hosts"]:
        if not (_m(e.get("skill"), skill) and _m(e.get("finding_type"), ftype)):
            continue
        for tag, bad in (e.get("exclude") or {}).items():
            if _values(company, tag) & set(bad):
                return False
        for tag, good in (e.get("only") or {}).items():
            if not _values(company, tag) & set(good):
                return False
    return True


# ---------------------------------------------------------------- matrix

def build(keys, roster, worlds_messy, ex, minimums=None):
    mins = dict(MINIMUMS)
    mins.update(minimums or {})
    companies = {c["slug"]: c for c in roster.get("companies", [])}
    all_facts = [f for k in keys for f in facts(k)]
    used_ex = set()
    shorts, cells_out = [], []

    def need(rule, skill, ftype, slice_, value, default):
        n, reason, idx = cell_minimum(ex, rule, skill, ftype, slice_, value, default)
        if idx is not None:
            used_ex.add(idx)
        return n, reason

    def suggest(skill, ftype, slice_=None, value=None, exclude=()):
        counts, skill_counts = {}, {}
        for f in all_facts:
            if f["skill"] == skill:
                skill_counts[f["slug"]] = skill_counts.get(f["slug"], 0) + 1
                if f["finding_type"] == ftype:
                    counts[f["slug"]] = counts.get(f["slug"], 0) + 1
        cands = []
        for slug, c in sorted(companies.items()):
            if slug in exclude or not host_ok(ex, c, skill, ftype):
                continue
            if slice_ in ROSTER_TAG and c.get(ROSTER_TAG[slice_]) != value:
                continue
            cands.append((counts.get(slug, 0), skill_counts.get(slug, 0), slug))
        return [s for _, _, s in sorted(cands)[:3]]

    def record(rule, skill, ftype, slice_, value, have, default, hint="", sugg=None):
        n, reason = need(rule, skill, ftype, slice_, value, default)
        cell = {"rule": rule, "skill": skill, "finding_type": ftype, "slice": slice_, "value": value, "have": have,
                "need": n, "ok": have >= n, "exempt_reason": reason}
        cells_out.append(cell)
        if have < n:
            cell["suggest"] = sugg if sugg is not None else suggest(skill, ftype, slice_, value)
            cell["hint"] = hint
            shorts.append(cell)
        return cell

    matrix = {}
    by_skill = {}
    for f in all_facts:
        by_skill.setdefault(f["skill"], []).append(f)
    for skill in SKILLS:
        fs = by_skill.get(skill, [])
        ftypes = sorted({f["finding_type"] for f in fs})
        matrix[skill] = {}
        for ft in ftypes:
            rows = [f for f in fs if f["finding_type"] == ft]
            pos = [f for f in rows if not f["decoy"]]
            counted = pos or rows
            units = sorted({(f["slug"], f["unit"]) for f in counted})
            decoys = sorted({(f["slug"], f["unit"]) for f in rows if f["decoy"]})
            unit_tags = {}
            for f in counted:
                unit_tags.setdefault((f["slug"], f["unit"]), f["tags"])
            slices = {}
            for sl in ["motion", "era"] + list(OTHER_SLICES):
                cnt = {}
                for u in units:
                    v = unit_tags[u].get(sl) or "n/a"
                    cnt[v] = cnt.get(v, 0) + 1
                slices[sl] = cnt
            comps = sorted({s for s, _ in units})
            matrix[skill][ft] = {"plants": len(units), "decoys": len(decoys), "companies": comps,
                                 "decoy_only": not pos,
                                 "hard": len({(f["slug"], f["unit"]) for f in rows if f["hard"]}),
                                 "slices": slices}
            if ft in OWN_CELL:
                continue
            what = "decoys" if not pos else "plants"
            record("ft_plants", skill, ft, "overall", None, len(units), mins["ft_plants"],
                   f"add {what} of {ft}: plan entry in bench/gen/plan_plants.py, then regenerate")
            record("ft_companies", skill, ft, "overall", None, len(comps), mins["ft_companies"],
                   f"spread {ft} over more companies", suggest(skill, ft, exclude=comps))
            for sl, values, rule in (("motion", MOTIONS, "ft_motion"), ("era", ERAS, "ft_era")):
                for v in values:
                    record(rule, skill, ft, sl, v, slices[sl].get(v, 0), mins[rule], f"plant {ft} at a {v} company")
        if skill == "dashboards" or not fs:
            continue
        # company-level checks with no plant (currency, calls vs won, per-deal cycles) are not planted findings and
        # need no planted decoys
        pos_units = {(f["slug"], f["unit"]) for f in fs if not f["decoy"] and f["class"] in ("recall", "numeric")
                     and f["finding_type"] not in COMPANY_CHECKS
                     # a recomputed wiki metric is one number for the whole company, not a planted finding
                     and not (f["class"] == "numeric" and f["finding_type"].startswith("wm_"))}
        dec_units = {(f["slug"], f["unit"]) for f in fs if f["decoy"]}
        want = int(-(-len(pos_units) * mins["decoy_ratio"] // 1))
        record("decoy_ratio", skill, "*", "overall", None, len(dec_units), want,
               f"{len(pos_units)} plants need {want} decoys")
        for slug in sorted({f["slug"] for f in fs}):
            have = len({u for u in dec_units if u[0] == slug})
            record("decoys_per_company", skill, "*", "company", slug, have, mins["decoys_per_company"],
                   f"add decoys for {skill} at {slug}", [slug])
        hard = {(f["slug"], f["unit"]) for f in fs if f["hard"]}
        record("hard", skill, "*", "overall", None, len(hard), mins["hard"], "add hard-case plants")
        kinds = sorted(worlds_messy.get(skill, set()) | {f["messy_kind"] for f in fs if f["messy_kind"]})
        for kind in kinds:
            have = len({(f["slug"], f["unit"]) for f in fs if f["messy_kind"] == kind})
            hosts = sorted(s for s, ks in worlds_messy.get("_by_company", {}).items() if (skill, kind) in ks)
            record("messy", skill, "*", "messy_kind", kind, have, mins["messy"],
                   f"add messy checks of {kind} for {skill}", hosts[:3] or None)

    # skill-specific slices
    special = {}
    de = by_skill.get("doc-extract", [])
    special["doc_format"] = {}
    for fmt in DOC_FORMATS:
        docs = {(f["slug"], f["run"]) for f in de if f["doc_format"] == fmt}
        comps = {s for s, _ in docs}
        special["doc_format"][fmt] = {"documents": len(docs), "companies": len(comps)}
        record("doc_format", "doc-extract", "*", "doc_format", fmt, len(docs), mins["doc_format"],
               f"render more {fmt} documents", suggest("doc-extract", "*", exclude=()))
        record("doc_format_companies", "doc-extract", "*", "doc_format", fmt, len(comps),
               mins["doc_format_companies"], f"{fmt} documents at more companies",
               suggest("doc-extract", "*", exclude=comps))
    cn = by_skill.get("call-notes", [])
    special["input_kind"] = {}
    for kind in INPUT_KINDS:
        items = {(f["slug"], f["input_id"]) for f in cn if f["input_kind"] == kind}
        comps = {s for s, _ in items}
        special["input_kind"][kind] = {"inputs": len(items), "companies": len(comps)}
        record("input_kind", "call-notes", "*", "input_kind", kind, len(items), mins["input_kind"],
               f"add {kind} inputs", suggest("call-notes", "*", exclude=()))
        record("input_kind_companies", "call-notes", "*", "input_kind", kind, len(comps),
               mins["input_kind_companies"], f"{kind} inputs at more companies",
               suggest("call-notes", "*", exclude=comps))
    cq = by_skill.get("cpq", [])
    special["cpq_status"] = {}
    for st in CPQ_STATUSES:
        quotes = {(f["slug"], f["run"]) for f in cq if f["cpq_status"] == st}
        special["cpq_status"][st] = len(quotes)
        record("cpq_status", "cpq", "*", "cpq_status", st, len(quotes), mins["cpq_status"],
               f"add quotes that price to {st}")
    cc = by_skill.get("claim-check", [])
    special["claim_verdict"] = {}
    for v in VERDICTS:
        claims = {(f["slug"], f["claim_id"]) for f in cc if f["claim_verdict"] == v}
        special["claim_verdict"][v] = len(claims)
        record("claim_verdict", "claim-check", "*", "claim_verdict", v, len(claims), mins["claim_verdict"],
               f"script more {v} claims")
    footing = {(f["slug"], f["claim_id"]) for f in cc if f["footing"]}
    special["claim_footing"] = len(footing)
    record("claim_footing", "claim-check", "*", "overall", None, len(footing), mins["claim_footing"],
           "script more non-footing totals")
    packs = {}
    for f in cc:
        if f["pack"]:
            packs[f["slug"]] = "refused" if f["pack"] == "refused" or packs.get(f["slug"]) == "refused" else "built"
    missing_packs = sorted(set(companies) - set(packs))
    special["claim_packs"] = {"companies": len(packs), "refused": sum(1 for v in packs.values() if v == "refused")}
    record("claim_packs", "claim-check", "*", "overall", None, len(packs), len(companies),
           "every company needs a pack-build check", missing_packs[:3])
    record("claim_refused", "claim-check", "*", "overall", None, special["claim_packs"]["refused"],
           mins["claim_refused"], "make more packs refuse (non-footing or FALSE claims)",
           sorted(s for s, v in packs.items() if v == "built")[:3] or suggest("claim-check", "*"))
    # shapes that broke the held-out run: a non-USD report per money-reporting skill, and a territories in-band
    # decoy whose peer group has a ramping rep (peer mean over ramped reps vs every active rep)
    special["currency_sign"] = {}
    for sk in ("pipeline-forecast", "territories", "renewals"):
        have = sorted({f["slug"] for f in by_skill.get(sk, []) if f["finding_type"] == "currency_sign"})
        special["currency_sign"][sk] = len(have)
        record("currency_sign", sk, "currency_sign", "overall", None, len(have), mins["currency_sign"],
               "single-currency non-USD companies whose report is checked for bare $ figures")
    ramp = sorted({f["slug"] for f in by_skill.get("territories", [])
                   if f["decoy"] and str(f["tags"].get("peer_has_ramping")) == "True"})
    special["peer_has_ramping"] = len(ramp)
    record("peer_has_ramping", "territories", "*", "overall", None, len(ramp), mins["peer_has_ramping"],
           "territories decoys whose peer group includes a ramping rep")
    db = by_skill.get("dashboards", [])
    # extension runs (x-...) test single behaviours at chosen companies; only the standing runs must cover everyone
    sources = sorted({f["run"] for f in db if f["run"] and not f["run"].startswith("x-")})
    special["dashboards"] = {}
    for src in sources:
        have = sorted({f["slug"] for f in db if f["run"] == src})
        special["dashboards"][src] = len(have)
        miss = sorted(set(companies) - set(have))
        record("dashboards", "dashboards", "*", "source_skill", src, len(have), len(companies),
               f"dashboards from {src} missing for {len(miss)} companies", miss[:3])
    if not sources:
        record("dashboards", "dashboards", "*", "source_skill", None, 0, 1, "no dashboards checks at all", [])
    # companies
    key_slugs = sorted({k["slug"] for k in keys})
    for slug in sorted(set(companies) - set(key_slugs)):
        cells_out.append({"rule": "key_missing", "skill": "*", "finding_type": "*", "slice": "company", "value": slug,
                          "have": 0, "need": 1, "ok": False, "exempt_reason": None, "suggest": [slug],
                          "hint": "no bench/keys/<slug>.json"})
        shorts.append(cells_out[-1])
    unused = [ex["cells"][i] for i in range(len(ex["cells"])) if i not in used_ex]
    return {"schema": "revops-bench.coverage.v1", "ok": not shorts, "minimums": mins,
            "companies": {"roster": len(companies), "with_key": len(key_slugs),
                          "unknown_keys": sorted(set(key_slugs) - set(companies))},
            "checks": len(all_facts), "matrix": matrix, "special": special, "cells": cells_out,
            "short": shorts, "unused_exemptions": unused}


WIKI_SEGMENTS = os.path.join(REPO, "skills", "revops-complete-audit", "references", "wiki", "segments")
BREADTH_MINIMUMS = {"wiki_segment": 2, "currency": 2, "home_currency": 1, "fy_start": 2, "org_shape": 2,
                    "revops_maturity": 2, "catalogue_kind": 2, "customer_base": 2}


def breadth(roster, with_key, segments_dir=WIKI_SEGMENTS):
    """Cells over the roster itself rather than over plants; a company without a key is graded nowhere and does not
    count. Rosters that carry none of a field (test rosters) get no cells for it."""
    companies = [c for c in roster.get("companies", []) if c["slug"] in set(with_key)]
    every = roster.get("companies", [])
    cells = []

    def add(rule, value, hosts):
        need = BREADTH_MINIMUMS[rule]
        cells.append({"rule": rule, "value": value, "have": len(hosts), "need": need, "ok": len(hosts) >= need,
                      "companies": sorted(hosts)})
    if any(c.get("wiki_segments") for c in every):
        pages = {n[:-3] for n in os.listdir(segments_dir) if n.endswith(".md")} if os.path.isdir(segments_dir) else set()
        for seg in sorted(pages | {s for c in every for s in c.get("wiki_segments") or []}):
            add("wiki_segment", seg, [c["slug"] for c in companies if seg in (c.get("wiki_segments") or [])])
    for cur in sorted({x for c in every for x in c.get("currencies") or []} - {"USD"}):
        add("currency", cur, [c["slug"] for c in companies if cur in c["currencies"]])
        add("home_currency", cur, [c["slug"] for c in companies if c.get("home_currency") == cur])
    for m in sorted({c["fy_start_month"] for c in every if c.get("fy_start_month")}):
        add("fy_start", m, [c["slug"] for c in companies if c.get("fy_start_month") == m])
    for field in ("org_shape", "revops_maturity", "catalogue_kind", "customer_base"):
        for v in sorted({c[field] for c in every if c.get(field)}):
            add(field, v, [c["slug"] for c in companies if c.get(field) == v])
    return {"minimums": BREADTH_MINIMUMS, "cells": cells, "short": [c for c in cells if not c["ok"]]}


def cell_name(c):
    parts = [c["skill"]]
    if c["finding_type"] != "*":
        parts.append(c["finding_type"])
    if c["slice"] not in ("overall",) and c["value"] is not None:
        parts.append(f"{c['slice']}={c['value']}")
    return f"{c['rule']}: " + " x ".join(parts)


def render_md(res):
    L = ["# Bench coverage", "",
         "Generated by `python3 bench/coverage.py` from bench/keys/ and bench/roster.json (DESIGN section 5).", "",
         f"Overall: **{'PASS' if res['ok'] else 'SHORT'}**: {len(res['short'])} short cells, {res['checks']} checks, "
         f"{res['companies']['with_key']}/{res['companies']['roster']} companies with a key.", ""]
    if res["short"]:
        L += ["## Short cells", "", "| cell | have | need | could host | how |", "|---|---|---|---|---|"]
        for c in res["short"]:
            L.append(f"| {cell_name(c)} | {c['have']} | {c['need']} | {', '.join(c.get('suggest') or []) or '-'} | "
                     f"{c.get('hint', '')} |")
        L.append("")
    m = res["minimums"]
    L += ["## Skill x finding type", "",
          f"Plants per finding type (decoy-only types count decoys); minimum {m['ft_plants']} across "
          f"{m['ft_companies']} companies and {m['ft_motion']} per motion / era value. `*` marks a short cell.", "",
          "| skill | finding type | plants | decoys | hard | cos | plg | sales_led | hybrid | legacy | scale_up | "
          "ai_native | other slices |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    short_keys = {(c["rule"], c["skill"], c["finding_type"], c["value"]) for c in res["short"]}

    def mark(rule, skill, ft, value, n):
        return f"{n}*" if (rule, skill, ft, value) in short_keys else str(n)

    for skill, fts in res["matrix"].items():
        for ft, row in sorted(fts.items()):
            sl = row["slices"]
            other = "; ".join(f"{k}: " + ", ".join(f"{v} {n}" for v, n in sorted(sl[k].items()))
                              for k in OTHER_SLICES)
            L.append("| " + " | ".join([
                skill, ft + (" (decoy-only)" if row["decoy_only"] else ""),
                mark("ft_plants", skill, ft, None, row["plants"]), str(row["decoys"]), str(row["hard"]),
                mark("ft_companies", skill, ft, None, len(row["companies"]))] +
                [mark("ft_motion", skill, ft, v, sl["motion"].get(v, 0)) for v in MOTIONS] +
                [mark("ft_era", skill, ft, v, sl["era"].get(v, 0)) for v in ERAS] + [other]) + " |")
    sp = res["special"]
    L += ["", "## Skill-specific slices", "",
          "| slice | value | count | companies | need |", "|---|---|---|---|---|"]
    for fmt, v in sp["doc_format"].items():
        L.append(f"| doc-extract format | {fmt} | {v['documents']} docs | {v['companies']} | "
                 f"{m['doc_format']} docs / {m['doc_format_companies']} cos |")
    for kind, v in sp["input_kind"].items():
        L.append(f"| call-notes input | {kind} | {v['inputs']} inputs | {v['companies']} | "
                 f"{m['input_kind']} / {m['input_kind_companies']} cos |")
    for st, n in sp["cpq_status"].items():
        L.append(f"| cpq status | {st} | {n} quotes | | {m['cpq_status']} |")
    for vd, n in sp["claim_verdict"].items():
        L.append(f"| claim verdict | {vd} | {n} claims | | {m['claim_verdict']} |")
    L.append(f"| claim footing | non-footing total | {sp['claim_footing']} | | {m['claim_footing']} |")
    L.append(f"| claim packs | built / refused | {sp['claim_packs']['companies']} / {sp['claim_packs']['refused']} | | "
             f"{res['companies']['roster']} / {m['claim_refused']} |")
    for src, n in sp["dashboards"].items():
        L.append(f"| dashboards source | {src} | {n} companies | | {res['companies']['roster']} |")
    br = res.get("breadth") or {"cells": [], "short": []}
    if br["cells"]:
        L += ["", "## Breadth of the roster", "", f"{len(br['short'])} short of {len(br['cells'])} cells. `*` marks a "
              "short cell. Segments, org shape, maturity, price list and customer base count cohort 3 companies.", "",
              "| cell | value | companies | need |", "|---|---|---|---|"]
        for c in br["cells"]:
            L.append(f"| {c['rule']} | {c['value']} | {c['have']}{'' if c['ok'] else '*'} | {c['need']} |")
    exempt = [c for c in res["cells"] if c.get("exempt_reason")]
    if exempt:
        L += ["", "## Exempted cells", "", "| cell | have | need | reason |", "|---|---|---|---|"]
        for c in exempt:
            L.append(f"| {cell_name(c)} | {c['have']} | {c['need']} | {c['exempt_reason']} |")
    if res["unused_exemptions"]:
        L += ["", "Unused exemptions (match no cell; remove or fix): " +
              "; ".join(f"{e.get('skill')}/{e.get('finding_type')}/{e.get('slice')}" for e in res["unused_exemptions"])]
    return "\n".join(L) + "\n"


def worlds_messy(worlds_dir, slugs):
    """skill -> set(kinds) and _by_company -> {slug: {(skill, kind)}} from world company.messy."""
    out = {"_by_company": {}}
    for slug in slugs:
        p = os.path.join(worlds_dir, slug, "world.json")
        if not os.path.exists(p):
            continue
        comp = read_json(p).get("company", {})
        pairs = set()
        for m in comp.get("messy", []):
            for skill in m.get("skills", []):
                out.setdefault(skill, set()).add(m["kind"])
                pairs.add((skill, m["kind"]))
        out["_by_company"][slug] = pairs
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--keys", default=os.path.join(BENCH, "keys"), help="folder of <slug>.json keys, or one key file")
    ap.add_argument("--roster", default=os.path.join(BENCH, "roster.json"))
    ap.add_argument("--worlds", default=os.path.join(BENCH, "worlds"))
    ap.add_argument("--exemptions", default=os.path.join(BENCH, "coverage_exemptions.json"))
    ap.add_argument("--out", default=os.path.join(BENCH, "reports", "coverage"))
    a = ap.parse_args(argv)
    if os.path.isfile(a.keys):
        paths = [a.keys]
    elif os.path.isdir(a.keys):
        paths = [os.path.join(a.keys, n) for n in sorted(os.listdir(a.keys)) if n.endswith(".json")]
    else:
        paths = []
    if not paths:
        print(f"no keys found at {a.keys}", file=sys.stderr)
        return 2
    keys = [read_json(p) for p in paths]
    roster = read_json(a.roster)
    wm = worlds_messy(a.worlds, [c["slug"] for c in roster.get("companies", [])])
    res = build(keys, roster, wm, load_exemptions(a.exemptions))
    res["breadth"] = breadth(roster, [k["slug"] for k in keys])
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "coverage.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(os.path.join(a.out, "COVERAGE.md"), "w", encoding="utf-8") as f:
        f.write(render_md(res))
    for c in res["short"]:
        sug = ", ".join(c.get("suggest") or []) or "no eligible company (add a roster company or an exemption)"
        print(f"SHORT {cell_name(c)}: have {c['have']}, need {c['need']}; could host: {sug}")
    print(f"coverage: {len(res['short'])} short cells of {len(res['cells'])} -> "
          f"{os.path.join(os.path.relpath(a.out, os.getcwd()), 'COVERAGE.md')}")
    for c in res["breadth"]["short"]:
        print(f"SHORT breadth {c['rule']}={c['value']}: have {c['have']}, need {c['need']}")
    print(f"breadth: {len(res['breadth']['short'])} short cells of {len(res['breadth']['cells'])}")
    return 0 if res["ok"] and not res["breadth"]["short"] else 1


if __name__ == "__main__":
    sys.exit(main())
