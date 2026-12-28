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
import audit_rules as rules  # noqa: E402
import skill_evidence as se  # noqa: E402
import case_match  # noqa: E402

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
MAX_FOR_PROFILE = 4   # pack default: lines per finding on what the wiki says for this company's segments
AXIS_ALIASES = case_match.AXIS_ALIASES   # one table, so the audit and wiki_query.py read a profile the same way
PROFILE_KEYS = {"company", "segments", "skip_questions", "notes", "fiscal_year_start_month", "revenue_unit",
                "schema_version", "facts", "data"}   # the intake's keys (schema/company-profile.schema.json); not read here
SIZING_DUE, CHECK_AFTER = 7, 30      # pack defaults: the sizing step is due on day 7; a fix is checked 30 days after it is due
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
    (r"product owner", "head of product"), (r"product", "head of product"), (r"finance", "finance leader"), (r"legal", "head of legal"),
    (r"billing operations", "billing operations lead"), (r"deal desk", "deal desk lead"),
    (r"CRO", "CRO"))]


# A role that is a different person for each meeting, deal or account can't answer for the fix as a whole.
MANY_PEOPLE = re.compile(r"^\s*(?:the |an? )?(?:(?:each|every)\b|[\w-]+(?:'s| of (?:each|every)) )", re.I)


def accountable_role(owner, area_roles=()):
    """The one role that answers for a fix, or None when neither the page nor its areas name one."""
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", owner or "").strip()
    text = ";".join(part for part in text.split(";") if not MANY_PEOPLE.match(part)).strip()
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
    "booking-accuracy": "won deals in the period, each checked against the signed paper",
    "capacity-coverage": "every seller's expected output after ramp and leavers, against the period's bookings target",
    "bookings-pace-to-plan": "credited bookings since the plan start, against the plan's phasing",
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
    "lost-deal-return-rate": "opportunities lost in the cohort, old enough for the return window",
    "metric-definition-coverage": "every metric shown in the latest leadership dashboards and decks",
    "net-revenue-retention": "customers who were paying 12 months earlier",
    "non-standard-deal-share": "won deals in the quarter",
    "onboarding-duration": "onboardings completed in the period",
    "opportunity-stage-conversion": "opportunities that entered each stage in the same period",
    "opportunity-win-rate": "opportunities closed in the period",
    "partner-credit-coverage": "won deals in the period with partner credit or a partner discount",
    "revenue-at-risk-by-feedback-theme": "accounts that raised each feedback theme, each once",
    "feature-gate-share": "accounts with a feature request in the period",
    "pipeline-coverage": "open pipeline due to close in the period, against the target still to win",
    "pipeline-per-sdr": "SDR-sourced opportunities accepted by an AE, per ramped SDR",
    "pqa-to-opportunity-rate": "accounts that passed the product-usage threshold in the period",
    "quota-attainment": "fully ramped sellers in seat for the whole period",
    "quote-data-integrity": "quotes created in the period, and opportunities at proposal stage or later",
    "recycled-lead-reactivation-rate": "leads moved to nurture or recycled in the same period",
    "renewal-opportunity-lead-time": "renewal opportunities, against each contract's end date",
    "security-review-cycle-time": "security reviews requested by buyers",
    "send-consent-coverage": "planned touches that need consent in the recipient's country",
    "sender-authentication-coverage": "domains that send email in bulk",
    "signed-plan-acknowledgement-rate": "sellers on the plan on its effective date",
    "sla-compliance-rate": "handed-over items whose time limit fell in the period",
    "sourced-pipeline-share": "opportunities created in the period, renewals left out",
    "stage-field-completeness": "opportunities in each stage",
    "suppression-compliance-rate": "sends in the period to addresses on the suppression list, checked against the deadline",
    "territory-potential-balance": "territories",
    "tickets-per-account-by-tier": "active accounts in each tier",
    "time-to-assignment": "leads ready to be routed in the period",
    "time-to-first-touch": "leads ready to be worked in the period",
    "time-to-provision": "won deals provisioned in the period",
    "time-to-value": "new customers who started in the period",
    "unbilled-usage-rate": "billable usage in the period, at contract rates",
    "won-without-provisioning": "won deals whose set-up time limit has passed",
}
OUTCOME_NOTE = {"stale-pipeline": "It can rise at first, while old dates are being corrected."}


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


def calendar_lines(profile, as_of, slugs=frozenset()):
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
                                ("the first step has to settle which unit the figures use (for example %s)" % rules.unit_examples(slugs), unit))
             if not there])))
    if unit:
        out.append("Figures are to be given in %s, the unit in the company profile." % unit.strip())
    out += [line for seg, line in rules.COUNT_APART if seg in slugs]
    return out


FIGURE = re.compile(r"(?<![\w-])(?!(?:19|20)\d\d\b)\d|\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|"
                    r"ninety|hundreds?|thousands?|dozen|half|a (?:third|quarter|fifth|tenth))\b", re.I)
NOT_AN_ANSWER = re.compile(r"\b(?:don't|do not|doesn't|not) (?:know|sure)\b|\bno idea\b|\bn/a\b", re.I)


