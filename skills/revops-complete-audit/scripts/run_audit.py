#!/usr/bin/env python3
"""Plan and score an end-to-end RevOps audit from the generated audit kit.

Two steps, both read-only and offline:

  # 1. Which questions to ask this company (Ask if / Skip if applied)
  python3 run_audit.py --profile profile.json --plan --out audit/
  # 2. Score the answers: maturity, ranked failure modes, fixes, metrics, owners, 30/60/90 plan
  python3 run_audit.py --profile profile.json --answers answers.json --out audit/ [--as-of 2026-12-11]

Using the other RevOps skills (both optional; without them the outputs are unchanged):

  # read output folders the sibling skills already wrote: <evidence>/<skill-name>/...
  python3 run_audit.py --profile profile.json --evidence runs/ --out audit/ [--answers answers.json]
  # list which skills the data supports (--plan), or run them and score (--run-skills)
  python3 run_audit.py --profile profile.json --plan --skills-root ../ --data data/ --out audit/
  python3 run_audit.py --profile profile.json --run-skills --skills-root ../ --data data/ --out audit/

Skill findings go through references/skill-registry.json to wiki failure modes and question IDs;
questions the data settles are answered from it (user answers win), the rest stay for interview.

--plan writes plan.md and plan.json (pass --answers too, to apply "Skip if: XXX-Qnn found ..."
conditions already settled). Scoring writes report.md and report.json. Invalid input prints every
error and exits 2 without writing anything. The kit comes from build_audit_kit.py; this script never
parses the wiki, it only checks that the pages it cites exist.

Deterministic: no clock, no network. Standard library only, Python 3.9+.
"""

import argparse
import datetime
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skill_evidence as se  # noqa: E402

SKILL_ROOT = os.path.normpath(os.path.join(HERE, ".."))
DEFAULT_KIT = os.path.join(SKILL_ROOT, "references", "audit-kit.json")
DEFAULT_WIKI = os.path.join(SKILL_ROOT, "references", "wiki")
WIKI_PREFIX = "references/wiki"
CITED_RE = re.compile(r"references/wiki/[A-Za-z0-9_./-]+?\.md")

# Pack defaults (chosen for this skill, not taken from a source): ranking weights, the
# effort-to-window mapping and the cap on the first 30 days.
SEV_W = {"high": 3, "medium": 2, "low": 1}
EFF_W = {"S": 3, "M": 2, "L": 1}
BUCKET_BY_EFFORT = {"S": 30, "M": 60, "L": 90}
WINDOW_LABEL = {30: "Days 1-30", 60: "Days 31-60", 90: "Days 61-90"}
MAX_30 = 3
AXIS_ALIASES = {
    "size": "size", "stage": "size", "company-size": "size", "size-stage": "size",
    "company-stage": "size",
    "motion": "motion", "sales-motion": "motion", "go-to-market": "motion",
    "model": "model", "pricing": "model", "pricing-model": "model", "business-model": "model",
    "offering": "offering", "product": "offering",
    "complexity": "complexity", "deal-complexity": "complexity",
    "data-sensitivity": "data-sensitivity", "sensitivity": "data-sensitivity",
    "market-focus": "market-focus", "market": "market-focus",
}
PROFILE_KEYS = {"company", "segments", "skip_questions", "notes", "fiscal_year_start_month", "revenue_unit"}
SIZING_DUE, CHECK_AFTER = 7, 30      # pack defaults: the sizing step is due on day 7; a fix is checked 30 days after it is due
CONFLICT_LEVEL = 2                   # pack default: from this level up, a high finding in the same area is shown beside the score
ANSWERS_KEYS = {"company", "answers", "maturity", "notes"}
ANSWER_KEYS = {"answer", "heard", "skip_condition_met", "evidence"}
QID_RE = re.compile(r"^[A-Z]{3}-Q\d{2}$")


class InputError(Exception):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


def wiki_ref(path):
    return "%s/%s" % (WIKI_PREFIX, path.lstrip("/"))


def load_json(path, what):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError) as e:
        raise InputError(["%s: cannot read %s (%s)" % (what, path, e)])


class Kit:
    def __init__(self, data):
        self.data = data
        self.q = {q["id"]: q for q in data["questions"]}
        self.fm = {f["path"]: f for f in data["failure_modes"]}
        self.topic = {t["path"]: t for t in data["topics"]}
        self.stage = {s["path"]: s for s in data["stages"]}
        self.seg = {s["path"]: s for s in data["segments"]}
        self.titles = dict(data.get("titles", {}))
        for d in (self.fm, self.topic, self.stage, self.seg):
            for p, v in d.items():
                self.titles[p] = v["title"]
        self.seg_by_name = {}
        for s in data["segments"]:
            for k in (s["slug"], s["title"].lower(), s["path"], s["path"].lstrip("/")):
                self.seg_by_name[k] = s["path"]
        self.axes = sorted({s["axis"] for s in data["segments"]})

    def title(self, p):
        return self.titles.get(p, p)

    def fm_path(self, name):
        name = str(name).strip()
        for cand in (name, "/" + name.lstrip("/"), "/failure-modes/%s.md" % name,
                     "/failure-modes/%s" % name):
            if cand in self.fm:
                return cand
        return None

    def topic_path(self, name):
        name = str(name).strip()
        for t in self.data["topics"]:
            slug = os.path.basename(t["path"])[:-3]
            if name in (t["path"], t["path"].lstrip("/"), slug, t["code"]) or \
                    name.lower() == t["title"].lower():
                return t["path"]
        return None


# ---------------------------------------------------------------- profile

def read_profile(kit, raw):
    """Return (segment paths, axes given, profile dict). Raises InputError."""
    errors = []
    if not isinstance(raw, dict):
        raise InputError(["profile: must be a JSON object"])
    for k in sorted(set(raw) - PROFILE_KEYS):
        errors.append("profile: unknown key %r (allowed: %s)" % (k, ", ".join(sorted(PROFILE_KEYS))))
    segs = raw.get("segments")
    if not isinstance(segs, dict) or not segs:
        errors.append("profile: 'segments' must be an object such as {\"size\": \"mid-market\"}")
        segs = {}
    chosen, axes = set(), set()
    for key, val in sorted(segs.items()):
        axis = AXIS_ALIASES.get(str(key).strip().lower().replace("_", "-").replace(" ", "-"))
        if not axis:
            errors.append("profile: unknown segment axis %r (axes: %s)" % (key, ", ".join(kit.axes)))
            continue
        vals = val if isinstance(val, list) else [val]
        for v in vals:
            if v in (None, ""):
                continue
            p = kit.seg_by_name.get(str(v).strip().lower()) or kit.seg_by_name.get(str(v).strip())
            if not p:
                opts = [s["slug"] for s in kit.data["segments"] if s["axis"] == axis]
                errors.append("profile: unknown %s segment %r (one of: %s)" % (axis, v, ", ".join(opts)))
                continue
            if kit.seg[p]["axis"] != axis:
                errors.append("profile: %r is a %s segment, not %s" % (v, kit.seg[p]["axis"], axis))
                continue
            chosen.add(p)
            axes.add(axis)
    month, unit = raw.get("fiscal_year_start_month"), raw.get("revenue_unit")
    if month is not None and (isinstance(month, bool) or not isinstance(month, int) or not 1 <= month <= 12):
        errors.append("profile: 'fiscal_year_start_month' must be a whole number 1-12, got %r" % (month,))
    if unit is not None and (not isinstance(unit, str) or not unit.strip()):
        errors.append("profile: 'revenue_unit' must be text such as \"ARR\"")
    skips = raw.get("skip_questions", {})
    if not isinstance(skips, dict):
        errors.append("profile: 'skip_questions' must map question IDs to a reason")
        skips = {}
    for qid in sorted(skips):
        if qid not in kit.q:
            errors.append("profile: skip_questions names unknown question %r" % qid)
    if errors:
        raise InputError(errors)
    return chosen, axes, raw


# ---------------------------------------------------------------- answers

def read_answers(kit, raw):
    """Validate the answers JSON. Returns (answers by id, maturity by area path)."""
    errors = []
    if not isinstance(raw, dict):
        raise InputError(["answers: must be a JSON object with an 'answers' key"])
    for k in sorted(set(raw) - ANSWERS_KEYS):
        errors.append("answers: unknown top-level key %r (allowed: %s)" % (k, ", ".join(sorted(ANSWERS_KEYS))))
    ans = raw.get("answers")
    if not isinstance(ans, dict):
        errors.append("answers: 'answers' must map question IDs to answers")
        ans = {}
    out = {}
    for qid, a in sorted(ans.items()):
        where = "answers[%s]" % qid
        if not QID_RE.match(str(qid)) or qid not in kit.q:
            errors.append("%s: unknown question ID" % where)
            continue
        if isinstance(a, str):
            a = {"answer": a}
        if not isinstance(a, dict):
            errors.append("%s: must be a string or an object with 'answer'" % where)
            continue
        for k in sorted(set(a) - ANSWER_KEYS):
            errors.append("%s: unknown key %r (allowed: %s)" % (where, k, ", ".join(sorted(ANSWER_KEYS))))
        text = a.get("answer")
        if not isinstance(text, str) or not text.strip():
            errors.append("%s: 'answer' must be non-empty text" % where)
        heard = a.get("heard", [])
        if not isinstance(heard, list):
            errors.append("%s: 'heard' must be a list of failure-mode slugs" % where)
            heard = []
        paths = []
        for h in heard:
            p = kit.fm_path(h)
            if not p:
                errors.append("%s: heard %r is not a failure mode in the kit" % (where, h))
            elif p not in kit.q[qid]["listen_for"]:
                allowed = [os.path.basename(x)[:-3] for x in kit.q[qid]["listen_for"]]
                errors.append("%s: %r is not in this question's 'Listen for' (%s)"
                              % (where, h, ", ".join(allowed) or "none"))
            elif p not in paths:
                paths.append(p)
        flag = a.get("skip_condition_met", False)
        if not isinstance(flag, bool):
            errors.append("%s: 'skip_condition_met' must be true or false" % where)
        ev = a.get("evidence", "")
        if not isinstance(ev, str):
            errors.append("%s: 'evidence' must be text" % where)
        out[qid] = {"answer": text if isinstance(text, str) else "", "heard": paths,
                    "skip_condition_met": flag is True, "evidence": ev if isinstance(ev, str) else ""}
    maturity = {}
    mat = raw.get("maturity", {})
    if not isinstance(mat, dict):
        errors.append("answers: 'maturity' must map areas to a level 0-4")
        mat = {}
    for name, v in sorted(mat.items()):
        where = "maturity[%s]" % name
        p = kit.topic_path(name)
        if not p:
            errors.append("%s: unknown area" % where)
            continue
        if not kit.topic[p]["rubric"]:
            errors.append("%s: %s has no maturity rubric in the wiki; record findings instead"
                          % (where, kit.title(p)))
            continue
        evidence = ""
        if isinstance(v, dict):
            evidence = v.get("evidence", "")
            v = v.get("level")
        if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 4:
            errors.append("%s: level must be a whole number 0-4, got %r" % (where, v))
            continue
        if p in maturity:
            errors.append("%s: area given twice" % where)
            continue
        maturity[p] = {"level": v, "evidence": evidence if isinstance(evidence, str) else ""}
    if errors:
        raise InputError(errors)
    return out, maturity


# ---------------------------------------------------------------- plan

def plan_questions(kit, segs, axes, profile, answers=None, scope=None):
    """One entry per live question: status ask/skip, with reasons and notes.

    scope: optional set of stage orders (1-6) to audit; questions outside it are skipped."""
    answers = answers or {}
    manual = profile.get("skip_questions", {}) or {}
    stage_order = {s["path"]: s["order"] for s in kit.data["stages"]}
    topic_order = {t["path"]: i for i, t in enumerate(kit.data["topics"])}
    out = []
    for q in sorted(kit.data["questions"],
                    key=lambda q: (stage_order.get(q["stage"], 99), topic_order[q["page"]], q["id"])):
        if q["retired"]:
            continue
        status, reasons, notes = "ask", [], []
        if scope and stage_order.get(q["stage"]) not in scope:
            status = "skip"
            reasons.append("outside the audit scope (stages %s)" % ", ".join(map(str, sorted(scope))))
        if q["id"] in manual:
            status = "skip"
            reasons.append("profile: %s" % manual[q["id"]])
        hit = sorted(set(q["skip_if"]["segments"]) & segs)
        if hit:
            status = "skip"
            reasons.append("Skip if: %s" % ", ".join(kit.title(s) for s in hit))
        if q["ask_if"] and not set(q["ask_if"]) & segs:
            unknown = sorted({kit.seg[s]["axis"] for s in q["ask_if"]} - axes)
            if unknown:
                notes.append("Ask if lists %s; profile gives no %s, so it is kept"
                             % (", ".join(kit.title(s) for s in q["ask_if"]), " or ".join(unknown)))
            else:
                status = "skip"
                reasons.append("Ask if: only for %s" % ", ".join(kit.title(s) for s in q["ask_if"]))
        met = [r for r in q["skip_if"]["questions"] if answers.get(r, {}).get("skip_condition_met")]
        if met:
            status = "skip"
            reasons.append("Skip if: %s (answer to %s)" % (q["skip_if"]["text"], ", ".join(met)))
        elif q["skip_if"]["text"] and not q["skip_if"]["segments"]:
            notes.append("conditional: skip if %s" % q["skip_if"]["text"])
        out.append({"id": q["id"], "status": status, "reasons": reasons, "notes": notes,
                    "page": q["page"], "stage": q["stage"]})
    return out


# ---------------------------------------------------------------- score

def rank_key(f, heard_count):
    sev, eff = SEV_W.get(f["severity"], 1), EFF_W.get(f["effort"], 1)
    return (-(sev * eff), -len(f["causes"]), -heard_count, f["path"])


def evidence_lines(steps):
    out = []
    for s in steps:
        out.append({"text": s["text"], "unsourced": s["unsourced"],
                    "evidence": [{"id": e["id"], "label": e["label"],
                                  "source": wiki_ref(e["source"]) if e["source"] else None}
                                 for e in s["evidence"]]})
    return out


# One role to answer for a fix: the first the wiki's owner line names, a team read as the person who leads it. [pack default]
ROLES = [(re.compile(r"^(?:the )?(?:%s)\b" % words, re.I), role) for words, role in (
    (r"RevOps leader", "RevOps leader"), (r"RevOps", "RevOps leader"), (r"GTM engineer", "GTM engineer"), (r"SDR", "SDR leader"),
    (r"head of onboarding", "head of onboarding"), (r"head of support", "head of support"), (r"head of marketing", "head of marketing"),
    (r"head of customer success|customer success leadership|CS leader", "head of customer success"),
    (r"CS operations", "CS operations lead"), (r"sales compensation", "sales compensation lead"), (r"engineering", "head of engineering"),
    (r"sales leadership|sales leaders?|sales managers", "head of sales"), (r"marketing operations", "marketing operations lead"),
    (r"product owner", "product owner"), (r"product", "head of product"), (r"finance", "finance leader"), (r"legal", "head of legal"),
    (r"billing operations", "billing operations lead"), (r"deal desk", "deal desk lead"), (r"meeting's chair", "meeting's chair"),
    (r"CRO", "CRO"))]


def accountable_role(owner, area_roles=()):
    """The one role that answers for a fix, or None when neither the page nor its areas name one."""
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", owner or "").strip()
    for rx, role in ROLES:
        if rx.search(text):
            return role
    if text:                                                            # another wiki's role, up to where a second one starts
        first = re.split(r"\s*[,;:/.]|\s+(?:and|or|with|for|who|builds?|owns?|sets?|runs?|decides?|keeps?)\b", text)[0].strip()
        return re.sub(r"^the ", "", first, flags=re.I) or None
    if not area_roles:
        return None
    first = area_roles[0]
    return first[0].lower() + first[1:] if first.split()[0][1:].islower() else first


# Who or what each metric that proves a fix is measured on: the denominator on its wiki page, in a few words.
METRIC_GROUP = {
    "automation-failure-rate": "all runs of each automation in the period",
    "average-discount-by-band": "won deals in the quarter, by size band",
    "booking-accuracy": "won deals sent for the booking check in the period",
    "capacity-coverage": "every seller's expected output after ramp and leavers, against the period's bookings target",
    "close-date-push-rate": "open opportunities",
    "commit-slip-rate": "deals in commit on the snapshot date",
    "competitive-win-rate": "closed opportunities with a competitor recorded",
    "contract-cycle-time": "signed deals that had a contract or order form sent",
    "crm-update-cutoff-compliance": "open opportunities in scope of the forecast call, at each cutoff",
    "customer-satisfaction-score": "answered support surveys in the period",
    "days-sales-outstanding": "receivables and billed sales in the period",
    "deal-desk-turnaround-time": "complete deal desk requests in the period",
    "deal-profile-by-segment": "closed opportunities, by segment",
    "enablement-content-usage": "opportunities in the period that had a relevant page available",
    "first-response-time": "support tickets in the period, by tier",
    "forecast-accuracy": "each past period's forecast against its actual",
    "gross-revenue-retention": "customers who were paying 12 months earlier",
    "health-score-churn-lift": "accounts with a renewal due after the snapshot date",
    "idle-owned-account-rate": "owned accounts",
    "lead-disposition-coverage": "sales-accepted leads whose time limit has passed",
    "lead-reassignment-rate": "leads routed in the period",
    "lead-stage-conversion-rate": "leads that entered the earlier stage in the same period",
    "loss-reason-quality": "lost opportunities or lost customers in the period",
    "metric-definition-coverage": "every metric shown in the latest leadership dashboards and decks",
    "net-revenue-retention": "customers who were paying 12 months earlier",
    "non-standard-deal-share": "won deals in the quarter",
    "onboarding-duration": "onboardings completed in the period",
    "opportunity-stage-conversion": "opportunities that entered each stage in the same period",
    "opportunity-win-rate": "opportunities closed in the period",
    "pipeline-coverage": "open pipeline due to close in the period, against the target still to win",
    "pipeline-per-sdr": "SDR-sourced opportunities accepted by an AE, per ramped SDR",
    "pqa-to-opportunity-rate": "accounts that passed the product-usage threshold in the period",
    "quota-attainment": "fully ramped sellers in seat for the whole period",
    "quote-data-integrity": "quotes created in the period, and opportunities at proposal stage or later",
    "recycled-lead-reactivation-rate": "leads moved to nurture or recycled in the same period",
    "renewal-opportunity-lead-time": "renewal opportunities, against each contract's end date",
    "security-review-cycle-time": "security reviews requested by buyers",
    "sla-compliance-rate": "handed-over items whose time limit fell in the period",
    "sourced-pipeline-share": "opportunities created in the period, renewals left out",
    "stage-field-completeness": "opportunities in each stage",
    "territory-potential-balance": "territories",
    "tickets-per-account-by-tier": "active accounts in each tier",
    "time-to-assignment": "leads ready to be routed in the period",
    "time-to-first-touch": "leads ready to be worked in the period",
    "time-to-provision": "won deals provisioned in the period",
    "time-to-value": "new customers who started in the period",
    "unbilled-usage-rate": "billable usage in the period, at contract rates",
    "won-without-provisioning": "won deals whose set-up time limit has passed",
}
# A fix judged on a metric that another finding says has no agreed definition needs that definition first.
DEFINED_BY = {"opportunity-win-rate": "undefined-win-rate"}