def said(answer):
    """True for what a person said, not a line this audit wrote from a data check ("From the data: ... found 1")."""
    return not (answer or "").startswith("From the data:")


def clean(answers, q):
    """True when a person answered the question and the answer showed no failure. A data check that found nothing is no such answer: it
    looks at one thing, and the question asks about more."""
    a = answers.get(q)
    return bool(a and not a["heard"] and said(a["answer"]) and not NOT_AN_ANSWER.search(a["answer"]))


def as_found(description, heard_answers):
    """The wiki's general description, without its claim that nobody measures something when an answer gives the figure."""
    if any(said(a) and FIGURE.search(a) for a in heard_answers):
        return re.sub(r",? and nobody measures [^.,;]*", "", description)
    return description


def as_asked(text):
    """The question as the company heard it, without the bank's note to the auditor, such as "(Ask PLN-Q01 instead when ...)"."""
    return re.sub(r"\s*\([^()]*\b[A-Z]{2,4}-Q\d+[^()]*\)", "", text)


def fit_steps(steps, failure, slugs):
    """The fix steps in words that fit the company's business: each adapted step says so and drops the page's own sources."""
    new, out = rules.fitted(failure, slugs), []
    for i, st in enumerate(steps):
        if new and i < len(new) and new[i]:
            kind = rules.firm_kind(slugs)
            st = {"text": new[i], "unsourced": False, "evidence": [],
                  "adapted": "in words for %s" % rules.FIRM[kind] if kind != "other" else "in general words"}
        out.append(st)
    name, at, segments, example = rules.PAID_BY_USE
    if failure == name and segments & slugs and rules.firm_kind(slugs) == "other" and at < len(out):
        out[at] = dict(out[at], text="%s %s" % (out[at]["text"].rstrip(), example))
    also = rules.second_stream(failure, slugs)
    if also and out:
        out[0] = dict(out[0], text="%s %s" % (out[0]["text"].rstrip(), also))
    return out


def settle_fact(failure):
    """What to count to see which of two statements is right."""
    share, group = rules.FIRST_PROOF.get(failure, (None, None))
    return "count the %s, among %s" % (share, group) if share else "look at the last ten records the finding is about"


HIGH_LEVEL = 4                        # the top level: a high finding in the same area needs explaining [pack default]


def level_conflicts(kit, maturity, answers, findings, scoped_stages):
    """Maturity levels whose own words clash with an answer or a finding on the same practice."""
    by_slug, out = {slug(fd["path"]): fd for fd in findings}, []
    for t in kit.data["topics"]:
        m = maturity.get(t["path"]) if t["kind"] == "area" and t["stage"] in scoped_stages else None
        if not m:
            continue
        rub, rows = {r["level"]: r for r in t["rubric"]}, {}
        for code, level, words, kind, failures, wording, asked in rules.LEVEL_CLAIMS:
            if code != t["code"] or not {
                    rules.HAS: level <= m["level"], rules.LACKS: level >= m["level"], rules.NOTHING: level == m["level"]}[kind]:
                continue
            for f in failures:
                fd, row = by_slug.get(f), None
                if kind == rules.LACKS:
                    ok = [q for q in rules.PRACTICE.get(f, ()) if not fd and clean(answers, q)
                          and (not wording or wording.search(answers[q]["answer"]))]
                    if ok:
                        row = {"question": ok[0], "asked": as_asked(kit.q[ok[0]]["text"]), "answer": answers[ok[0]]["answer"]}
                elif fd:
                    heard = [h for h in fd["heard_in"] if (not asked or h["id"] in asked) and (not wording or wording.search(h["answer"]))]
                    if heard:
                        row = {"rank": fd["rank"], "finding": fd["title"], "question": heard[0]["id"], "answer": heard[0]["answer"]}
                used = [x["question"] for key, xs in rows.items() for x in xs if kind == rules.LACKS or key == (level, words)]
                if row and row["question"] not in used:
                    rows.setdefault((level, words), []).append(dict(row, settle=settle_fact(f)))
        # The top level over a high finding in the same area is a clash even where no line of the rubric names the practice.
        told = {a.get("rank") for xs in rows.values() for a in xs}
        for fd in findings:
            if (m["level"] >= HIGH_LEVEL and fd["severity"] == "high" and fd["rank"] not in told
                    and wiki_ref(t["path"]) in [a["path"] for a in fd["areas"]]):
                rows.setdefault((m["level"], None), []).append({
                    "rank": fd["rank"], "finding": fd["title"], "question": fd["heard_in"][0]["id"],
                    "answer": fd["heard_in"][0]["answer"], "settle": settle_fact(slug(fd["path"]))})
        for (level, words), against in rows.items():
            out.append({"area": t["title"], "level": m["level"], "level_name": rub[m["level"]]["name"] if m["level"] in rub else None,
                        "says": words, "says_level": level, "against": against})
    return out