def slug(path):
    return os.path.basename(path or "")[:-3]


def day_text(day, as_of):
    """Day 7 of the plan, with its date when the audit has one (day 1 is the as-of date)."""
    if not as_of:
        return "day %d" % day
    try:
        return "%s (day %d)" % (datetime.date.fromisoformat(as_of) + datetime.timedelta(days=day - 1), day)
    except ValueError:
        return "day %d" % day


def quarter_end(as_of, month):
    """(number, last day) of the fiscal quarter the as-of date falls in, for a fiscal year that starts in `month`."""
    d = datetime.date.fromisoformat(as_of)
    into = (d.month - month) % 12
    q = into // 3
    ahead = (q + 1) * 3 - into
    y, m = divmod(d.year * 12 + d.month - 1 + ahead, 12)
    return q + 1, datetime.date(y, m + 1, 1) - datetime.timedelta(days=1)


def calendar_lines(profile, as_of):
    """How the plan ties to the company's own calendar and revenue unit, or that the profile gives neither."""
    month, unit, out = profile.get("fiscal_year_start_month"), profile.get("revenue_unit"), []
    if month and as_of:
        try:
            q, end = quarter_end(as_of, month)
            out.append("The plan starts in fiscal Q%d, which ends on %s: day %d of the plan." % (
                q, end, (end - datetime.date.fromisoformat(as_of)).days + 1))
        except ValueError:
            pass
    missing = [w for w, there in (("when the fiscal year starts", month), ("the unit revenue is counted in", unit)) if not there]
    if missing:
        out.append("The company profile doesn't say %s, so %s." % (" or ".join(missing), ", and ".join(
            [w for w, there in (("the windows below count days, not fiscal quarters", month),
                                ("the first step has to settle which unit the figures use (for example ARR, contract value or usage revenue)", unit))
             if not there])))
    if unit:
        out.append("Figures are to be given in %s, the unit in the company profile." % unit.strip())
    return out