def answer_conflicts(kit, answers, findings):
    """A failure heard in one answer while another answer about the same practice was clean."""
    out = []
    for fd in findings:
        f = slug(fd["path"])
        heard = {h["id"] for h in fd["heard_in"]}
        for q in rules.PRACTICE.get(f, ()):
            if q not in heard and clean(answers, q):
                out.append({"rank": fd["rank"], "finding": fd["title"], "answer": fd["heard_in"][0]["answer"],
                            "other_question": q, "other_asked": as_asked(kit.q[q]["text"]), "other_answer": answers[q]["answer"], "settle": settle_fact(f)})
                break
    return out


def tailor_cases(kit, client, cases):
    """Order a finding's cases for this company: the closest one or two by profile first, each with why it
    applies and what differs (from the case's "How it transfers"), then the rest as further reading. With
    no profile, or no case sharing an axis with it, the wiki's order stays and nothing is called closest."""
    info = kit.data.get("cases", {})
    titles = {s["slug"]: s["title"] for s in kit.data["segments"]}
    key = lambda c: c["path"][len(WIKI_PREFIX):]                       # references/wiki/cases/x.md -> /cases/x.md
    pool = [dict(c, profile=info.get(key(c), {}).get("profile", {}),
                 transfer=info.get(key(c), {}).get("transfer", {})) for c in cases]
    closest, rest = case_match.split(client, pool)
    out = []
    for c in closest:
        out.append({"path": c["path"], "title": c["title"], "scope": c["scope"], "closest": True,
                    "match": c["score"], "case_profile": case_match.describe(c["profile"], titles),
                    "why": case_match.why_line(c, titles), "differs": case_match.differs_line(c, titles)})
    for c in rest:
        out.append({"path": c["path"], "title": c["title"], "scope": c["scope"], "closest": False,
                    "case_profile": case_match.describe(c["profile"], titles)})
    return out