def build_report(kit, segs, axes, profile, answers, maturity, as_of=None, scope=None):
    plan = plan_questions(kit, segs, axes, profile, answers, scope)
    status = {p["id"]: p for p in plan}
    warnings = []
    scoped_stages = {s["path"] for s in kit.data["stages"] if not scope or s["order"] in scope}
    if scope:
        outside = sorted(qid for qid in answers if kit.q[qid]["stage"] not in scoped_stages)
        outside_maturity = sorted(kit.title(p) for p in maturity if kit.topic[p]["stage"] not in scoped_stages)
        if outside:
            warnings.append("Answers outside the audit scope were excluded: %s" % ", ".join(outside))
        if outside_maturity:
            warnings.append("Maturity scores outside the audit scope were excluded: %s" % ", ".join(outside_maturity))
        answers = {qid: a for qid, a in answers.items() if kit.q[qid]["stage"] in scoped_stages}
    for qid in sorted(answers):
        if qid in status and status[qid]["status"] == "skip":
            warnings.append("%s was answered although the plan skips it (%s); its findings still count"
                            % (qid, "; ".join(status[qid]["reasons"])))

    heard = {}
    for qid in sorted(answers):
        for p in answers[qid]["heard"]:
            heard.setdefault(p, []).append(qid)

    found = sorted(heard, key=lambda p: rank_key(kit.fm[p], len(heard[p])))
    findings = []
    for rank, p in enumerate(found, 1):
        f = kit.fm[p]
        sev_w, eff_w = SEV_W.get(f["severity"], 1), EFF_W.get(f["effort"], 1)
        notes = []
        if f["severity"] is None or f["effort"] is None:
            notes.append("severity or effort not set in the wiki; ranked as low / L")
        if f["applies_to"] and not set(f["applies_to"]) & segs:
            notes.append("the wiki scopes this failure to %s; confirm it applies here"
                         % ", ".join(kit.title(s) for s in f["applies_to"]))
        templates = [{"path": wiki_ref(t["path"]), "title": t["title"], "scope": "fix"} for t in f["templates"]]
        cases = [{"path": wiki_ref(c["path"]), "title": c["title"], "scope": "failure mode"} for c in f["cases"]]
        area_paths = [a["path"] for a in f["occurs_in"]]
        if not templates:
            templates = [{"path": wiki_ref(t), "title": kit.title(t), "scope": "area"}
                         for a in area_paths for t in kit.topic.get(a, {}).get("templates", [])]
        if not cases:
            cases = [{"path": wiki_ref(c), "title": kit.title(c), "scope": "area"}
                     for a in area_paths for c in kit.topic.get(a, {}).get("cases", [])]
        dedupe = lambda xs: [x for i, x in enumerate(xs) if x["path"] not in [y["path"] for y in xs[:i]]]
        owner_roles = [{"path": wiki_ref(r), "title": kit.title(r), "from": "fix section"}
                       for r in (f["owner"]["roles"] if f["owner"] else [])]
        owner_roles += [{"path": wiki_ref(r["path"]), "title": r["title"], "from": "area owner"}
                        for r in f["owner_roles_from_areas"]]
        findings.append({
            "rank": rank, "path": wiki_ref(p), "title": f["title"], "description": f["description"],
            "severity": f["severity"], "effort": f["effort"], "score": sev_w * eff_w,
            "stages": [{"path": wiki_ref(s), "title": kit.title(s)} for s in f["stages"]],
            "areas": [{"path": wiki_ref(a["path"]), "title": a["title"]} for a in f["occurs_in"]],
            "heard_in": [{"id": q, "page": wiki_ref(kit.q[q]["page"]), "question": kit.q[q]["text"],
                          "answer": answers[q]["answer"], "evidence": answers[q]["evidence"]}
                         for q in heard[p]],
            "fix": evidence_lines(f["fix_summary"]),
            "owner": re.sub(r"^\s*Owners?(?: and snags?)?:\s*", "", f["owner"]["text"]) if f["owner"] else None,
            "owner_roles": dedupe(owner_roles),
            "watch_metrics": [{"path": wiki_ref(m["path"]), "title": m["title"]} for m in f["signalled_by"]],
            "proof_metrics": [{"path": wiki_ref(m["path"]), "title": m["title"]} for m in f["fix_verified_by"]],
            "templates": dedupe(templates), "cases": dedupe(cases),
            "leads_to": [{"path": wiki_ref(c), "title": kit.title(c), "found": c in heard} for c in f["causes"]],
            "caused_by_found": [{"path": wiki_ref(c), "title": kit.title(c)} for c in f["caused_by"] if c in heard],
            "notes": notes,
        })

    # 30/60/90: effort sets the starting window, adjusted along the wiki's causes DAG so a
    # downstream symptom is never scheduled ahead of an upstream root cause found in the same audit;
    # the 30-day list keeps at most MAX_30 fixes (upstream causes first).
    by_path = {fd["path"]: fd for fd in findings}
    prereqs = {fd["path"]: [u["path"] for u in fd["caused_by_found"]
                            if u["path"] in by_path and u["path"] != fd["path"]]
               for fd in findings}
    base_day = {fd["path"]: BUCKET_BY_EFFORT.get(fd["effort"], 90) for fd in findings}
    day_of = dict(base_day)

    def _relax_causal_days():
        for _ in range(len(findings)):
            changed = False
            for fd in findings:
                p = fd["path"]
                for u in prereqs[p]:
                    if day_of[u] > day_of[p]:
                        day_of[p] = day_of[u]
                        changed = True
            if not changed:
                break

    def _topo_order(items):
        item_by = {fd["path"]: fd for fd in items}
        in_deg = {p: 0 for p in item_by}
        children = {p: [] for p in item_by}
        for p in item_by:
            for u in prereqs[p]:
                if u in item_by:
                    in_deg[p] += 1
                    children[u].append(p)
        ready = sorted([p for p, d in in_deg.items() if d == 0], key=lambda p: item_by[p]["rank"])
        ordered = []
        while ready:
            p = ready.pop(0)
            ordered.append(item_by[p])
            for c in children[p]:
                in_deg[c] -= 1
                if in_deg[c] == 0:
                    ready.append(c)
                    ready.sort(key=lambda x: item_by[x]["rank"])
        if len(ordered) < len(items):
            seen = {fd["path"] for fd in ordered}
            ordered += sorted([fd for fd in items if fd["path"] not in seen], key=lambda fd: fd["rank"])
        return ordered

    _relax_causal_days()
    day30 = _topo_order([fd for fd in findings if day_of[fd["path"]] == 30])
    for fd in day30[MAX_30:]:
        day_of[fd["path"]] = 60
    _relax_causal_days()
    buckets = {d: _topo_order([fd for fd in findings if day_of[fd["path"]] == d]) for d in (30, 60, 90)}

    watch, proof = [], []
    for fd in findings:
        watch += [m for m in fd["watch_metrics"] if m not in watch]
        proof += [m for m in fd["proof_metrics"] if m not in proof]
    phases = []
    unit = (profile.get("revenue_unit") or "").strip()
    high_first = sorted(findings, key=lambda fd: (-SEV_W.get(fd["severity"], 1), fd["rank"]))
    found_by_slug = {slug(fd["path"]): fd["rank"] for fd in findings}
    for day, label in ((30, "Days 1-30"), (60, "Days 31-60"), (90, "Days 61-90")):
        steps = []
        if day == 30 and findings:
            n_high = sum(1 for fd in findings if fd["severity"] == "high")
            steps.append({
                "action": "Size the findings before fixing them: beside each one%s write what it is worth%s, how many customers or deals it "
                          "touches, the next deadline it could hurt (a renewal, a quarter end, an audit) and the name of the one person who "
                          "answers for it. Then move up any finding whose deadline comes before its place in this plan" % (
                              ", the high ones first," if 0 < n_high < len(findings) else "", " in %s" % unit if unit else ""),
                "accountable": "RevOps leader", "due": day_text(SIZING_DUE, as_of), "sizes": [fd["rank"] for fd in high_first]})
        if day == 30 and (watch or proof):
            steps.append({"action": "Take a baseline of the signal metrics and of the metrics that prove each fix, before "
                                    "changing anything",
                          "metrics": watch + [m for m in proof if m not in watch],
                          "accountable": "RevOps leader", "due": day_text(SIZING_DUE, as_of)})
        for fd in buckets[day]:
            first = fd["fix"][0]["text"] if fd["fix"] else "See the Fix section of the page"
            step = {"finding": fd["title"], "rank": fd["rank"], "action": first,
                    "owner": fd["owner"] or ", ".join(r["title"] for r in fd["owner_roles"]) or
                    "not stated in the wiki", "page": fd["path"],
                    "done_when": [m["title"] for m in fd["proof_metrics"]] or ["not in wiki"],
                    "accountable": accountable_role(fd["owner"], [x["title"] for x in fd["owner_roles"]]),
                    "due": day_text(day, as_of), "check_on": day_text(day + CHECK_AFTER, as_of),
                    "measured_on": [{"metric": m["title"], "group": METRIC_GROUP.get(slug(m["path"]))} for m in fd["proof_metrics"]]}
            undefined = sorted({found_by_slug[DEFINED_BY[slug(m["path"])]] for m in fd["proof_metrics"]
                                if DEFINED_BY.get(slug(m["path"])) in found_by_slug} - {fd["rank"]})
            if undefined:
                step["needs_definition_from"] = undefined
            ps = prereqs[fd["path"]]
            if ps:
                step["prerequisites"] = [
                    {"rank": by_path[u]["rank"], "finding": by_path[u]["title"], "page": u}
                    for u in sorted(ps, key=lambda x: by_path[x]["rank"])
                ]
                if day > base_day[fd["path"]]:
                    step["deferred_for_prerequisite"] = True
                    step["effort_window"] = WINDOW_LABEL[base_day[fd["path"]]]
            steps.append(step)
        if day == 90:
            steps.append({"action": "Re-score maturity with the same rubric and read the proof metrics "
                                    "against the baseline from the first week", "metrics": proof})
        phase = {"window": label, "steps": steps}
        lower = [fd for fd in buckets[day] if fd["severity"] != "high"]
        later = [fd for d in (60, 90) if d > day for fd in buckets[d] if fd["severity"] == "high"]
        if lower and later:
            phase["why_lower_first"] = {"lower": [fd["rank"] for fd in lower], "high_later": [fd["rank"] for fd in later],
                                        "reason": why_lower_first(lower, later, prereqs)}
        phases.append(phase)

    # maturity by area and stage
    areas, conflicts = [], []
    for t in kit.data["topics"]:
        if t["kind"] != "area" or (scope and t["stage"] not in scoped_stages):
            continue
        m = maturity.get(t["path"])
        lvl = m["level"] if m else None
        rub = {r["level"]: r for r in t["rubric"]}
        areas.append({
            "path": wiki_ref(t["path"]), "title": t["title"], "code": t["code"],
            "stage": t["stage"], "level": lvl,
            "level_name": rub[lvl]["name"] if lvl is not None and lvl in rub else None,
            "observed": rub[lvl]["text"] if lvl is not None and lvl in rub else None,
            "next": rub[lvl + 1]["text"] if lvl is not None and lvl + 1 in rub else None,
            "auditor_evidence": m["evidence"] if m else "",
            "findings": [fd["title"] for fd in findings
                         if wiki_ref(t["path"]) in [a["path"] for a in fd["areas"]]],
        })
        here = wiki_ref(t["path"])                                      # it belongs to the area, or was heard in its interview
        against = [fd for fd in findings if fd["severity"] == "high" and here in
                   [a["path"] for a in fd["areas"]] + [h["page"] for h in fd["heard_in"]]]
        if lvl is not None and lvl >= CONFLICT_LEVEL and against:
            conflicts.append({"area": t["title"], "level": lvl, "level_name": areas[-1]["level_name"],
                              "observed": areas[-1]["observed"], "findings": [
                                  {"rank": fd["rank"], "finding": fd["title"],
                                   "heard": fd["heard_in"][0]["answer"] if fd["heard_in"] else ""} for fd in against]})
    stages = []
    for s in kit.data["stages"]:
        if s["path"] not in scoped_stages:
            continue
        scored = [a for a in areas if a["stage"] == s["path"] and a["level"] is not None]
        topics = [t for t in kit.data["topics"] if t["stage"] == s["path"]]
        unscored = [a["title"] for a in areas if a["stage"] == s["path"] and a["level"] is None]
        stage_findings = [fd["title"] for fd in findings
                          if wiki_ref(s["path"]) in [x["path"] for x in fd["stages"]]]
        lv = [a["level"] for a in scored]
        stages.append({
            "path": wiki_ref(s["path"]), "title": s["title"], "order": s["order"],
            "areas_scored": len(scored),
            "mean_level": round(sum(lv) / len(lv), 1) if lv else None,
            "lowest_level": min(lv) if lv else None,
            "not_scored": unscored + [t["title"] for t in topics if t["kind"] == "connective"],
            "findings": len(stage_findings),
        })

    asked = [p for p in plan if p["status"] == "ask"]
    unanswered = [p["id"] for p in asked if p["id"] not in answers]
    sev_count = {}
    for fd in findings:
        sev_count[fd["severity"] or "unset"] = sev_count.get(fd["severity"] or "unset", 0) + 1
    report = {
        "company": profile.get("company") or "the company",
        "as_of": as_of,
        "scope": sorted(scope) if scope else "all stages",
        "profile": sorted(kit.title(s) for s in segs),
        "kit_counts": kit.data["counts"],
        "coverage": {"planned": len(asked), "skipped": len(plan) - len(asked),
                     "answered": len(answers), "planned_unanswered": unanswered},
        "severity_counts": sev_count,
        "stages": stages, "areas": areas, "level_conflicts": conflicts, "findings": findings,
        "calendar": calendar_lines(profile, as_of), "plan_30_60_90": phases,
        "warnings": warnings,
        "ranking_rule": "pack default: score = severity weight (high 3, medium 2, low 1) x effort weight "
                        "(S 3, M 2, L 1); ties broken by downstream failures caused, then times heard, "
                        "then page path",
    }
    report["missing_pages"] = missing_pages(report)
    return report


def why_lower_first(lower, later, prereqs):
    """Why less severe fixes start before high ones: how long each takes, or that a high one follows from them."""
    late = {fd["path"] for fd in later}
    causes = [fd["rank"] for fd in lower if any(fd["path"] in prereqs[p] for p in late)]
    big, small = [fd["rank"] for fd in later if fd["effort"] != "S"], [fd["rank"] for fd in later if fd["effort"] == "S"]
    out = []
    if causes:
        out.append("%s %s of a high finding and has to be fixed before it" % (ranks(causes), "is a cause" if len(causes) == 1 else "are causes"))
    if big:
        out.append("%s %s longer (effort %s)" % (ranks(big), "takes" if len(big) == 1 else "take", " or ".join(
            sorted({fd["effort"] or "not set" for fd in later if fd["effort"] != "S"}, key="SML".find))))
    if small:
        out.append("%s %s for the fix of its own cause or for room in the first 30 days" % (ranks(small), "waits" if len(small) == 1 else "wait"))
    return "; ".join(out)