def build_report(kit, segs, axes, profile, answers, maturity, as_of=None, scope=None):
    plan = plan_questions(kit, segs, axes, profile, answers, scope)
    slugs = {slug(x) for x in segs}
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

    client = {}
    for p in segs:
        client.setdefault(kit.seg[p]["axis"], set()).add(kit.seg[p]["slug"])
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
        fix = fit_steps(evidence_lines(f["fix_summary"]), slug(p), slugs)
        templates = [{"path": wiki_ref(t["path"]), "title": t["title"], "scope": "fix"} for t in f["templates"]]
        cases = [{"path": wiki_ref(c["path"]), "title": c["title"], "scope": "failure mode"} for c in f["cases"]]
        area_paths = [a["path"] for a in f["occurs_in"]]
        if not templates:
            templates = [{"path": wiki_ref(t), "title": kit.title(t), "scope": "area"}
                         for a in area_paths for t in kit.topic.get(a, {}).get("templates", [])]
        if not cases:
            cases = [{"path": wiki_ref(c), "title": kit.title(c), "scope": "area"}
                     for a in area_paths for c in kit.topic.get(a, {}).get("cases", [])]
        if rules.firm_kind(slugs) != "other":                           # a case about prepaid usage credits says nothing to them
            cases = [c for c in cases if not re.search(r"\bcredits\b", c["title"])]
        dedupe = lambda xs: [x for i, x in enumerate(xs) if x["path"] not in [y["path"] for y in xs[:i]]]
        cases = tailor_cases(kit, client, dedupe(cases))
        for_this = [dict(x, page=wiki_ref(p)) for x in case_match.for_profile(client, f.get("by_segment", []))]
        for a in area_paths:
            for_this += [dict(x, page=wiki_ref(a)) for x in
                         case_match.for_profile(client, kit.topic.get(a, {}).get("by_segment", []))]
        # the failure mode's own lines first, then its areas', most segments shared first, at most MAX_FOR_PROFILE
        for_this = [x for i, x in enumerate(for_this) if x["text"] not in [y["text"] for y in for_this[:i]]]
        own = [x for x in for_this if x["page"] == wiki_ref(p)]
        rest = sorted((x for x in for_this if x["page"] != wiki_ref(p)), key=lambda x: -len(x["segments"]))
        for_this = (own + rest)[:MAX_FOR_PROFILE]
        owner = re.sub(r"^\s*Owners?(?: and snags?)?:\s*", "", f["owner"]["text"]) if f["owner"] else None
        if owner and rules.firm_kind(slugs) != "other":
            owner = re.sub(r"\busage\b", "delivery", owner).replace("engineering the meter", "the delivery team the record of work done")
        owner_roles = [{"path": wiki_ref(r), "title": kit.title(r), "from": "fix section"}
                       for r in (f["owner"]["roles"] if f["owner"] else [])]
        owner_roles += [{"path": wiki_ref(r["path"]), "title": r["title"], "from": "area owner"}
                        for r in f["owner_roles_from_areas"]]
        findings.append({
            "rank": rank, "path": wiki_ref(p), "title": f["title"],
            "description": as_found(f["description"], [answers[q]["answer"] for q in heard[p]]),
            "severity": f["severity"], "effort": f["effort"], "score": sev_w * eff_w,
            "stages": [{"path": wiki_ref(s), "title": kit.title(s)} for s in f["stages"]],
            "areas": [{"path": wiki_ref(a["path"]), "title": a["title"]} for a in f["occurs_in"]],
            "heard_in": [{"id": q, "page": wiki_ref(kit.q[q]["page"]), "question": as_asked(kit.q[q]["text"]),
                          "answer": answers[q]["answer"], "evidence": answers[q]["evidence"]}
                         for q in heard[p]],
            "fix": fix,
            "snag": f["snag"]["text"] if f.get("snag") else None,
            "owner": owner,
            "owner_roles": dedupe(owner_roles),
            "watch_metrics": [{"path": wiki_ref(m["path"]), "title": m["title"]} for m in f["signalled_by"]],
            "proof_metrics": [{"path": wiki_ref(m["path"]), "title": m["title"]} for m in f["fix_verified_by"]],
            "templates": dedupe(templates), "cases": cases, "for_this_profile": for_this,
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
    # A fix judged on a metric that another finding says can't be read yet comes after the fix that makes it readable, unless the
    # wiki's own causes run the other way.
    by_slug = {slug(fd["path"]): fd for fd in findings}
    ahead = {p: list(us) for p, us in prereqs.items()}

    def _leads_to(a, b, seen=()):
        return a == b or any(_leads_to(a, u, seen + (b,)) for u in ahead[b] if u not in seen)

    for fd in findings:
        for m in fd["proof_metrics"]:
            for f in rules.NEEDS_FIRST.get(slug(m["path"]), ((),))[0]:
                u = by_slug[f]["path"] if f in by_slug else None
                if u and u not in ahead[fd["path"]] and not _leads_to(fd["path"], u):
                    ahead[fd["path"]].append(u)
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
            for u in ahead[p]:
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

    def not_yet(metric):
        """What a metric needs before it can be read, and the finding whose fix sets that: the latest one due, when there are several."""
        failures, what, step = rules.NEEDS_FIRST.get(slug(metric["path"]), ((), None, 0))
        us = sorted((by_slug[f] for f in failures if f in by_slug), key=lambda x: (day_of[x["path"]], x["rank"]))
        if not us:
            return None
        return {"metric": metric["title"], "needs": what, "rank": us[-1]["rank"], "step": step + 1, "due": day_text(day_of[us[-1]["path"]], as_of)}

    metrics_now = [m for m in watch + [m for m in proof if m not in watch] if not not_yet(m)]
    metrics_later = [x for x in map(not_yet, watch + [m for m in proof if m not in watch]) if x]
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
            steps.append({"action": "Take a baseline before changing anything: the first proof of each fix (the share named in its step below) "
                                    "and these metrics",
                          "metrics": metrics_now, "starts_later": metrics_later,
                          "accountable": "RevOps leader", "due": day_text(SIZING_DUE, as_of)})
        for fd in buckets[day]:
            first = fd["fix"][0]["text"] if fd["fix"] else "See the Fix section of the page"
            step = {"finding": fd["title"], "rank": fd["rank"], "action": first,
                    "owner": fd["owner"] or ", ".join(r["title"] for r in fd["owner_roles"]) or
                    "none named", "owner_from": "page" if fd["owner"] else "area", "page": fd["path"],
                    "done_when": [m["title"] for m in fd["proof_metrics"]] or ["none named"],
                    "accountable": accountable_role(fd["owner"], [x["title"] for x in fd["owner_roles"]]),
                    "due": day_text(day, as_of), "check_on": day_text(day + CHECK_AFTER, as_of),
                    "measured_on": [{"metric": m["title"], "group": METRIC_GROUP.get(slug(m["path"]))} for m in fd["proof_metrics"]]}
            f = slug(fd["path"])
            if f in rules.FIRST_PROOF:
                step["first_proof"] = dict(zip(("share", "group"), rules.FIRST_PROOF[f]), should="fall" if f in rules.FALLS else "rise")
            later = [x for x in map(not_yet, fd["proof_metrics"]) if x]
            if later:
                step["not_yet_measurable"] = later
            if f in OUTCOME_NOTE:
                step["outcome_note"] = OUTCOME_NOTE[f]
            step["other_steps"] = len(fd["fix"]) - 1 if fd["fix"] else 0
            other, what, until = rules.WORKS_ON.get(f, (None, None, None))
            if other in by_slug and day_of[by_slug[other]["path"]] >= day:
                u = by_slug[other]
                step["works_on"] = {"rank": u["rank"], "what": what, "until": until, "due": day_text(day_of[u["path"]], as_of)}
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
            now = [fd for d in (30, 60) for fd in buckets[d]]
            late = sorted(fd["rank"] for fd in buckets[90])
            due = [m for m in proof if any(m in fd["proof_metrics"] for fd in now)]
            steps.append({"action": "Re-score maturity with the same rubric" + (
                ", and read the first proof of each fix from the first 60 days and these metrics against the baseline from the first week, or "
                "against their first agreed value where they could only start later" if now else ""), "metrics": due, "read_later": late,
                "read_later_on": day_text(90 + CHECK_AFTER, as_of) if late else None})
        phase = {"window": label, "steps": steps}
        lower = [fd for fd in buckets[day] if fd["severity"] != "high"]
        later = [fd for d in (60, 90) if d > day for fd in buckets[d] if fd["severity"] == "high"]
        if lower and later:
            phase["why_lower_first"] = {"lower": [fd["rank"] for fd in lower], "high_later": [fd["rank"] for fd in later],
                                        "reason": why_lower_first(lower, later, prereqs)}
        phases.append(phase)

    # maturity by area and stage
    areas = []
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
        "segment_titles": {kit.seg[s]["slug"]: kit.title(s) for s in sorted(segs)},
        "kit_counts": kit.data["counts"],
        "coverage": {"planned": len(asked), "skipped": len(plan) - len(asked),
                     "answered": len(answers), "planned_unanswered": unanswered},
        "severity_counts": sev_count,
        "stages": stages, "areas": areas, "level_conflicts": level_conflicts(kit, maturity, answers, findings, scoped_stages),
        "answer_conflicts": answer_conflicts(kit, answers, findings), "findings": findings,
        "calendar": calendar_lines(profile, as_of, slugs), "plan_30_60_90": phases,
        "warnings": warnings,
        "ranking_rule": "pack default: score = severity weight (high 3, medium 2, low 1) x effort weight "
                        "(S 3, M 2, L 1); ties broken by downstream failures caused, then times heard, "
                        "then page path",
    }
    group_of = {p["id"]: kit.title(p["page"]) for p in plan}
    report["coverage"]["unanswered_by_topic"] = [{"topic": t, "questions": sum(1 for q in unanswered if group_of[q] == t)}
                                                 for t in dict.fromkeys(group_of[q] for q in unanswered)]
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
    steps = {st["rank"]: st for ph in report["plan_30_60_90"] for st in ph["steps"] if "finding" in st}
    first = report["plan_30_60_90"][0]["window"]
    rows = []
    for fd in report["findings"]:
        rows.append({"rank": fd["rank"], "finding": fd["title"], "window": window.get(fd["rank"]),
                     "owner": fd["owner"] or ", ".join(x["title"] for x in fd["owner_roles"]) or None,
                     "accountable": accountable_role(fd["owner"], [x["title"] for x in fd["owner_roles"]]),
                     "shared_owner": shared_owner(fd["owner"]) if fd["owner"] else len(fd["owner_roles"]) > 1,
                     "answers": sum(1 for h in fd["heard_in"] if said(h["answer"])),
                     "severity": fd["severity"], "data_rows": len(fd.get("skill_evidence") or []),
                     "proof_metrics": [m["title"] for m in fd["proof_metrics"]],
                     "first_proof": steps.get(fd["rank"], {}).get("first_proof"),
                     "not_yet_measurable": steps.get(fd["rank"], {}).get("not_yet_measurable", []),
                     "figure_heard": any(said(h["answer"]) and FIGURE.search(h["answer"] or "") for h in fd["heard_in"]),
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


def joined(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def conflict_lines(r):
    """(ranks it touches, text) for every clash between a level, an answer and a finding, with the count that settles it."""
    out = []
    for x in r["level_conflicts"]:
        base = "" if x["says_level"] == x["level"] else " (from level %d, which level %d builds on)" % (
            x["says_level"], x["level"]) if x["says_level"] < x["level"] else " (the words of level %d, one it hasn't reached)" % x["says_level"]
        for a in x["against"]:
            if x["says"] is None:
                out.append(([a["rank"]], "**%s is scored level %d %s**, yet #%d %s (high) sits in the same area, where the answer was \"%s\" "
                            "Either the finding touches a small part of the area or the level is too high. To settle it, %s." % (
                                x["area"], x["level"], x["level_name"] or "", a["rank"], a["finding"], ended(short_answer(a["answer"])), a["settle"])))
                continue
            who = "#%d %s, where the answer was" % (a["rank"], a["finding"]) if "rank" in a else "asked \"%s\", the answer was" % a["asked"].strip()
            out.append(([a["rank"]] if "rank" in a else [], "**%s is scored level %d %s**, which says \"%s\"%s. Against it: %s \"%s\" "
                        "To settle it, %s." % (x["area"], x["level"], x["level_name"] or "", x["says"], base, who,
                                              ended(short_answer(a["answer"])), a["settle"])))
    return out


def ended(text):
    text = text.strip()
    return text if text[-1:] in ".!?" else text + "."


def answer_conflict_lines(r):
    return [([x["rank"]], "**#%d %s** rests on \"%s\" But asked \"%s\", the answer was \"%s\" To settle it, %s." % (
        x["rank"], x["finding"], ended(short_answer(x["answer"])), x["other_asked"], ended(short_answer(x["other_answer"])), x["settle"]))
        for x in r["answer_conflicts"]]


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
               + ("; for %d of %d the wiki names more than one role for the fix (or for its area, where it names none for the fix), so the plan picks one to "
                  "answer: the first that is one person" % (
                   len(shared), n) if shared else "")
               + ". For every action name one person in that role and the first deliverable; the plan gives the date it is due.\n")
    clash = answer_conflict_lines(r) + conflict_lines(r)
    top = sorted({x["rank"] for x in rows if x["rank"] <= 3 or x["window"] == r["plan_30_60_90"][0]["window"]})
    about = list(dict.fromkeys(["#%d" % x["rank"] for x in r["answer_conflicts"]] + ["the level of %s%s" % (
        x["area"], "".join(" against #%d" % a["rank"] for a in x["against"] if "rank" in a)) for x in r["level_conflicts"]]))
    near = [text for on, text in clash if set(on) & set(top)]
    if near:
        out.append("- **Where the evidence disagrees on what comes first (%s).** Settle this before starting the fix.\n" % ranks(top))
        out += ["  - %s\n" % text for text in near]
    else:
        out.append("- **Where the evidence disagrees.** This report's checks of answers against each other and against the levels found nothing that "
                   "speaks against what comes first (%s)." % ranks(top)
                   + (" They did find a clash on %s: see \"Levels and answers to check\" below." % joined(about) if clash else "") + "\n")
    line = "- **What it is worth.** The order comes from severity and effort, not from what a finding costs"
    if s["waiting_high"]:
        level = " or ".join(sorted({x["severity"] or "unrated" for x in rows if x["rank"] in s["earlier_lower"]}, reverse=True))
        line += ", so %s (%s severity) %s in the first 30 days while %s (high) %s" % (
            ranks(s["earlier_lower"]), level, "starts" if len(s["earlier_lower"]) == 1 else "start", ranks(s["waiting_high"]),
            "waits" if len(s["waiting_high"]) == 1 else "wait")
    figures = [x["rank"] for x in rows if x["figure_heard"]]
    out.append(line + "." + (" The answers under %s already hold a number to start from." % ranks(figures) if figures else "")
               + " Change the order once the plan's first step has put a figure and a deadline beside each.\n")
    none = [x["rank"] for x in rows if not x["proof_metrics"]]
    k = len(s["proof_metrics"])
    later = list(dict.fromkeys(m["metric"] for x in rows for m in x["not_yet_measurable"]))
    out.append("- **How you will know it worked.** "
               + ("Each fix has a first proof: a share that can be counted today and should move once the fix is in place. " if any(
                   x["first_proof"] for x in rows) else "")
               + ("%d metric%s the fix%s over time. Write down a target for each, and today's value where it can be read, before anything changes." % (
                   k, "s prove" if k != 1 else " proves", "es" if n != 1 else "") if k else "")
               + (" There is no agreed figure yet for %s, so a number heard today is an estimate: the plan says what each needs first and when it "
                  "starts." % joined(later) if later else "")
               + (" No outcome metric is named for %s: use the first proof, or choose one." % ranks(none) if none else "") + "\n")
    one = s["single_answer"]
    out.append("- **How much it rests on.** %d of %d planned questions were answered, and %s on a single answer%s. Ask a second "
               "person, or check the records, before spending money on one of those.\n" % (
                   c["answered"], c["planned"], some(len(one)) + (" rests" if len(one) == 1 else " rest") if one
                   else "no finding rests", " (%s)" % ranks(one) if one else ""))
    other = [x["rank"] for x in rows if x["other_kind_of_company"]]
    if other:
        out.append("- **Whether it applies here.** The wiki describes %s for another kind of company. Confirm the fix fits this one.\n"
                   % ranks(other))
    out.append("\n| # | Finding | Starts | Who answers for it | First proof (count it by day %d) | Then the outcome | Rests on |\n|---|---|---|---|---|---|---|\n" % SIZING_DUE)
    for x in rows:
        rests = ", ".join(["%d answer%s" % (x["answers"], "" if x["answers"] == 1 else "s")] * bool(x["answers"] or not x["data_rows"])
                          + ["%d row%s in your data" % (x["data_rows"], "" if x["data_rows"] == 1 else "s")] * bool(x["data_rows"]))
        owner = x["accountable"] or "nobody named"
        wait = {m["metric"]: m for m in x["not_yet_measurable"]}
        out.append("| %d | %s | %s | %s | %s | %s | %s |\n" % (
            x["rank"], md_cell(x["finding"]), x["window"], md_cell(owner),
            md_cell("The %(share)s, among %(group)s" % x["first_proof"]) if x["first_proof"] else "none named",
            md_cell(", ".join(m + (" (agreed figure from %s, after #%d)" % (wait[m]["due"], wait[m]["rank"]) if m in wait else "")
                              for m in x["proof_metrics"])) or "none named", rests))
    return "".join(out)


# ---------------------------------------------------------------- words for the reader

REPORT_NAMES = {
    "revops-icp-scoring": "ICP scoring", "revops-lead-lifecycle": "lead lifecycle", "revops-marketing-performance": "marketing performance",
    "revops-stage-conversion": "deal journeys", "revops-pipeline-health-forecast": "pipeline and forecast", "revops-win-loss": "win/loss",
    "revops-deal-desk": "deal desk", "revops-cpq": "quoting", "revops-contract-extract": "contracts",
    "revops-billing-collections": "billing and collections", "revops-onboarding-support": "onboarding and support",
    "revops-renewals": "renewals", "revops-territories": "territories", "revops-quota-capacity": "quota and capacity",
    "revops-crm-data-audit": "CRM data audit", "revops-call-notes-to-crm": "call notes", "revops-deal-inspection": "deal evidence review", "revops-account-plays": "account plays", "revops-partner-deals": "partner deals", "revops-outbound-compliance": "outbound send check", "revops-board-deck-check": "board deck check",
    "revops-dashboards": "dashboards", "revops-feedback-themes": "feedback themes"}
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
    if step.get("adapted"):
        t += " *(adapted from the wiki's step, %s)*" % step["adapted"]
    return t


def role_text(st):
    """The one role, then the wiki's own split when it names more than that role."""
    if not st["accountable"]:
        return "nobody named; choose one person"
    owner = re.split(r"\. (?=[A-Z])", re.sub(r"\[[^\]]*\]|\s*\([^)]*\.md\)", "", st["owner"]))[0].rstrip(". ")
    return "the %s" % st["accountable"] + (
        "" if not shared_owner(owner) else " (the wiki's split: %s)" % owner if st.get("owner_from") != "area"
        else " (the wiki names nobody for this fix; its area has: %s)" % owner)


def proof_text(st):
    """What shows the fix worked: a share that can be counted now, then each outcome metric, or when that can first be read."""
    share, wait = st.get("first_proof"), {m["metric"]: m for m in st.get("not_yet_measurable", [])}
    now = [m["metric"] + (" measured on %s" % m["group"] if m["group"] else " (the group is on the metric's page)")
           for m in st["measured_on"] if m["metric"] not in wait]
    out = []
    if share:
        out.append("Proof: the %s, measured on %s, against the baseline, on %s. It should %s." % (
            share["share"], share["group"], st["check_on"], share["should"]))
        if now:
            out.append("Outcome, read the same day: %s." % "; ".join(now))
    elif now:
        out.append("Proof: %s, against the baseline, on %s." % ("; ".join(now), st["check_on"]))
    if now and st.get("outcome_note"):
        out.append(st["outcome_note"])
    for m in wait.values():
        out.append("There is no agreed figure for %s yet: it needs %s (%s). Until then treat any number for it, heard or counted, as an "
                   "estimate. Take its first agreed value on %s, when that is due, and follow it from there." % (
            m["metric"], m["needs"], "this fix" + (", step %d" % m["step"] if m["step"] > 1 else "") if m["rank"] == st["rank"]
            else "#%d" % m["rank"] + (", step %d" % m["step"] if m["step"] > 1 else ""), m["due"]))
    return " ".join(out) or "No metric is named: choose one, and take its value before the change."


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


NAMED_FILE = re.compile(r"\b(?:export|report|dashboard|spreadsheet|file|csv|log)s?\b", re.I)


def render_report_md(r):
    out = ["# RevOps audit: %s\n\n" % r["company"]]
    if r["as_of"]:
        out.append("As of %s. " % r["as_of"])
    out.append("Profile: %s.\n\n" % (", ".join(r["profile"]) or "none given"))
    out.append("Every finding cites the wiki page it comes from. Brackets after a statement give the "
               "wiki's footnote id and evidence label (`standard`, `filing`, `research`, `survey`, "
               "`company`, `practitioner`, `vendor`, `operator`, `pack-default` for this audit's own rules). Statements marked "
               "unsourced are hypotheses, not established fact. Maturity levels are the auditor's "
               "judgement against the wiki's rubric. A code such as SAL-Q01 is the number of an interview question.\n\n")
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
    clash = answer_conflict_lines(r) + conflict_lines(r)
    if clash:
        out.append("\n### Levels and answers to check\n\nEach line sets two statements about the same practice side by side. Both can hold, for "
                   "example for different teams or products, but as they stand one of them is probably wrong. Where the count shows the level "
                   "is too high or too low, change the level.\n\n")
        out += ["- %s\n" % text for _, text in clash]
    out.append("\n## Findings, ranked\n\n%s.\n" % r["ranking_rule"].replace("pack default: ", "This audit's own rule: "))
    for fd in r["findings"]:
        out.append("\n### %d. %s\n\n" % (fd["rank"], fd["title"]))
        out.append("Severity %s, effort %s, score %d. Page: `%s`. Area: %s.\n\n" % (
            fd["severity"], fd["effort"], fd["score"], fd["path"],
            ", ".join("%s (`%s`)" % (a["title"], a["path"]) for a in fd["areas"]) or "none"))
        out.append("In general (the wiki's description; not every part need hold here): %s\n\n" % fd["description"])
        for h in fd["heard_in"]:
            ans = short_answer(h["answer"])
            note = " (as named in the interview; not supplied or checked for this report)" if not r.get("skill_evidence") and NAMED_FILE.search(
                h["evidence"] or "") else ""
            out.append("- Asked \"%s\" (%s, `%s`), the answer was: \"%s\"%s\n" % (
                h["question"], h["id"], h["page"], ans, (" Evidence: %s%s." % (h["evidence"].rstrip("."), note)) if h["evidence"] else ""))
        for st in fd["fix"]:
            out.append("- Fix: %s\n" % ev_text(st))
        out.append("- Owner: %s\n" % (fd["owner"] or "the wiki names none for this fix, so the role that owns the area answers: the %s" % (
            accountable_role(None, [x["title"] for x in fd["owner_roles"]]) or "one you choose")))
        if fd.get("snag"):
            out.append("- %s\n" % fd["snag"])
        if fd["owner_roles"]:
            out.append("- Owner roles: %s\n" % ", ".join(
                "%s (`%s`, %s)" % (x["title"], x["path"], x["from"]) for x in fd["owner_roles"]))
        out.append("- Metric to watch: %s\n" % (", ".join(
            "%s (`%s`)" % (m["title"], m["path"]) for m in fd["watch_metrics"]) or "none named"))
        out.append("- Metric that proves the fix: %s\n" % (", ".join(
            "%s (`%s`)" % (m["title"], m["path"]) for m in fd["proof_metrics"]) or "none named"))
        if fd["templates"]:
            out.append("- Templates: %s\n" % ", ".join(
                "%s (`%s`%s)" % (t["title"], t["path"], "" if t["scope"] == "fix" else ", for the area")
                for t in fd["templates"]))
        for x in fd.get("for_this_profile", []):
            out.append("- For a company like this (%s; `%s`): %s\n" % (
                ", ".join(r["segment_titles"].get(sg, sg) for sg in x["segments"]), x["page"], x["text"]))
        lead = [t for t in fd["cases"] if t.get("closest")]
        for t in lead:
            out.append("- Closest case for this company: %s (`%s`%s; %s). Why it applies: %s What differs: %s\n" % (
                t["title"], t["path"], "" if t["scope"] == "failure mode" else ", for the area",
                t["case_profile"] or "no profile on the page", t["why"] or "the page gives no transfer notes.",
                t["differs"] or "no known difference on the profile's axes."))
        others = [t for t in fd["cases"] if not t.get("closest")]
        if others:
            out.append("- %s: %s\n" % ("Further reading" if lead else "Cases", ", ".join(
                "%s (`%s`%s)" % (t["title"], t["path"], "" if t["scope"] == "failure mode" else ", for the area")
                for t in others)))
        if fd["leads_to"]:
            out.append("- Left alone, leads to: %s\n" % ", ".join(
                "%s%s" % (x["title"], " (also found)" if x["found"] else "") for x in fd["leads_to"]))
        for n in fd["notes"]:
            out.append("- Note: %s\n" % n)
    out.append("\n## 30/60/90-day plan\n\nThis audit's own rule: effort sets the starting window (S in 30 days, M in 60, L in 90), "
               "adjusted along the wiki's causal links so a downstream symptom never runs ahead of an upstream root "
               "cause found in the same audit; the first 30 days hold at most %d fixes, the rest move to days 31-60. "
               "A fix whose result can only be read after another fix comes after that one when both start in the same window. "
               "One role answers for each fix: the first the wiki names that is one person, with a team read as the person who leads it. A fix is "
               "due at the end of its window and checked %d days later. Each line gives the first step of the fix; its other steps are under the "
               "finding and are due the same day.\n" % (MAX_30, CHECK_AFTER))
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
                w = st.get("works_on")
                if w:
                    dep += " It works on %s, which #%d only puts in place by %s: until then, %s." % (w["what"], w["rank"], w["due"], w["until"])
                out.append("- **#%d %s.** %s%s Answers for it: %s. Due %s. %s (`%s`)\n" % (
                    st["rank"], st["finding"], st["action"], dep, role_text(st), st["due"], proof_text(st), st["page"]))
            elif "sizes" in st:
                out.append("- %s. Answers for it: the %s. Due %s.\n" % (st["action"], st["accountable"], st["due"]))
            else:
                later = "; ".join("%s (needs %s, #%d, %s)" % (m["metric"], m["needs"], m["rank"], m["due"]) for m in st.get("starts_later", []))
                after = st.get("read_later")
                out.append("- %s%s.%s%s%s\n" % (st["action"], ": " + ", ".join(m["title"] for m in st["metrics"]) if st["metrics"] else "", (
                    " Answers for it: the %s. Due %s." % (st["accountable"], st["due"])) if st.get("due") else "",
                    " No agreed figure yet: %s." % later if later else "",
                    " %s %s due at the end of this window, so %s proof is read on %s." % (
                        ranks(after), "is" if len(after) == 1 else "are", "its" if len(after) == 1 else "their", st["read_later_on"]) if after else ""))
    if c["planned_unanswered"]:
        out.append("\n## Planned but not answered\n\n%d questions were not answered. What they cover is not assessed, which is not the same as "
                   "healthy.\n\n| Topic | Questions open |\n|---|---|\n%s" % (len(c["planned_unanswered"]), "".join(
                       "| %s | %d |\n" % (md_cell(x["topic"]), x["questions"]) for x in c["unanswered_by_topic"])))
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