def cited_paths(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from cited_paths(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from cited_paths(v)
    elif isinstance(obj, str):
        yield from CITED_RE.findall(obj)


WIKI_ROOT_FOR_CHECK = [DEFAULT_WIKI]


def missing_pages(report):
    base = os.path.dirname(os.path.dirname(WIKI_ROOT_FOR_CHECK[0]))
    return sorted({p for p in cited_paths(report) if not os.path.exists(os.path.join(base, p))})


# ---------------------------------------------------------------- what the report leaves open

def shared_owner(owner):
    """True when the page names more than one role for the fix, so nobody in particular answers for it."""
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", owner or "")
    return bool(re.search(r"\b(?:and|or|with)\b|[,;/]", text.strip().rstrip(".")))


def to_settle(report):
    """What has to be settled before anyone acts on the findings: read off the report itself, never invented."""
    window = {st["rank"]: ph["window"] for ph in report["plan_30_60_90"] for st in ph["steps"] if "finding" in st}
    first = report["plan_30_60_90"][0]["window"]
    rows = []
    for fd in report["findings"]:
        rows.append({"rank": fd["rank"], "finding": fd["title"], "window": window.get(fd["rank"]),
                     "owner": fd["owner"] or ", ".join(x["title"] for x in fd["owner_roles"]) or None,
                     "accountable": accountable_role(fd["owner"], [x["title"] for x in fd["owner_roles"]]),
                     "shared_owner": shared_owner(fd["owner"]) if fd["owner"] else len(fd["owner_roles"]) > 1,
                     "answers": sum(1 for h in fd["heard_in"] if not (h["answer"] or "").startswith("From the data:")),
                     "severity": fd["severity"], "data_rows": len(fd.get("skill_evidence") or []),
                     "proof_metrics": [m["title"] for m in fd["proof_metrics"]],
                     "other_kind_of_company": any("the wiki scopes this failure to" in n for n in fd["notes"])})
    sev = {fd["rank"]: fd["severity"] for fd in report["findings"]}
    late_high = [x["rank"] for x in rows if sev[x["rank"]] == "high" and x["window"] != first]
    early_lower = [x["rank"] for x in rows if sev[x["rank"]] != "high" and x["window"] == first] if late_high else []
    proof = []
    for x in rows:
        proof += [m for m in x["proof_metrics"] if m not in proof]
    return {"actions": rows, "waiting_high": late_high if early_lower else [], "earlier_lower": early_lower,
            "proof_metrics": proof, "single_answer": [x["rank"] for x in rows if x["answers"] == 1 and not x["data_rows"]]}


def ranks(xs):
    return ", ".join("#%d" % x for x in xs)


def render_to_settle_md(r):
    s, c = r.get("to_settle") or to_settle(r), r["coverage"]
    rows = s["actions"]
    if not rows:
        return ""
    n = len(rows)
    some = lambda k, word="findings": "%d of %d %s" % (k, n, word if n != 1 else word.rstrip("s"))  # noqa: E731
    shared = [x for x in rows if x["shared_owner"]]
    out = ["\n## Before anyone acts: what is still to be settled\n\n"
           "This report says what is wrong and in what order to look at it. It can't settle the following: the first step of the "
           "plan below does.\n\n"]
    out.append("- **Who answers for each action.** The owners are roles from the wiki, not people in this company"
               + ("; %d of %d name more than one role, so the plan picks one to answer for the fix: the first the wiki names" % (
                   len(shared), n) if shared else "")
               + ". For every action name one person in that role and the first deliverable; the plan gives the date it is due.\n")
    line = ("- **What it is worth.** The order comes from severity and effort: no answer so far gives the money, the "
            "customers or the deadline behind a finding")
    if s["waiting_high"]:
        level = " or ".join(sorted({x["severity"] or "unrated" for x in rows if x["rank"] in s["earlier_lower"]}, reverse=True))
        line += ", so %s (%s severity) %s in the first 30 days while %s (high) %s" % (
            ranks(s["earlier_lower"]), level, "starts" if len(s["earlier_lower"]) == 1 else "start", ranks(s["waiting_high"]),
            "waits" if len(s["waiting_high"]) == 1 else "wait")
    out.append(line + ". Change the order once the plan's first step has put a figure and a deadline beside each.\n")
    none = [x["rank"] for x in rows if not x["proof_metrics"]]
    k = len(s["proof_metrics"])
    out.append("- **How you will know it worked.** "
               + ("%d metric%s the fix%s. The plan says who or what each is measured on and when to check it. Each "
                  "still needs today's value and a target, written down before anything changes." % (k, "s prove" if k != 1 else " proves", "es" if n != 1 else "") if k else "")
               + (" No metric is named for %s: choose one." % ranks(none) if none else "") + "\n")
    one = s["single_answer"]
    out.append("- **How much it rests on.** %d of %d planned questions were answered, and %s on a single answer%s. Ask a second "
               "person, or check the records, before spending money on one of those.\n" % (
                   c["answered"], c["planned"], some(len(one)) + (" rests" if len(one) == 1 else " rest") if one
                   else "no finding rests", " (%s)" % ranks(one) if one else ""))
    other = [x["rank"] for x in rows if x["other_kind_of_company"]]
    if other:
        out.append("- **Whether it applies here.** The wiki describes %s for another kind of company. Confirm the fix fits this one.\n"
                   % ranks(other))
    out.append("\n| # | Finding | Starts | Who answers for it | To prove it, baseline | Rests on |\n|---|---|---|---|---|---|\n")
    for x in rows:
        rests = ", ".join(["%d answer%s" % (x["answers"], "" if x["answers"] == 1 else "s")] * bool(x["answers"] or not x["data_rows"])
                          + ["%d row%s in your data" % (x["data_rows"], "" if x["data_rows"] == 1 else "s")] * bool(x["data_rows"]))
        owner = x["accountable"] or "nobody named"
        out.append("| %d | %s | %s | %s | %s | %s |\n" % (
            x["rank"], md_cell(x["finding"]), x["window"], md_cell(owner),
            md_cell(", ".join(x["proof_metrics"])) or "none named", rests))
    return "".join(out)


# ---------------------------------------------------------------- words for the reader

REPORT_NAMES = {
    "revops-icp-scoring": "ICP scoring", "revops-lead-lifecycle": "lead lifecycle", "revops-marketing-performance": "marketing performance",
    "revops-stage-conversion": "deal journeys", "revops-pipeline-health-forecast": "pipeline and forecast", "revops-win-loss": "win/loss",
    "revops-deal-desk": "deal desk", "revops-cpq": "quoting", "revops-contract-extract": "contracts",
    "revops-billing-collections": "billing and collections", "revops-onboarding-support": "onboarding and support",
    "revops-renewals": "renewals", "revops-territories": "territories", "revops-quota-capacity": "quota and capacity",
    "revops-crm-data-audit": "CRM data audit", "revops-call-notes-to-crm": "call notes", "revops-board-deck-check": "board deck check",
    "revops-dashboards": "dashboards"}
RE_REPORT = re.compile(r"(?:skill-runs/)?(?<![\w-])(%s)(?![\w-])(/(?=[\w.-]+\.(?:csv|json|md)\b))?" % "|".join(
    sorted(map(re.escape, REPORT_NAMES), key=len, reverse=True)))


def reader_text(text):
    """The report for its reader: each analysis by its plain name, its files by their file name, no flags."""
    text = RE_REPORT.sub(lambda m: "" if m.group(2) else REPORT_NAMES[m.group(1)], text)
    text = re.sub(r"(?<![\w-])--([a-z][a-z-]+)", lambda m: "the %s input" % m.group(1).replace("-", " "), text)
    return re.sub(r"\b\w+\.py: (?:error: )?", "", text).replace("skill output: ", "").replace("skill evidence", "data")


def short_answer(answer):
    """An answer in at most 200 characters, its names made plain first so a cut can't leave half of one."""
    text = reader_text(answer)
    return text if len(text) <= 200 else text[:197] + "..."


def reader_reason(reason):
    """Why an analysis gave nothing, without the parts only the person running it can use."""
    for start, words in (("skill missing", "not available for this audit; its questions stay in the interview"),
                         ("no unattended analysis command", "needs a person to run it; its questions stay in the interview"),
                         ("not run unattended", "needs a person to run it; its questions stay in the interview"),
                         ("runtime ", "could not be run here; its questions stay in the interview"), ("usage:", "stopped with an error")):
        if reason.startswith(start):
            return words
    return re.sub(r"^no output from this skill", "not supplied", reason)


# ---------------------------------------------------------------- render

def ev_text(step):
    t = step["text"]
    if step["unsourced"]:
        t += " *(unsourced in the wiki: treat as a hypothesis)*"
    return t


def role_text(st):
    """The one role, then the wiki's own split when it names more than that role."""
    if not st["accountable"]:
        return "nobody named; choose one person"
    owner = re.split(r"\. (?=[A-Z])", re.sub(r"\[[^\]]*\]|\s*\([^)]*\.md\)", "", st["owner"]))[0].rstrip(". ")
    return "the %s" % st["accountable"] + (" (the wiki's split: %s)" % owner if shared_owner(owner) else "")


def proof_text(st):
    """What shows the fix worked: each metric, who or what it is measured on, against the baseline, on a date."""
    if not st["measured_on"]:
        return "No metric is named: choose one, and take its value before the change."
    out = "Proof: %s, against the baseline, on %s." % ("; ".join(
        m["metric"] + (" measured on %s" % m["group"] if m["group"] else " (the group is on the metric's page)") for m in st["measured_on"]),
        st["check_on"])
    if st.get("needs_definition_from"):
        out += " Agree how the win rate is counted first (%s)." % ranks(st["needs_definition_from"])
    return out


def md_cell(s):
    return (s or "").replace("|", "/").replace("\n", " ")


def render_plan_md(kit, profile, segs, plan):
    out = ["# RevOps audit plan: %s\n\n" % (profile.get("company") or "the company"),
           "Profile: %s.\n\n" % (", ".join(sorted(kit.title(s) for s in segs)) or "none given")]
    asked = [p for p in plan if p["status"] == "ask"]
    out.append("%d questions to ask, %d skipped for this profile. Questions come from the wiki; "
               "each line names the page that owns it. Mark a failure mode as heard only when the "
               "answer or the evidence shows it.\n" % (len(asked), len(plan) - len(asked)))
    cur_stage, cur_page = None, None
    for p in asked:
        q = kit.q[p["id"]]
        if p["stage"] != cur_stage:
            st = kit.stage.get(p["stage"], {"order": "?", "title": "No stage"})
            out.append("\n## %s. %s\n" % (st["order"], st["title"]))
            cur_stage, cur_page = p["stage"], None
        if p["page"] != cur_page:
            out.append("\n### %s\n\nPage: `%s`\n\n" % (kit.title(p["page"]), wiki_ref(p["page"])))
            cur_page = p["page"]
        out.append("- **%s** %s\n" % (q["id"], q["text"]))
        if q["listen_for"]:
            out.append("  - Listen for: %s\n" % "; ".join(
                "%s (`%s`)" % (kit.title(f), os.path.basename(f)[:-3]) for f in q["listen_for"]))
        if q["follow_up"]:
            out.append("  - Follow-up: %s\n" % q["follow_up"])
        for n in p["notes"]:
            out.append("  - Note: %s\n" % n)
    skipped = [p for p in plan if p["status"] == "skip"]
    if skipped:
        out.append("\n## Skipped\n\n| Question | Why |\n|---|---|\n")
        for p in skipped:
            out.append("| %s | %s |\n" % (p["id"], md_cell("; ".join(p["reasons"]))))
    return "".join(out)


def render_report_md(r):
    out = ["# RevOps audit: %s\n\n" % r["company"]]
    if r["as_of"]:
        out.append("As of %s. " % r["as_of"])
    out.append("Profile: %s.\n\n" % (", ".join(r["profile"]) or "none given"))
    out.append("Every finding cites the wiki page it comes from. Brackets after a statement give the "
               "wiki's footnote id and evidence label (`standard`, `filing`, `research`, `survey`, "
               "`company`, `practitioner`, `vendor`, `operator`, `pack-default`). Statements marked "
               "unsourced are hypotheses, not established fact. Maturity levels are the auditor's "
               "judgement against the wiki's rubric.\n\n")
    c = r["coverage"]
    sev = r["severity_counts"]
    out.append("## Summary\n\n")
    out.append("- %d questions planned for this profile, %d answered, %d planned but unanswered.\n"
               % (c["planned"], c["answered"], len(c["planned_unanswered"])))
    out.append("- %d failure modes found: %s.\n" % (len(r["findings"]), ", ".join(
        "%d %s" % (sev[k], k) for k in ("high", "medium", "low", "unset") if k in sev) or "none"))
    first = [st for st in r["plan_30_60_90"][0]["steps"] if "finding" in st]
    for st in first:
        out.append("- First 30 days: **#%d %s**, `%s`.\n" % (st["rank"], st["finding"], st["page"]))
    out.append(render_to_settle_md(r))
    out.append("\n## Maturity by stage\n\n| Stage | Areas scored | Mean level | Lowest | Findings | Not scored |\n"
               "|---|---|---|---|---|---|\n")
    for s in r["stages"]:
        out.append("| %d. %s | %d | %s | %s | %d | %s |\n" % (
            s["order"], s["title"], s["areas_scored"],
            "n/a" if s["mean_level"] is None else s["mean_level"],
            "n/a" if s["lowest_level"] is None else s["lowest_level"], s["findings"],
            md_cell(", ".join(s["not_scored"])) or "-"))
    if sum(s["findings"] for s in r["stages"]) > len(r["findings"]):
        out.append("\nA finding that touches several stages is counted in each, so the Findings column adds up to more than %d.\n"
                   % len(r["findings"]))
    out.append("\nConnective topics have no maturity rubric in the wiki, so they are judged by their "
               "findings only and never scored 0.\n")
    out.append("\n## Maturity by area\n\n| Area | Level | What the rubric says at this level | "
               "To reach the next level | Page |\n|---|---|---|---|---|\n")
    for a in r["areas"]:
        if a["level"] is None:
            out.append("| %s | not scored | | | `%s` |\n" % (a["title"], a["path"]))
            continue
        out.append("| %s | %d %s | %s | %s | `%s` |\n" % (
            a["title"], a["level"], a["level_name"], md_cell(a["observed"]),
            md_cell(a["next"]) or "top level", a["path"]))
    if r["level_conflicts"]:
        out.append("\n### Levels to check against a high finding\n\nThese areas are scored %d or higher although a high finding sits in the same "
                   "area. Both can hold, for example for different teams, but where the answer contradicts what the level says, one of them is "
                   "wrong. The fact that settles it: in the last 10 records the finding concerns [pack default], how many show it? If most do, "
                   "lower the level; if few do, the finding is an exception.\n\n" % CONFLICT_LEVEL)
        for x in r["level_conflicts"]:
            out.append("- **%s**, level %d %s: \"%s\" Against it: %s.\n" % (
                x["area"], x["level"], x["level_name"] or "", re.sub(r"\[[^\]]*\]", "", x["observed"] or "").strip(), "; ".join(
                    "#%d %s%s" % (f["rank"], f["finding"], " (heard: \"%s\")" % short_answer(f["heard"]) if f["heard"] else "")
                    for f in x["findings"])))
    out.append("\n## Findings, ranked\n\n%s%s.\n" % (r["ranking_rule"][0].upper(), r["ranking_rule"][1:]))
    for fd in r["findings"]:
        out.append("\n### %d. %s\n\n" % (fd["rank"], fd["title"]))
        out.append("Severity %s, effort %s, score %d. Page: `%s`. Area: %s.\n\n" % (
            fd["severity"], fd["effort"], fd["score"], fd["path"],
            ", ".join("%s (`%s`)" % (a["title"], a["path"]) for a in fd["areas"]) or "none"))
        out.append("%s\n\n" % fd["description"])
        for h in fd["heard_in"]:
            ans = short_answer(h["answer"])
            out.append("- Heard in **%s** (`%s`): \"%s\"%s\n" % (
                h["id"], h["page"], ans, (" Evidence: %s." % h["evidence"]) if h["evidence"] else ""))
        for st in fd["fix"]:
            out.append("- Fix: %s\n" % ev_text(st))
        out.append("- Owner: %s\n" % (fd["owner"] or "not stated on the failure-mode page"))
        if fd["owner_roles"]:
            out.append("- Owner roles: %s\n" % ", ".join(
                "%s (`%s`, %s)" % (x["title"], x["path"], x["from"]) for x in fd["owner_roles"]))
        out.append("- Metric to watch: %s\n" % (", ".join(
            "%s (`%s`)" % (m["title"], m["path"]) for m in fd["watch_metrics"]) or "not in wiki"))
        out.append("- Metric that proves the fix: %s\n" % (", ".join(
            "%s (`%s`)" % (m["title"], m["path"]) for m in fd["proof_metrics"]) or "not in wiki"))
        if fd["templates"]:
            out.append("- Templates: %s\n" % ", ".join(
                "%s (`%s`%s)" % (t["title"], t["path"], "" if t["scope"] == "fix" else ", for the area")
                for t in fd["templates"]))
        if fd["cases"]:
            out.append("- Cases: %s\n" % ", ".join(
                "%s (`%s`%s)" % (t["title"], t["path"], "" if t["scope"] == "failure mode" else ", for the area")
                for t in fd["cases"]))
        if fd["leads_to"]:
            out.append("- Left alone, leads to: %s\n" % ", ".join(
                "%s%s" % (x["title"], " (also found)" if x["found"] else "") for x in fd["leads_to"]))
        for n in fd["notes"]:
            out.append("- Note: %s\n" % n)
    out.append("\n## 30/60/90-day plan\n\nPack default: effort sets the starting window (S in 30 days, M in 60, L in 90), "
               "adjusted along the wiki's causal links so a downstream symptom never runs ahead of an upstream root "
               "cause found in the same audit; the first 30 days hold at most %d fixes, the rest move to days 31-60. "
               "One role answers for each fix: the first the wiki names, with a team read as the person who leads it. A fix is due at the "
               "end of its window and checked %d days later.\n" % (MAX_30, CHECK_AFTER))
    if r["findings"] and r["calendar"]:
        out.append("\n%s\n" % " ".join(r["calendar"]))
    for ph in r["plan_30_60_90"]:
        out.append("\n### %s\n\n" % ph["window"])
        if not ph["steps"]:
            out.append("- Nothing scheduled.\n")
        why = ph.get("why_lower_first")
        if why:
            out.append("Why %s %s before %s (high): %s. If the first step shows that a high one can't wait, swap them.\n\n" % (
                ranks(why["lower"]), "starts" if len(why["lower"]) == 1 else "start", ranks(why["high_later"]), why["reason"]))
        for st in ph["steps"]:
            if "finding" in st:
                dep = ""
                if st.get("prerequisites"):
                    names = ", ".join("#%d %s" % (x["rank"], x["finding"]) for x in st["prerequisites"])
                    if st.get("deferred_for_prerequisite"):
                        dep = " After: %s (deferred from %s)." % (names, st["effort_window"])
                    else:
                        dep = " After: %s." % names
                out.append("- **#%d %s.** %s%s Answers for it: %s. Due %s. %s (`%s`)\n" % (
                    st["rank"], st["finding"], st["action"], dep, role_text(st), st["due"], proof_text(st), st["page"]))
            elif "sizes" in st:
                out.append("- %s. Answers for it: the %s. Due %s.\n" % (st["action"], st["accountable"], st["due"]))
            else:
                out.append("- %s: %s.%s\n" % (st["action"], ", ".join(m["title"] for m in st["metrics"]) or "none", (
                    " Answers for it: the %s. Due %s." % (st["accountable"], st["due"])) if st.get("due") else ""))
    if c["planned_unanswered"]:
        out.append("\n## Planned but not answered\n\n%s\n\nThese areas are not assessed, which is not "
                   "the same as healthy.\n" % ", ".join(c["planned_unanswered"]))
    if r["warnings"] or r["missing_pages"]:
        out.append("\n## Warnings\n\n")
        for w in r["warnings"]:
            out.append("- %s\n" % w)
        for p in r["missing_pages"]:
            out.append("- cited page not found: `%s` (rebuild the kit)\n" % p)
    return "".join(out)


# ---------------------------------------------------------------- skill evidence

def merge_answers(kit, user, auto):
    """User answers win; answers from data fill the rest. Returns (answers, warnings)."""
    merged, warnings = dict(auto), []
    for qid, a in user.items():
        if qid in auto:
            missed = [p for p in auto[qid]["heard"] if p not in a["heard"]]
            if missed:
                warnings.append("%s: your answer is used, but the skill evidence also shows %s (%s)" % (
                    qid, ", ".join(os.path.basename(p)[:-3] for p in missed), reader_text(auto[qid]["evidence"])[:300]))
        merged[qid] = a
    return merged, warnings


def evidence_block(kit, registry, collected, auto, coverage, user, skill_plan=None, runs=None):
    """The skill-evidence part of plan.json / report.json."""
    reg = {s["name"]: s for s in registry["skills"]}
    plan_by = {e["skill"]: e for e in (skill_plan or [])}
    run_by = {r["skill"]: r for r in (runs or [])}
    skills = []
    for c in collected["skills"]:
        name = c["skill"]
        entry = {"skill": name, "output_dir": c["output_dir"], "present": c["present"],
                 "findings": c["findings"],
                 "questions_answered": sorted(q for q in auto if any(
                     x["skill"] == name and (x["hits"] or (x["ran"] and not auto[q]["heard"]))
                     for x in coverage.get(q, [])))}
        if name in plan_by:
            entry["status"] = plan_by[name]["status"]
            entry["reasons"] = plan_by[name]["reasons"]
            entry["inputs_found"] = plan_by[name]["inputs_found"]
        if name in run_by:
            entry["run"] = {k: v for k, v in run_by[name].items() if k != "skill"}
        if not c["present"]:
            mapped = sorted({q for x in reg[name].get("crosswalk", []) for q in x.get("questions", [])})
            entry["fallback"] = "no output from this skill; %s" % (
                "its questions (%s) stay in the interview" % ", ".join(mapped) if mapped
                else "it maps to no audit question")
        skills.append(entry)
    return {
        "registry": "references/skill-registry.json",
        "skills": skills,
        "answered_from_data": sorted(q for q in auto if q not in user),
        "overridden_by_answers": sorted(q for q in auto if q in user),
        "coverage": coverage,
        "interview_only": [{"failure_mode": "%s/failure-modes/%s.md" % (WIKI_PREFIX, x["failure_mode"]),
                            "reason": x["reason"]} for x in registry.get("interview_only", [])],
    }


def attach_skill_evidence(report, collected):
    by_fm = se.hits_by_failure_mode(collected)
    for fd in report["findings"]:
        fd["skill_evidence"] = by_fm.get(os.path.basename(fd["path"])[:-3], [])


def render_skills_md(block, heading=None):
    """The table of analyses: in plain words for the report, with the skills' names under `heading` for the plan."""
    if heading is None:
        out = ["\n## Evidence from your data\n\nEach analysis checks your exports for the failure modes in the wiki. A question is "
               "answered from data only when a check found something, or when every failure mode it listens for was checked and "
               "found clean. All other questions stay in the interview.\n\n| Analysis | Status | Findings | Questions answered "
               "from data | Notes |\n|---|---|---|---|---|\n"]
        say, none = reader_reason, "\nNo data can show these failure modes; ask about them in the interview:\n\n"
    else:
        out, say, none = None, str, "\nNo skill can evidence these failure modes; ask about them in the interview:\n\n"
    return _skills_table(block, heading, out, say, none)


def _skills_table(block, heading, out, say, none):
    out = out or ["\n%s\n\nRegistry: `%s`. Findings from each skill are mapped to wiki failure modes and "
           "audit questions there; a question is answered from data only when a mapped check found "
           "something, or when every failure mode it listens for was checked and the check shows it ran. "
           "Everything else stays in the interview.\n\n| Skill | Status | Findings | Questions answered from data | Notes |\n"
           "|---|---|---|---|---|\n" % (heading, block["registry"])]
    for s in block["skills"]:
        status = s.get("status") or ("output read" if s["present"] else "no output")
        if s.get("run"):
            status = "ran" if s["run"].get("ok") else "run failed"
        notes = "; ".join(dict.fromkeys(say(x) for x in s.get("reasons", [])))
        if s.get("run") and not s["run"].get("ok"):
            notes = (notes + "; " if notes else "") + say(s["run"].get("error", ""))
        if s.get("fallback") and not notes:
            notes = say(s["fallback"])
        out.append("| %s | %s | %d | %s | %s |\n" % (
            s["skill"], status, s["findings"], ", ".join(s["questions_answered"]) or "-", md_cell(notes) or "-"))
    if block["interview_only"]:
        out.append(none)
        for x in block["interview_only"]:
            out.append("- `%s`: %s\n" % (x["failure_mode"], x["reason"]))
    return "".join(out)


def cite_hits(hits, limit=se.MAX_CITED_ROWS):
    """Group hits by skill, file and check: 'skill `file` rows 3, 13 (check x)'."""
    groups = []
    for h in hits:
        key = (h["skill"], h["file"], h["check"])
        if not groups or groups[-1][0] != key:
            groups.append((key, []))
        groups[-1][1].append(h)
    out = []
    for (skill, f, check), hs in groups:
        rows = ["%s%s" % (h["row"], " (%s)" % h["ref"] if h.get("ref") else "") for h in hs[:limit]]
        more = " and %d more" % (len(hs) - limit) if len(hs) > limit else ""
        out.append("%s `%s` row%s %s%s (check %s)" % (skill, f, "s" if len(hs) > 1 else "",
                                                       ", ".join(rows), more, check))
    return "; ".join(out)


def add_evidence_to_report_md(text, report, block):
    """Insert skill evidence lines under each finding and the skills table before the 30/60/90 plan."""
    for fd in report["findings"]:
        if not fd.get("skill_evidence"):
            continue
        marker = "### %d. %s\n\n" % (fd["rank"], fd["title"])
        i = text.find(marker)
        if i < 0:
            continue
        next_sec = re.search(r"\n##+ ", text[i + len(marker):])
        sec_end = i + len(marker) + next_sec.start() if next_sec else len(text)
        j = text.find("- Fix:", i, sec_end)
        if j < 0:
            j = text.find("- Owner:", i, sec_end)
        if j < 0:
            j = sec_end
            line = "\n- In your data: %s" % cite_hits(fd["skill_evidence"])
        else:
            line = "- In your data: %s\n" % cite_hits(fd["skill_evidence"])
        text = text[:j] + line + text[j:]
    k = text.find("\n## 30/60/90-day plan")
    return text[:k] + render_skills_md(block) + text[k:] if k >= 0 else text + render_skills_md(block)


def render_skill_plan_md(skill_plan):
    out = ["\n## Skills to run\n\nFrom `references/skill-registry.json`. A skill runs when it is installed under "
           "the skills root and the data folder holds its required files (looked up in `<data>/<skill>/` first, "
           "then `<data>/`). When a skill can't run, its questions stay in the interview.\n\n"
           "| Skill | Status | Files found | Why not / missing optional files |\n|---|---|---|---|\n"]
    for e in skill_plan:
        why = "; ".join(e["reasons"]) or ("optional: " + ", ".join(e["optional_missing"]) if e["optional_missing"] else "-")
        out.append("| %s | %s | %s | %s |\n" % (e["skill"], e["status"], ", ".join(
            x["file"] for x in e["inputs_found"]) or "-", md_cell(why)))
    return "".join(out)


def render_plan_evidence_md(kit, md, plan, answers, from_data, block, skill_plan):
    """Move questions answered from data out of the interview list into their own section."""
    lines = md.split("\n")
    drop = set(from_data)
    out, skipping = [], False
    for ln in lines:
        m = re.match(r"^- \*\*([A-Z]{3}-Q\d{2})\*\* ", ln)
        if m:
            skipping = m.group(1) in drop
        elif not ln.startswith("  - "):
            skipping = False
        if not skipping:
            out.append(ln)
    md = "\n".join(out)
    asked = sum(1 for p in plan if p["status"] == "ask")
    md = re.sub(r"^\d+ questions to ask, ", "%d questions to ask (%d more answered from data, below), " % (
        asked - len(drop), len(drop)), md, count=1, flags=re.M)
    extra = []
    if skill_plan is not None:
        extra.append(render_skill_plan_md(se.public_plan(skill_plan)))
    if from_data:
        extra.append("\n## Answered from data\n\nConfirm these with the owner instead of asking them cold. "
                     "Each answer cites the skill output it comes from.\n\n")
        for q in from_data:
            a = answers[q]
            extra.append("- **%s** %s\n  - %s\n  - Heard: %s\n" % (
                q, kit.q[q]["text"], a["answer"],
                ", ".join(os.path.basename(h)[:-3] for h in a["heard"]) or "nothing (checked, clean)"))
    if "skills" in block:
        extra.append(render_skills_md(block, "## Skill evidence"))
    i = md.find("\n## Skipped\n")
    tail = "".join(extra)
    return md[:i] + tail + md[i:] if i >= 0 else md + tail


# ---------------------------------------------------------------- CLI

def write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--profile", required=True, help="company profile JSON")
    ap.add_argument("--answers", help="answers JSON (question ID -> answer, heard, maturity)")
    ap.add_argument("--plan", action="store_true", help="write the question plan instead of a report")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("--kit", default=DEFAULT_KIT)
    ap.add_argument("--wiki", default=DEFAULT_WIKI, help="wiki folder, used only to check cited pages exist")
    ap.add_argument("--as-of", help="audit date shown in the report (YYYY-MM-DD); passed to the skills it runs")
    ap.add_argument("--stages", help="audit only these stage numbers, e.g. 1,2 (default: all six)")
    ap.add_argument("--evidence", help="folder of sibling-skill output folders, one per skill name")
    ap.add_argument("--run-skills", action="store_true",
                    help="run the sibling skills the data supports, then use their findings")
    ap.add_argument("--skills-root", help="folder holding the sibling skills (default: $%s)" % se.SKILLS_ROOT_ENV)
    ap.add_argument("--data", help="folder of the company's export files for the sibling skills")
    ap.add_argument("--registry", default=se.DEFAULT_REGISTRY)
    ap.add_argument("--skill-timeout", type=int, default=se.DEFAULT_TIMEOUT, help="seconds per skill run")
    a = ap.parse_args(argv)
    skills_root = a.skills_root or os.environ.get(se.SKILLS_ROOT_ENV)
    if not a.plan and not a.answers and not a.evidence and not a.run_skills:
        ap.error("give --plan, or --answers, --evidence or --run-skills to score an audit")
    if a.evidence and a.run_skills:
        ap.error("give --evidence or --run-skills, not both")
    if a.run_skills and (not skills_root or not a.data):
        ap.error("--run-skills needs --skills-root (or $%s) and --data" % se.SKILLS_ROOT_ENV)
    if a.as_of and not re.match(r"^\d{4}-\d{2}-\d{2}$", a.as_of):
        ap.error("--as-of must be YYYY-MM-DD")
    scope = None
    if a.stages:
        try:
            scope = {int(x) for x in a.stages.split(",") if x.strip()}
        except ValueError:
            ap.error("--stages takes numbers 1-6, e.g. 1,2")
        if not scope or not scope <= {1, 2, 3, 4, 5, 6}:
            ap.error("--stages takes numbers 1-6, e.g. 1,2")
    WIKI_ROOT_FOR_CHECK[0] = os.path.abspath(a.wiki)
    use_skills = bool(a.evidence or a.run_skills or (a.plan and (skills_root and a.data)))
    try:
        kit = Kit(load_json(a.kit, "kit"))
        errors = []
        try:
            segs, axes, profile = read_profile(kit, load_json(a.profile, "profile"))
        except InputError as e:
            errors += e.errors
            segs, axes, profile = set(), set(), {}
        answers, maturity = {}, {}
        if a.answers:
            try:
                answers, maturity = read_answers(kit, load_json(a.answers, "answers"))
            except InputError as e:
                errors += e.errors
        registry = None
        if use_skills:
            registry = load_json(a.registry, "registry")
        if a.evidence and not os.path.isdir(a.evidence):
            errors.append("evidence: %s is not a folder" % a.evidence)
        if a.data and use_skills and not os.path.isdir(a.data):
            errors.append("data: %s is not a folder" % a.data)
        if errors:
            raise InputError(errors)
    except InputError as e:
        print(json.dumps({"ok": False, "errors": e.errors}, indent=2))
        return 2
    os.makedirs(a.out, exist_ok=True)

    block, skill_plan, runs, user_answers = None, None, None, answers
    if use_skills:
        base_plan = plan_questions(kit, segs, axes, profile, user_answers, scope)
        asked_ids = {p["id"] for p in base_plan if p["status"] == "ask"}
        if skills_root or a.data:
            skill_plan = se.plan_skills(registry, skills_root, a.data, scope, asked=asked_ids)
        collected = None
        if a.run_skills:
            runs = se.run_skills(registry, skill_plan, a.out, a.as_of, a.skill_timeout)
            ran = {r["skill"] for r in runs if r.get("ok")}
            collected = se.collect(registry, a.out, folder_for=lambda n: os.path.join(
                a.out, se.RUNS_DIR, n if n in ran else "__not_run__/" + n))
            for c in collected["skills"]:
                c["output_dir"] = "%s/%s" % (se.RUNS_DIR, c["skill"])
        elif a.evidence:
            collected = se.collect(registry, a.evidence)
        if collected is not None:
            auto, coverage = se.answers_from_evidence(kit.q, collected, asked_ids)
            answers, merge_warn = merge_answers(kit, user_answers, auto)
            # Propagate Skip if cascades from data-settled answers and drop any auto-only answers
            # that become skipped so they neither appear as answered nor trigger skipped warnings.
            for _ in range(len(kit.q) + 1):
                eff_plan = plan_questions(kit, segs, axes, profile, answers, scope)
                skipped_ids = {p["id"] for p in eff_plan if p["status"] == "skip"}
                dropped = [qid for qid in list(auto) if qid in skipped_ids and qid not in user_answers]
                if not dropped:
                    break
                for qid in dropped:
                    auto.pop(qid, None)
                    answers.pop(qid, None)
                    coverage.pop(qid, None)
            # What the data folder could have run belongs in a plan or a run. In a report on supplied outputs the reader only needs to
            # know which analyses weren't supplied.
            shown = skill_plan if (a.run_skills or a.plan) else None
            block = evidence_block(kit, registry, collected, auto, coverage, user_answers, shown and se.public_plan(shown), runs)
            block["warnings"] = merge_warn
        else:
            block = {"registry": "references/skill-registry.json", "skills_plan": se.public_plan(skill_plan)}

    if a.plan:
        plan = plan_questions(kit, segs, axes, profile, answers, scope)
        doc = {"company": profile.get("company") or "the company",
               "profile": sorted(kit.title(s) for s in segs),
               "questions": [dict(p, page=wiki_ref(p["page"]), stage=wiki_ref(p["stage"]) if p["stage"] else None,
                                  text=kit.q[p["id"]]["text"],
                                  listen_for=[os.path.basename(f)[:-3] for f in kit.q[p["id"]]["listen_for"]])
                             for p in plan]}
        md = render_plan_md(kit, profile, segs, plan)
        from_data = []
        if block is not None:
            from_data = [p["id"] for p in plan if p["status"] == "ask" and answers.get(p["id"], {}).get("from_data")]
            for q in doc["questions"]:
                if q["id"] in from_data:
                    q["answered_from_data"] = {"answer": answers[q["id"]]["answer"],
                                               "heard": [os.path.basename(h)[:-3] for h in answers[q["id"]]["heard"]]}
            if skill_plan is not None:
                block.setdefault("skills_plan", se.public_plan(skill_plan))
            doc["skills"] = block
            md = render_plan_evidence_md(kit, md, plan, answers, from_data, block, skill_plan)
        write(os.path.join(a.out, "plan.json"), json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
        write(os.path.join(a.out, "plan.md"), md)
        asked = sum(1 for p in plan if p["status"] == "ask")
        res = {"ok": True, "ask": asked - len(from_data), "skip": len(plan) - asked}
        if block is not None:
            res["answered_from_data"] = len(from_data)
            if skill_plan is not None:
                res["skills_to_run"] = [e["skill"] for e in skill_plan if e["status"] == "run"]
            if runs is not None:
                res["skills_ran"] = [r["skill"] for r in runs if r.get("ok")]
        res["files"] = ["plan.md", "plan.json"]
        print(json.dumps(res))
        return 0
    report = build_report(kit, segs, axes, profile, answers, maturity, a.as_of, scope)
    md = None
    if block is not None and "skills" in block:
        attach_skill_evidence(report, collected)
        report["skill_evidence"] = block
        report["warnings"] += block.get("warnings", [])
        report["to_settle"] = to_settle(report)
        md = reader_text(add_evidence_to_report_md(render_report_md(report), report, block))
        report["missing_pages"] = missing_pages(report)
    report.setdefault("to_settle", to_settle(report))
    write(os.path.join(a.out, "report.json"), json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    write(os.path.join(a.out, "report.md"), md if md is not None else render_report_md(report))
    res = {"ok": True, "findings": len(report["findings"]), "missing_pages": len(report["missing_pages"])}
    if block is not None and "skills" in block:
        res["answered_from_data"] = len(block["answered_from_data"])
        if runs is not None:
            res["skills_ran"] = [r["skill"] for r in runs if r.get("ok")]
            res["skills_failed"] = [r["skill"] for r in runs if not r.get("ok")]
    res["files"] = ["report.md", "report.json"]
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
