"""Wiki metrics for the deal desk: quote turnaround, booking accuracy, non-standard deal share and quote data integrity.

Called from deal_process.run_extras; `m` is the deal_check module, so both share one reader, one date rule, one
currency rule and one approver ranking. Definitions follow the pack wiki's metric pages (references/method.md links
them). A figure whose input is missing is {"not_assessed": why}, never 0. Standard library only, Python 3.9+.
"""

import datetime as dt
import math
import re
from collections import Counter, defaultdict

ALIASES = {
    # more columns of the deals file, read apart so the checks in deal_check.py see exactly what they always did
    "deal_extra": {
        "deal_id": ["deal_id", "opportunity_id", "quote_id", "id"],
        "deal_stage": ["stage", "deal_stage", "opportunity_stage", "stage_name"],
        "opportunity_amount": ["opportunity_amount", "amount", "deal_amount", "tcv", "total_contract_value"],
        "currency": ["currency", "currency_code"],
        "billing_frequency": ["billing_frequency", "billing_period", "invoice_frequency"],
        "self_serve": ["self_serve", "is_self_serve", "self_service"],
        "auto_renewed": ["auto_renewed", "renewed_automatically", "is_auto_renewal"],
        "terms_changed": ["terms_changed", "changed_terms"],
        "redlined": ["redlined", "has_redlines", "redlines"],
        "close_date": ["close_date", "closed_date", "signed_date"],
        "contract_start": ["contract_start", "start_date", "service_start"],
        "requested_at": ["requested_at", "approval_requested_at"],
        "approved_at": ["approved_at", "approval_completed_at"],
    },
    "quote_extra": {
        "quote_id": ["quote_id", "crm_quote_id", "quote_number", "quote"],
        "deal_id": ["deal_id", "opportunity_id", "opportunity"],
        "created": ["created_at", "created", "created_date", "quote_date", "date"],
        "approval_requested_at": ["approval_requested_at", "submitted_for_approval_at", "requested_at"],
        "approved_at": ["approved_at", "approval_completed_at"],
        "ready_at": ["ready_at", "ready_to_send_at"],
        "sent_at": ["sent_at", "quote_sent_at", "sent_date"],
        "request_type": ["request_type", "request_category", "complexity"],
        "quote_status": ["quote_status", "status"],
        "revision": ["revision", "is_revision", "customer_revision"],
        "test_quote": ["test_quote", "is_test", "is_template"],
        "quote_total": ["quote_total", "total", "net_total", "amount", "tcv"],
        "currency": ["currency", "currency_code"],
        "primary": ["primary", "is_primary", "primary_quote", "synced"],
        "term_months": ["term_months", "term", "contract_term_months"],
        "start_date": ["start_date", "contract_start", "service_start"],
    },
    "quote_lines": {
        "quote_id": ["quote_id", "crm_quote_id", "quote_number", "quote"],
        "product": ["product", "product_name", "sku"],
        "quantity": ["quantity", "qty", "seats", "units"],
        "net_price": ["net_price", "price", "unit_price", "unit_net_price", "sales_price"],
        "approved_free": ["approved_free", "approved_as_free", "free_approved"],
    },
    "booking_checks": {
        "deal_id": ["deal_id", "opportunity_id", "opportunity"],
        "submitted_at": ["submitted_at", "submitted_date", "submitted", "date"],
        "result": ["result", "decision", "outcome", "status"],
        "reason": ["reason", "rejection_reason", "reject_reason"],
        "corrected_fields": ["corrected_fields", "corrections", "corrected"],
        "self_serve": ["self_serve", "is_self_serve", "self_service"],
    },
}
import os  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # its siblings, also under python -I
import revops_columns  # noqa: E402  (shared copy: everyday column names and the company's mapping)
revops_columns.widen(ALIASES)

DEFAULTS = {
    # Only records dated inside these days count: quotes created or sent, deals won, bookings submitted. ISO dates;
    # None is open-ended (the as-of date always closes the period).
    "metrics_from": None, "metrics_to": None,
    # Open stages at which a deal should have a primary quote. None: the stage words below.
    "quote_stages": None,
    # Billing frequencies finance approved, e.g. ["annual"]. None: billing frequency is not assessed.
    "standard_billing_frequencies": None,
}
PROPOSAL_WORDS = ("propos", "quot", "negotiat", "commit", "contract", "legal", "verbal", "closing", "procure",
                  "signature")
YES = {"yes", "y", "true", "1", "x"}
NO = {"", "no", "n", "false", "0", "none"}
BLANK = NO | {"n_a", "na", "not_applicable", "unknown", "tbd", "null", "nil", "not_known", "not_set"}    # says nothing, or no
# Words of a decision (an approval, a booking check), tried in this order: what isn't decided yet, then a double
# negative (unreadable), then a refusal in any negated form, and only then a yes on whole words.
UNDECIDED = re.compile(r"(^|_)(pending|awaiting|waiting|not_yet|to_be|under_review|in_review|in_progress|on_hold|escalated)(_|$)"
                       r"|^(open|new|draft|submitted|requested|review)$"
                       r"|(approval|review|check|decision)_(requested|required|needed|outstanding)|needs_(approval|review)")
NOT = r"(^|_)(not|never|non|didn_?t|did_not|doesn_?t|does_not|isn_?t|wasn_?t|can_?not|can_?t|won_?t|without)_(been_|be_|fully_|get_|to_)?"
DOUBLE = re.compile(NOT + r"(reject|declin|den(y|ied)|refus|fail|return|incorrect)")
REFUSED = re.compile(NOT + r"(approv|accept|pass|authori|grant|ok(_|$)|clean|correct(_|$)|complete|valid|book|agree|sign|support)"
                     r"|^no$|(^|_)no_(go|approval)|(^|_)(un|dis)_?(approv|accept|authori|allow)|reject|declin|den(y|ied)|refus|fail|"
                     r"sent_back|return|incorrect|inaccurate|incomplete|invalid|withdrawn|cancel|void|revoked|rescinded|expired")
GRANTED = re.compile(r"(^|_)(approve[ds]?|approval|approving|accept(s|ed|ance)?|pass(ed|es)?|authori[sz]ed|granted|agreed|"
                     r"booked|clean|okay(ed)?|ok|correct|valid|complete[d]?|yes|y|signed_off|go)(_|$)")


# After a leading Approved or Accepted only these take it back; other words of refusal there are about something else.
TAKEN_BACK = re.compile(NOT + r"(approv|accept|authori|valid|agree|sign|book)|(^|_)(rejected|declined|denied|refused|revoked|rescinded|"
                        r"withdrawn|cancell?ed|voided)(_|$)|^(approved|accepted)_(in_error|by_mistake|expired|void|invalid|returned|"
                        r"incorrect(ly)?|(then|but|later|now|since)_(was_|is_|has_)?(expired|void|invalid|returned|incorrect))(_|$)")
REPLACED = re.compile(r"(replac|supersed)\w*_(an?_|the_)?(old_|previous_|prior_|earlier_)?[a-z]+(?=_|$)")


# A yes counts only in a clause that says it plainly. First the short forms of "not" are written out, and "no comments",
# "without changes" and the like, which take nothing back, are left out.
SHORT_NOT = re.compile(r"(?<![a-z])(is|was|are|were|has|have|had|do|does|did|could|would|should|must|need|ai|ca|wo)n['\u2019`\u00b4_ ]?t(?![a-z])"
                       r"|(?<![a-z])can(?=not(?![a-z]))")
HARMLESS = re.compile(r"(^|_)(no|without|with_no|without_any|zero)_((any|further|other|additional|more|material)_)*(comment|change|condition|"
                      r"correction|issue|objection|concern|exception|remark|edit|amendment|note|problem|question|redline|reservation|"
                      r"delay|error)s?(_(needed|required|made|raised))?(?=_|$)")
CLAUSE = re.compile(r"[.;,:()\[\]!?=/|\n\u2013\u2014]+|\s-+\s*|-+\s|(?<![a-z])(?:but|however|although|though|yet(?! to))(?![a-z])")
NEGATED = re.compile(r"(^|_)(not|never|no|nobody|noone|none|nothing|neither|nor|without|unable|hardly|lack(s|ing|ed)?|missing|absent|"
                     r"withh[eo]ld(ing)?|with_?draw\w*|revers(ed|al)|overturned|lapsed?|block(ed)?|stopped|turned_down|knocked_back|vetoed|"
                     r"revoked?|rescinded|expired|refus\w+|reject\w*|den(y|ied|ial)|declin\w+|fail\w*)(_|$)")
OPEN_YET = re.compile(r"(^|_)(yet_to|still|outstanding|pending|await\w*|waiting|not_yet|overdue|chas(ed|ing)|remains|in_the_queue|"
                      r"to_follow)(_|$)")
# a yes that is asked for, expected or conditional has not been given
HOPED = re.compile(r"(^|_)(should|would|could|will|may|might|must|can|if|once|when|until|unless|expect\w*|likely|hop(e|es|ing)|seek\w*|"
                   r"ask\w*|request\w*|submit\w*|sent|send|for_approval|for_sign_off|to_approve|needs?|requires?|required|needed|"
                   r"almost|nearly|partly|partially|who|whether)(_|$)")
NOUN = re.compile(r"(^|_)(approval|sign_?off|acceptance)(_|$)")
GIVEN = re.compile(r"(^|_)(given|granted|received|obtained|confirmed|complete[d]?|secured|got|gave|has|have|had|in_place|on_file|in|yes|ok|"
                   r"final|full|with)(_|$)")


def decision(v):
    """"approved", "refused", "open" (not decided yet), "" (blank) or "unknown" for the words of a decision.
    Approved only when a clause says yes and nothing in that clause negates it; a leading Approved or Accepted wins over
    remarks in later clauses unless they take it back. Wording that isn't clear is unknown: listed, never counted."""
    text = SHORT_NOT.sub(lambda x: f"{x.group(1) or 'can'} not ".replace("ca not", "can not").replace("wo not", "will not"),
                         str(v or "").strip().lower())
    w = word(text)
    if not w:
        return ""
    if UNDECIDED.search(w):
        return "open"
    parts = [HARMLESS.sub("", word(x)).strip("_") for x in CLAUSE.split(text) if x]
    parts = [x for x in parts if x]
    flat = "_".join(parts)
    if not flat:
        return "unknown"
    if re.search(r"(^|_)(no|not|never)_(\w+_)?(required|needed|necessary|applicable)(_|$)", flat):
        return "unknown"                    # "approval not required" is neither
    if re.search(r"(^|_)(not_(yet_)?(final|binding|official|effective)|in_draft|draft_only|provisional(ly)?|tentative(ly)?|in_principle)(_|$)", flat):
        return "unknown"                    # a yes that doesn't hold yet
    lead = re.match(r"(approved|accepted)(_|$)", parts[0])
    bare_no = any(re.fullmatch(r"(no|not|nope|never|negative)(_(really|at_all|so|ever|true))?", x) for x in parts[1:])
    if lead and not bare_no and not NEGATED.search(_core(parts[0])) and not OPEN_YET.search(parts[0]):
        if not TAKEN_BACK.search(REPLACED.sub("", flat)):
            return "approved"               # the rest is a remark: "Approved (replaces expired quote)"
        return "refused"
    if DOUBLE.search(flat):
        return "unknown"
    if bare_no or REFUSED.search(flat):
        return "refused"
    said = [x for x in parts if GRANTED.search(x) or NOUN.search(x) or re.search(r"(^|_)approv", x)]
    if any(NEGATED.search(x) for x in said):
        return "refused"
    if any(OPEN_YET.search(x) for x in said):
        return "open"
    return "approved" if any(_yes(x) for x in said) else "unknown"


def _core(clause):
    """The leading clause without what it replaces: "approved replaces expired quote"."""
    return re.sub(r"(^|_)(expired|rejected|declined|lapsed|withdrawn)(?=_(quote|version|offer|order|price|proposal|draft)(_|$))", "",
                  REPLACED.sub("", clause))


def _yes(clause):
    """True when the clause gives the yes, rather than naming, asking for or expecting one."""
    if HOPED.search(clause):
        return False
    noun = NOUN.sub("_", clause)
    if noun != clause and not re.search(r"(^|_)(approved|accepted|signed_off)(_|$)", clause):
        return bool(GIVEN.search(noun)) or not noun.strip("_")
    return bool(GRANTED.search(clause))


def redline(v):
    """True for a redlined deal, False for none, None when the value says neither."""
    w = word(v)
    if w in NO or re.search(r"(^|_)(no|not|without|un)_?(customer_)?(redline|markup|mark_up|change)", w):
        return False
    if w in BLANK:
        return None
    return True if w in YES or re.fullmatch(r"\d+", w) or re.search(r"redline|mark_?up|customer_paper", w) else None
SENT_WORDS = {"sent", "presented", "delivered", "viewed", "accepted", "signed"}
TYPES = ["discount_above_band", "payment_terms", "billing_frequency", "term_length_or_ramp", "renewal_or_uplift",
         "redlines", "custom_product", "roadmap_dependency", "other_term"]
TERM_TYPES = [("roadmap_dependency", r"roadmap"), ("redlines", r"redline|mark_?up|customer_paper"),
              ("custom_product", r"custom_(product|delivery|sku|build)"), ("term_length_or_ramp", r"(^|_)ramp"),
              ("renewal_or_uplift", r"renew|uplift|escalator|price_cap|price_hold"),
              ("billing_frequency", r"billing"), ("payment_terms", r"payment|(^|_)net_\d")]


def word(v):
    return re.sub(r"[^a-z0-9]+", "_", str(v or "").strip().lower()).strip("_")


def yes(v):
    return word(v) in YES


def stamp(v):
    """A date with a time of day, or None: a bare date can't give business hours."""
    s = str(v or "").strip()
    if not re.match(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}", s):
        return None
    s = re.sub(r"[Zz]$", "+00:00", s)
    s = re.sub(r"\.\d+", "", s)
    try:
        return dt.datetime.fromisoformat(s)
    except ValueError:
        return None


class Period:
    def __init__(self, m, policy, as_of):
        def day(key):
            v = policy.get(key)
            if v in (None, ""):
                return None
            got = m.parse_date(v) if re.match(r"\d{4}-", str(v)) else None
            if got is None:
                raise m.InputError(f"policy: {key} must be a date as YYYY-MM-DD, not '{v}'")
            return got
        self.lo, self.hi, self.as_of = day("metrics_from"), day("metrics_to"), as_of

    def known(self, d):
        """Already happened on the as-of date."""
        return d is not None and (self.as_of is None or d <= self.as_of)

    def has(self, d):
        return self.known(d) and (self.lo is None or d >= self.lo) and (self.hi is None or d <= self.hi)

    def text(self):
        return {"from": self.lo and self.lo.isoformat(), "to": self.hi and self.hi.isoformat(),
                "as_of": self.as_of and self.as_of.isoformat()}


def load(m, path, kind, forced, dates=(), money=()):
    """Rows, columns; each date column is also parsed into "_<col>" with one day/month order for the file."""
    rows, cols = m.read_table(path, kind)
    for r in rows:
        for k in list(r):
            if isinstance(r[k], str) and re.match(r"'[=+\-@]", r[k]):
                r[k] = r[k][1:]
    notes = {"parse_failures": {}}
    shadow = [{c: r.get(c) for c in dates} for r in rows]
    order = m.convert_file_dates(shadow, kind, [c for c in dates if c in cols], notes, forced)
    if m.withheld(kind):
        cols = cols - set(dates)        # as if the file had no dates: what needs them is not assessed
        for r in rows:
            r.update({c: "" for c in dates if c in r})
    for r, s in zip(rows, shadow):
        for c in dates:
            r["_" + c] = s.get(c) if isinstance(s.get(c), dt.date) else None
            if r.get(c):
                r[c] = m.dp.iso_time(m, r[c], order)
    if money:
        m.convert_money(rows, kind, [c for c in money if c in cols], notes)
    return rows, cols


def share(m, k, n, policy):
    return {"k": k, "share": round(k / n, 4) if n else None, **m.rate_ci(k, n, policy)}


def is_test(q):
    return yes(q.get("test_quote")) or word(q.get("quote_status")) in ("test", "template")


# ---------- quote turnaround ----------

def quote_turnaround(m, dp, quotes, cols, policy, period):
    """Business hours from a quote's creation until it was approved (when it needed approval) and ready to send."""
    for need in ("created", "ready_at", "sent_at"):
        if need not in cols:
            return {"not_assessed": "the quotes file has no " + {"created": "created", "ready_at": "ready-to-send",
                                    "sent_at": "sent"}[need] + " time; it needs all three, each with a time of day"}, []
    hours = tuple(dp.setting(policy, "business_hours"))
    fy = policy["fiscal_year_start_month"]
    firsts = defaultdict(list)          # sent quotes by deal: what a later quote on the deal is a revision of
    for q in quotes:
        if q.get("deal_id") and not is_test(q) and period.known(q["_sent_at"]):
            firsts[q["deal_id"]].append(q)

    def after_send(q):
        if q.get("revision"):
            return yes(q["revision"])
        for o in firsts.get(q.get("deal_id"), []):
            if o is q or not q["_created"]:
                continue
            a, b = stamp(o.get("sent_at")), stamp(q.get("created"))
            if a and b and (a.tzinfo is None) == (b.tzinfo is None):
                if a < b:
                    return True
            elif o["_sent_at"] < q["_created"]:
                return True
        return False

    out, na = [], Counter()
    drafts = revisions = tests = 0
    deals_sent = set()
    for q in quotes:
        if is_test(q):
            tests += 1
            continue
        row = {"quote_id": q.get("quote_id", ""), "deal_id": q.get("deal_id", ""),
               "request_type": (q.get("request_type") or "unspecified").strip(), "created": q.get("created", ""),
               "ready_at": q.get("ready_at", ""), "sent_at": q.get("sent_at", ""), "quarter": "",
               "turnaround_hours": "", "building_hours": "", "approval_wait_hours": "", "status": ""}
        if not period.known(q["_sent_at"]):
            if not q.get("sent_at") or q["_sent_at"]:      # blank, or sent after the as-of date
                drafts += 1
                row["status"] = "left out: never sent"
            else:
                na["no readable sent time"] += 1
                row["status"] = "not assessed: no readable sent time"
            out.append(row)
            continue
        if not period.has(q["_sent_at"]):
            continue
        row["quarter"] = m.quarter_label(q["_sent_at"], fy)
        if q.get("deal_id"):
            deals_sent.add(q["deal_id"])
        if after_send(q):
            revisions += 1
            row["status"] = "left out: revision after sending"
            out.append(row)
            continue
        t = {k: stamp(q.get(k)) for k in ("created", "ready_at", "approval_requested_at", "approved_at")}
        why = None
        for k in ("created", "ready_at"):
            if t[k] is None:
                why = why or f"{k} has no readable time of day"
        wanted = bool(q.get("approval_requested_at") or q.get("approved_at"))
        if not why and wanted and t["approved_at"] is None:
            why = "approval asked for, no readable approved time"
        seen = [x for x in t.values() if x]
        if not why and len({x.tzinfo is None for x in seen}) > 1:
            why = "some times have a time zone and others don't"
        if not why:
            zone = t["created"].tzinfo
            if zone is not None:
                t = {k: x and x.astimezone(zone).replace(tzinfo=None) for k, x in t.items()}
            end = max(x for x in (t["ready_at"], t["approved_at"]) if x)
            if t["ready_at"] < t["created"]:
                why = "ready before it was created"
            elif t["approved_at"] and t["approval_requested_at"] and t["approved_at"] < t["approval_requested_at"]:
                why = "approved before it was requested"
        if why:
            na[why] += 1
            row["status"] = "not assessed: " + why
            out.append(row)
            continue
        total = dp.business_hours(t["created"], end, hours)
        row["turnaround_hours"], row["status"] = total, "assessed"
        if not wanted:
            row["building_hours"], row["approval_wait_hours"] = total, 0.0
        elif t["approval_requested_at"]:
            wait = dp.business_hours(max(t["created"], t["approval_requested_at"]), t["approved_at"], hours)
            row["approval_wait_hours"], row["building_hours"] = wait, round(total - wait, 2)
        else:
            row["status"] = "assessed; parts unknown: no approval request time"
        row["_approval"] = wanted
        out.append(row)
    done = [r for r in out if r["turnaround_hours"] != ""]

    def block(rs):
        return {**dp.stats([r["turnaround_hours"] for r in rs], 0.9),
                "building": dp.stats([r["building_hours"] for r in rs if r["building_hours"] != ""], 0.9),
                "approval_wait": dp.stats([r["approval_wait_hours"] for r in rs
                                           if r["_approval"] and r["approval_wait_hours"] != ""], 0.9)}
    res = {"unit": "business hours", "business_hours": list(hours), "period": period.text(), "all": block(done),
           "by_request_type": {k: block([r for r in done if r["request_type"] == k])
                               for k in sorted({r["request_type"] for r in done})},
           "by_quarter": {k: block([r for r in done if r["quarter"] == k]) for k in sorted({r["quarter"] for r in done})},
           "drafts_never_sent": drafts, "test_quotes_left_out": tests, "revisions_after_sending": revisions,
           "deals_with_a_sent_quote": len(deals_sent),
           "revisions_per_deal": round(revisions / len(deals_sent), 2) if deals_sent else None,
           "not_assessed_quotes": dict(na)}
    for r in out:
        r.pop("_approval", None)
    return res, out


def quote_turnaround_report(t):
    L = ["", "## Quote turnaround", ""]
    if "not_assessed" in t:
        return L + [f"- Not assessed: {t['not_assessed']}."]
    if not t["all"]["n"]:
        L.append("- No sent quote in the period has the times needed.")
    else:
        def line(b):
            s = f"median {b['median']} business hours, 90th percentile {b['p90']} (n={b['n']}); building " \
                f"{b['building']['median']} / {b['building']['p90']}"
            w = b["approval_wait"]
            return s + (f"; approval wait {w['median']} / {w['p90']} on the {w['n']} that needed approval" if w["n"] else
                        "; none timed an approval")
        L.append("- From creating the quote to approved, if needed, and ready to send: " + line(t["all"]) + ".")
        L += [f"  - {k}: {line(b)}" for k, b in t["by_request_type"].items()]
    L.append(f"- Left out: {t['drafts_never_sent']} drafts never sent; {t['revisions_after_sending']} revisions made after "
             f"a first quote was sent ({t['revisions_per_deal'] if t['revisions_per_deal'] is not None else '-'} per deal "
             "with a sent quote).")
    if t["not_assessed_quotes"]:
        L.append("- Not assessed: " + ", ".join(f"{n} ({w})" for w, n in t["not_assessed_quotes"].items()) + ".")
    L.append("- Time spent before the quote existed isn't in it, and public holidays are not known. No published "
             "benchmark was found for the whole turnaround.")
    return L


# ---------- booking accuracy ----------

def booking_result(r):
    """pass, rejected, corrected, pending or unknown, for one check of one deal."""
    w, fixed = word(r.get("result")), word(r.get("corrected_fields"))
    none_fixed = re.search(r"(^|_)(no|not|without|zero|0)_(correct(ed|ion)|amend|change)", w)
    got = decision(re.sub(r"(?i)\b(with )?(no|not|without|zero|0)[ _-]+(correct(ed|ions?)|amend(ed|ments?)|changes?)([ _-]+(needed|required|made))?\b",
                          "", str(r.get("result") or "")) if none_fixed else r.get("result"))
    if got == "refused":
        return "rejected"
    if not none_fixed and re.search(r"(^|_)(corrected|corrections?|amended|fixed|with_changes)(_|$)", w):
        return "corrected"
    if got == "approved" or (none_fixed and not got):
        return "corrected" if fixed not in BLANK else "pass"
    return "pending" if got in ("", "open") else "unknown"


def booking_accuracy(m, path, policy, deals, won, forced, period):
    rows, cols = load(m, path, "booking_checks", forced, ("submitted_at",))
    for need in ("deal_id", "result"):
        if need not in cols:
            raise m.InputError(f"booking checks: no {need} column (looked for "
                               f"{', '.join(ALIASES['booking_checks'][need])})")
    won_ids, fy = {d["deal_id"] for d in won}, policy["fiscal_year_start_month"]
    by, skipped = defaultdict(list), Counter()
    for i, r in enumerate(rows):
        did = r.get("deal_id")
        if did not in won_ids:
            skipped["not a won deal in the deals file"] += 1
        elif yes(r.get("self_serve")):
            skipped["self-serve, no human check"] += 1
        elif r["_submitted_at"] and not period.known(r["_submitted_at"]):
            skipped["submitted after the as-of date"] += 1
        else:
            by[did].append((r["_submitted_at"], str(stamp(r.get("submitted_at")) or ""), i, r))
    out, na = [], {}
    for did, xs in sorted(by.items()):
        if len(xs) > 1 and any(x[0] is None for x in xs):
            na[did] = "several submissions and one has no readable date, so the first can't be told"
            continue
        day, _, _, r = min(xs, key=lambda x: (x[0] or dt.date.min, x[1], x[2]))
        if day is None and (period.lo or period.hi):
            na[did] = "no readable submission date"
            continue
        if day and not period.has(day):
            continue
        got = booking_result(r)
        if got in ("pending", "unknown"):
            na[did] = "first check not decided yet" if got == "pending" else f"result '{r.get('result')}' not recognised"
        reason = "" if got in ("pass", "pending", "unknown") else \
            (r.get("reason") or "").strip() or ("quiet correction" if got == "corrected" else "no reason given")
        out.append({"deal_id": did, "submitted_at": r.get("submitted_at", ""),
                    "month": day.strftime("%Y-%m") if day else "", "quarter": m.quarter_label(day, fy) if day else "",
                    "submissions": len(xs), "first_result": got, "reason": reason,
                    "corrected_fields": r.get("corrected_fields", "")})
    done = [r for r in out if r["first_result"] in ("pass", "rejected", "corrected")]

    def block(rs):
        return {**share(m, sum(r["first_result"] == "pass" for r in rs), len(rs), policy),
                "rejected": sum(r["first_result"] == "rejected" for r in rs),
                "corrected": sum(r["first_result"] == "corrected" for r in rs)}
    reasons, names = Counter(), {}
    for r in done:
        if r["reason"]:
            names.setdefault(word(r["reason"]), r["reason"])
            reasons[word(r["reason"])] += 1
    return {"period": period.text(), "all": block(done),
            "by_month": {k: block([r for r in done if r["month"] == k]) for k in sorted({r["month"] for r in done} - {""})},
            "by_quarter": {k: block([r for r in done if r["quarter"] == k])
                           for k in sorted({r["quarter"] for r in done} - {""})},
            "reasons": {names[k]: n for k, n in sorted(reasons.items(), key=lambda x: (-x[1], x[0]))},
            "won_deals_never_submitted": len(won_ids - set(by)),
            "rows_left_out": dict(skipped), "not_assessed_deals": na}, out


def booking_report(b):
    L = ["", "## Booking accuracy", ""]
    a = b["all"]
    if not a["n"]:
        L.append("- No won deal with a decided first check in the period.")
    else:
        L.append(f"- Approved on first submission: {a['k']} of {a['n']} won deals submitted ({a['share']:.0%}); "
                 f"{a['rejected']} rejected, {a['corrected']} passed only after a quiet correction, which counts as a failure.")
        if b["by_quarter"]:
            L.append("- By quarter: " + "; ".join(f"{q} {x['share']:.0%} ({x['k']} of {x['n']})"
                                                 for q, x in b["by_quarter"].items()) + ".")
        if b["reasons"]:
            L.append("- Reasons: " + ", ".join(f"{k} ({n})" for k, n in b["reasons"].items()) + ".")
    if b["not_assessed_deals"]:
        L.append(f"- Submitted but not in the share: {len(b['not_assessed_deals'])} (not decided yet, or unreadable; "
                 "listed in the summary).")
    L.append(f"- Won deals with no check in the log: {b['won_deals_never_submitted']}. A high rate can also mean a light "
             "check: sample the passed deals. One public company's target is 95%.")
    return L


# ---------- non-standard deal share ----------

def rank_of(m, approver, policy):
    return m.approver_rank(approver or "", policy)


def element_types(m, d, x, policy):
    """The wiki's types of non-standard element this won deal carries; a deal can have several."""
    got = set()
    tiers = m.tiers_for(d, policy)
    if (rank_of(m, tiers[m.tier_index(d.get("approval_basis", d["discount"]), policy, tiers)]["approver"], policy) or 0) > 0:
        got.add("discount_above_band")
    codes = {i["code"] for i in d["issues"]}
    if "payment_terms" in codes:
        got.add("payment_terms")
    if "term_range" in codes and d["term_known"]:
        got.add("term_length_or_ramp")
    if d.get("custom_lines"):
        got.add("custom_product")
    for t in d["terms"]:
        got.add(next((name for name, pat in TERM_TYPES if re.search(pat, t)), "other_term"))
    std = policy.get("standard_billing_frequencies")
    if std and x.get("billing_frequency") and word(x["billing_frequency"]) not in {word(s) for s in std}:
        got.add("billing_frequency")
    if redline(x.get("redlined")):
        got.add("redlines")
    return [t for t in TYPES if t in got]


def approvals_by_deal(m, path, forced):
    """The latest request per deal and approval level, from the approval log."""
    if not path:
        return {}, False
    rows, cols = m.read_table(path, "approvals")
    if "deal_id" not in cols or "decided_at" not in cols or "level" not in cols:
        return {}, False
    sh = [dict(r) for r in rows]
    m.convert_file_dates(sh, "approvals", [c for c in ("requested_at", "decided_at") if c in cols], {"parse_failures": {}}, forced)
    if m.withheld("approvals"):
        return {}, False
    best = {}
    for i, (r, s) in enumerate(zip(rows, sh)):
        req = s.get("requested_at") if isinstance(s.get("requested_at"), dt.date) else dt.date.min
        key = (req, str(stamp(r.get("requested_at")) or ""), i)
        at = (r.get("deal_id"), word(r.get("level")))
        if r.get("deal_id") and (at not in best or key > best[at][0]):
            dec = s.get("decided_at") if isinstance(s.get("decided_at"), dt.date) else None
            said = decision(r.get("decision"))
            best[at] = (key, {"level": r.get("level"), "ok": dec is not None and said in ("approved", ""), "on": dec,
                              "unread": r.get("decision") if said == "unknown" else None})
    out = defaultdict(list)
    for (did, _), (_, v) in best.items():
        out[did].append(v)
    return out, True


def non_standard(m, deals_rows, deal_cols, policy, won, log, has_log, main_cols, period):
    xs = {}
    for r in deals_rows:
        x = xs.setdefault(r.get("deal_id"), {})
        for k, v in r.items():
            if v not in (None, "") and not x.get(k):
                x[k] = v
    fy = policy["fiscal_year_start_month"]
    can_approve = has_log or {"approver_role", "approved_at"} <= main_cols
    out, auto, outside = [], [], 0
    for d in sorted(won, key=lambda d: d["deal_id"]):
        x = xs.get(d["deal_id"], {})
        day = m.date(d.get("close_date"))
        if (day is None and (period.lo or period.hi)) or (day is not None and not period.has(day)):
            outside += 1
            continue
        if yes(x.get("auto_renewed")) and not yes(x.get("terms_changed")):
            auto.append(d["deal_id"])
            continue
        types = element_types(m, d, x, policy)
        row = {"deal_id": d["deal_id"], "account": d.get("account", ""), "quarter": m.quarter_label(day, fy) if day else "",
               "value": round(d["net_total"], 2), "currency": d.get("currency") or ("unstated" if d.get("_many_currencies") else ""), "non_standard": "yes" if types else "no",
               "types": ";".join(types), "required_approver": "", "approvals_complete": "", "approval_gap": ""}
        if types:
            need = max(1, rank_of(m, d.get("required_approver"), policy) or 0)
            row["required_approver"] = d.get("required_approver") if need == (
                rank_of(m, d.get("required_approver"), policy) or 0) else "any approver"
            if can_approve and day:
                logged = log.get(d["deal_id"], [])
                have = [(rank_of(m, a["level"], policy), a["on"]) for a in logged if a["ok"]]
                if d.get("approver_role"):
                    have.append((rank_of(m, d["approver_role"], policy), x.get("_approved_at")))
                high = [on for rk, on in have if rk is not None and rk >= need]
                gap = ""
                if not high:
                    odd = [a["unread"] for a in logged if a["unread"]]
                    gap = f"decision '{odd[0]}' not recognised, so not counted as an approval" if odd else \
                        "no approval at the level needed"
                elif not any(on and on <= day for on in high):
                    gap = "approval not dated" if not any(high) else "approved after signature"
                elif any(not a["ok"] or a["on"] > day for a in logged):
                    gap = "a logged approval was refused, still open or after signature"
                row["approvals_complete"], row["approval_gap"] = "no" if gap else "yes", gap
        out.append(row)

    def block(rs):
        bad = [r for r in rs if r["types"]]
        value = {}
        for c in sorted({r["currency"] for r in rs}):
            tot = sum(r["value"] for r in rs if r["currency"] == c)
            ns = sum(r["value"] for r in bad if r["currency"] == c)
            value[c or "unstated"] = {"non_standard": round(ns, 2), "won": round(tot, 2),
                                      "share": round(ns / tot, 4) if tot > 0 else None}
        judged = [r for r in bad if r["approvals_complete"]]
        return {**share(m, len(bad), len(rs), policy), "value": value,
                "approval_completeness": share(m, sum(r["approvals_complete"] == "yes" for r in judged), len(judged), policy)
                if can_approve else {"not_assessed": "needs each deal's approver and approval date, or the "
                                                     "approval requests log"}}
    na = {}
    if "nonstandard_terms" not in main_cols:
        for t in ("renewal_or_uplift", "roadmap_dependency", "other_term"):
            na[t] = "no non-standard terms column"
        if "redlined" not in deal_cols:
            na["redlines"] = "no non-standard terms or redline column"
    if "payment_terms" not in main_cols:
        na["payment_terms"] = "no payment terms column"
    if not policy.get("standard_billing_frequencies") or "billing_frequency" not in deal_cols:
        na["billing_frequency"] = "needs each deal's billing frequency and the list of approved ones"
    if "term_months" not in main_cols and "nonstandard_terms" not in main_cols:
        na["term_length_or_ramp"] = "no term or non-standard terms column"
    odd = Counter(str(x.get("redlined")).strip() for d, x in ((r["deal_id"], xs.get(r["deal_id"], {})) for r in out)
                  if x.get("redlined") not in (None, "") and redline(x["redlined"]) is None)
    res = {"period": period.text(), "all": block(out), "redlined_not_read": dict(sorted(odd.items())),
           "by_quarter": {q: block([r for r in out if r["quarter"] == q]) for q in sorted({r["quarter"] for r in out} - {""})},
           "by_type": {t: (None if t in na and not any(t in r["types"].split(";") for r in out) else
                           sum(t in r["types"].split(";") for r in out)) for t in TYPES},
           "types_not_assessed": na, "auto_renewed_left_out": auto,
           "auto_renewals": "left out" if "auto_renewed" in deal_cols else
           "can't be told apart in this export, so any are still in the base",
           "value_basis": "net contract value of the deal's lines: one year of recurring value plus one-time fees"}
    return res, out


def non_standard_report(ns, money):
    a = ns["all"]
    L = ["", "## Non-standard deal share", ""]
    if not a["n"]:
        return L + ["- No won deal closed in the period."]

    def val(b):
        return ", ".join(f"{x['share']:.0%} of {money(x['won'], None if c == 'unstated' else c)}" for c, x in b["value"].items()
                         if x["share"] is not None) or "-"

    def done(b):
        c = b["approval_completeness"]
        return "not assessed" if "not_assessed" in c else f"{c['k']} of {c['n']}"
    L.append(f"- {a['k']} of {a['n']} won deals ({a['share']:.0%}) carried at least one non-standard element; by value "
             f"{val(a)}.")
    L += ["", "| Quarter | Non-standard | Share | By value | Every approval before signature |", "|---|---|---|---|---|"]
    L += [f"| {q} | {b['k']} of {b['n']} | {b['share']:.0%} | {val(b)} | {done(b)} |" for q, b in ns["by_quarter"].items()]
    L += ["", "- By type (a deal can count in several): " + ", ".join(
        f"{t.replace('_', ' ')} {n}" for t, n in ns["by_type"].items() if n) + "."]
    if ns["types_not_assessed"]:
        L.append("- Not assessed: " + "; ".join(f"{t.replace('_', ' ')} ({w})" for t, w in ns["types_not_assessed"].items()) + ".")
    if ns["redlined_not_read"]:
        L.append("- Redline values that say neither yes nor no, so not counted as a redline: "
                 + ", ".join(f"{k} ({n})" for k, n in ns["redlined_not_read"].items()) + ".")
    c = a["approval_completeness"]
    L.append(f"- Approvals: {c['not_assessed']}." if "not_assessed" in c else
             f"- Every required approval dated on or before signature: {c['k']} of {c['n']} non-standard deals; "
             f"{c['n'] - c['k']} {'has' if c['n'] - c['k'] == 1 else 'have'} no such approval on record.")
    L.append(f"- Automatic renewals on unchanged terms: {ns['auto_renewals']}"
             + (f" ({len(ns['auto_renewed_left_out'])})" if ns["auto_renewed_left_out"] else "") + ".")
    L.append("- A low share can mean terms are agreed off the record: sample signed contracts each quarter.")
    return L


# ---------- quote data integrity ----------

def at_quote_stage(stage, policy):
    own = policy.get("quote_stages")
    if own:
        return word(stage) in {word(s) for s in own}
    return any(w in word(stage) for w in PROPOSAL_WORDS)


def quote_data_integrity(m, dp, quotes, qcols, lines_path, policy, by_id, deal_rows, deal_cols, forced, period):
    if "quote_id" not in qcols:
        return {"not_assessed": "the quotes file has no quote_id column"}, []
    tol = dp.setting(policy, "quote_order_tolerance_pct")
    extra, products, amounts = {}, defaultdict(set), defaultdict(list)
    for r in deal_rows:
        x = extra.setdefault(r.get("deal_id"), {})
        for k, v in r.items():
            if v not in (None, "") and x.get(k) in (None, ""):
                x[k] = v
        if isinstance(r.get("opportunity_amount"), (int, float)):
            amounts[r.get("deal_id")].append(r["opportunity_amount"])
    for d in by_id.values():
        products[d["deal_id"]] = {word(li.get("product")) for li in d["lines"] if li.get("product")}
    rows = [q for q in quotes if q.get("quote_id") and not is_test(q)]
    tests = sum(1 for q in quotes if is_test(q))
    ex = []

    def add(check, did, qid, detail):
        d = by_id.get(did) or {}
        ex.append({"check": check, "deal_id": did or "", "quote_id": qid or "", "rep": d.get("rep", ""),
                   "deal_status": d.get("outcome", ""), "detail": detail})

    # 1. orphans: of the quotes created in the period
    if "created" in qcols:
        made = [q for q in rows if period.has(q["_created"])]
        undated = sum(1 for q in rows if q["_created"] is None)
    else:
        made, undated = ([] if period.lo or period.hi else rows), 0
    orphan = [q for q in made if not q.get("deal_id")]
    for q in orphan:
        add("orphan quote", "", q["quote_id"], "no opportunity on the quote")
    res = {"period": period.text(), "orphan_quotes": {**share(m, len(orphan), len(made), policy),
                                                      "quotes_without_created_date": undated,
                                                      "quotes_for_deals_not_in_the_file": len(
                                                          {q["quote_id"] for q in made if q.get("deal_id")
                                                           and q["deal_id"] not in by_id})}}
    # 2. missing: open deals at the quote stage or later, plus deals won in the period
    has_primary, quoted = "primary" in qcols, defaultdict(list)
    for i, q in enumerate(rows):
        if q.get("deal_id"):
            quoted[q["deal_id"]].append((q["_created"] or dt.date.min, i, q))
    primary = {}
    for did, qs in quoted.items():
        pick = [x for x in qs if dp.is_true(x[2].get("primary"))] if has_primary else qs
        if pick:
            primary[did] = max(pick, key=lambda x: x[:2])[2]
    won = [d for d in by_id.values() if d["outcome"] == "won" and
           (period.has(m.date(d.get("close_date"))) or (m.date(d.get("close_date")) is None and not (period.lo or period.hi)))]
    opened = [d for d in by_id.values() if d["outcome"] == "open"]
    self_serve = [d["deal_id"] for d in won + opened if yes(extra.get(d["deal_id"], {}).get("self_serve"))]

    def missing(ds):
        base = [d for d in ds if d["deal_id"] not in set(self_serve)]
        gone = sorted(d["deal_id"] for d in base if d["deal_id"] not in primary)
        for did in gone:
            add("missing quote", did, "", "quotes exist but none is marked primary" if quoted.get(did) else "no quote")
        return {**share(m, len(gone), len(base), policy), "deals": gone}
    late = [d for d in opened if at_quote_stage(extra.get(d["deal_id"], {}).get("deal_stage"), policy)]
    res["missing_quotes"] = {"won": missing(won), "open": missing(late) if "deal_stage" in deal_cols else
                             {"not_assessed": "the deals file has no stage column"},
                             "self_serve_left_out": len(self_serve),
                             "primary_rule": "the quote marked primary" if has_primary else
                             "no primary column: any quote counts, the latest is read as primary"}
    if "deal_stage" in deal_cols:
        n, k = (sum(res["missing_quotes"][s][f] for s in ("won", "open")) for f in ("n", "k"))
        res["missing_quotes"]["all"] = share(m, k, n, policy)
    # 3. incomplete: of the quotes sent in the period
    by_q = defaultdict(list)
    if lines_path:
        lrows, lcols = load(m, lines_path, "quote_lines", forced)
        need = [c for c in ("quote_id", "product", "quantity", "net_price") if c not in lcols]
        if need:
            raise m.InputError("quote lines: no " + ", ".join(need) + " column")
        for ln in lrows:
            by_q[ln.get("quote_id")].append(ln)
    if not lines_path:
        res["incomplete_quotes"] = {"not_assessed": "needs the quotes' lines (quote, product, quantity, price)"}
    elif not {"sent_at", "quote_status"} & qcols:
        res["incomplete_quotes"] = {"not_assessed": "the quotes file has no sent time or status, so sent quotes can't be "
                                                    "told from drafts"}
    else:
        sent = [q for q in rows if (period.has(q["_sent_at"]) if "sent_at" in qcols else
                                    word(q.get("quote_status")) in SENT_WORDS and
                                    (period.has(q["_created"]) or not (period.lo or period.hi)))]

        def blank(v):      # empty, or a number made of zeros only, whatever its separators and currency
            return not re.search(r"[1-9]", str(v or ""))
        bad = []
        for q in sent:
            gaps = []
            for i, ln in enumerate(by_q.get(q["quote_id"], []), 1):
                lack = [n for n, miss in (("product", not ln.get("product")), ("quantity", blank(ln.get("quantity"))),
                                          ("price", blank(ln.get("net_price")) and not yes(ln.get("approved_free")))) if miss]
                if lack:
                    gaps.append(f"line {i}: no {', '.join(lack)}")
            if gaps:
                bad.append(q)
                add("incomplete quote", q.get("deal_id"), q["quote_id"], "; ".join(gaps))
        res["incomplete_quotes"] = {**share(m, len(bad), len(sent), policy),
                                    "sent_quotes_with_no_lines_in_the_file": sum(1 for q in sent if q["quote_id"] not in by_q)}
    # 4. mismatches: open deals plus deals won in the period that have a primary quote
    qprod = {k: {word(x.get("product")) for x in v if x.get("product")} for k, v in by_q.items()}
    compared = Counter()

    def mismatch(ds):
        n, off, blank_ones = 0, [], []
        for d in ds:
            q, x = primary.get(d["deal_id"]), extra.get(d["deal_id"], {})
            if q is None:
                continue
            diffs, seen = [], 0
            qa, oa = q.get("quote_total"), x.get("opportunity_amount")
            qc = (q.get("_cur") or {}).get("quote_total") or str(q.get("currency") or "").strip().upper() or None
            oc = (x.get("_cur") or {}).get("opportunity_amount") or str(x.get("currency") or "").strip().upper() or None
            if qc and oc:
                seen += 1
                compared["currency"] += 1
                if qc != oc:
                    diffs.append(f"currency: {oc} on the deal, {qc} on the quote")
            def off_by(v):
                return abs(round(v * 100) - round(qa * 100)) * 100 > abs(round(qa * 100)) * tol + 1e-6
            lines = amounts[d["deal_id"]]
            if len(lines) > 1 and isinstance(qa, (int, float)):     # one row per line: the amounts add up
                total = math.fsum(lines)
                if len(set(lines)) > 1 or not off_by(total):        # the same on each row: the deal's own amount repeated
                    oa = total
            if isinstance(qa, (int, float)) and isinstance(oa, (int, float)) and not (qc and oc and qc != oc):
                seen += 1
                compared["amount"] += 1
                if off_by(oa):
                    diffs.append(f"amount: {oa:,.2f} on the deal, {qa:,.2f} on the quote")
            qt, ot = m.parse_term(q["term_months"]) if q.get("term_months") else None, d["term"] if d["term_known"] else None
            if qt and ot:
                seen += 1
                compared["term"] += 1
                if abs(qt - ot) > 1e-9:
                    diffs.append(f"term: {ot:g} months on the deal, {qt:g} on the quote")
            qs, os_ = q["_start_date"], x.get("_contract_start")
            if qs and os_:
                seen += 1
                compared["start date"] += 1
                if qs != os_:
                    diffs.append(f"start date: {os_} on the deal, {qs} on the quote")
            a, b = products.get(d["deal_id"]), qprod.get(q["quote_id"])
            if a and b:
                seen += 1
                compared["products"] += 1
                if a != b:
                    diffs.append("products: " + "; ".join(
                        t for t in (("only on the deal: " + ", ".join(sorted(a - b))) if a - b else "",
                                    ("only on the quote: " + ", ".join(sorted(b - a))) if b - a else "") if t))
            if not seen:
                blank_ones.append(d["deal_id"])
                continue
            n += 1
            if diffs:
                off.append(d["deal_id"])
                add("quote-opportunity mismatch", d["deal_id"], q["quote_id"], "; ".join(diffs))
        return {**share(m, len(off), n, policy), "deals": sorted(off), "nothing_to_compare": len(blank_ones)}
    w, o = mismatch(won), mismatch(opened)
    res["mismatches"] = {"won": w, "open": o, "all": share(m, w["k"] + o["k"], w["n"] + o["n"], policy),
                         "fields_compared": {f: compared[f] for f in ("amount", "products", "term", "currency", "start date")},
                         "tolerance_pct": tol}
    if not w["n"] + o["n"]:
        res["mismatches"] = {"not_assessed": "no deal has a primary quote with a field to compare (amount, currency, "
                                             "term, start date or products on both the deal and the quote)"}
    res["test_quotes_left_out"] = tests
    return res, ex


def integrity_report(r):
    L = ["", "## Quote data integrity", ""]
    if "not_assessed" in r:
        return L + [f"- Not assessed: {r['not_assessed']}."]
    L += ["| Check | Count | Base | Share |", "|---|---|---|---|"]

    def line(name, b, base):
        L.append(f"| {name} | not assessed: {b['not_assessed']} | - | - |" if "not_assessed" in b else
                 f"| {name} | {b['k']} | {b['n']} {base} | {'-' if b['share'] is None else format(b['share'], '.1%')} |")
    line("Orphan quotes", r["orphan_quotes"], "quotes created")
    line("Missing quotes, won", r["missing_quotes"]["won"], "won deals")
    line("Missing quotes, open", r["missing_quotes"]["open"], "open deals at the quote stage or later")
    line("Incomplete quotes", r["incomplete_quotes"], "quotes sent")
    if "not_assessed" in r["mismatches"]:
        line("Quote-opportunity mismatches", r["mismatches"], "")
    else:
        line("Quote-opportunity mismatches, won", r["mismatches"]["won"], "won deals with a primary quote")
        line("Quote-opportunity mismatches, open", r["mismatches"]["open"], "open deals with a primary quote")
        none = [f for f, n in r["mismatches"]["fields_compared"].items() if not n]
        L += ["", f"- Primary quote: {r['missing_quotes']['primary_rule']}."
              + (f" Not compared, no data on both sides: {', '.join(none)}." if none else "")]
    L.append("- Each should be close to zero. A won deal's mismatch goes on to billing: fix those first "
             "(`quote_integrity_exceptions.csv`). Low counts can also mean quotes made outside the system.")
    return L


def run(m, dp, a, policy, by_id, won, forced, as_of, main_cols):
    """Summary keys, report lines and [(file, columns, rows)] for the inputs given."""
    period = Period(m, policy, as_of)
    keys, lines, files = {}, [], []
    drows, dcols = load(m, a.deals, "deal_extra", forced, ("close_date", "contract_start", "requested_at", "approved_at"),
                        ("opportunity_amount",))
    log, has_log = approvals_by_deal(m, getattr(a, "approval_requests", None), forced)
    ns, rows = non_standard(m, drows, dcols, policy, won, log, has_log, main_cols, period)
    keys["non_standard_share"] = ns
    lines += non_standard_report(ns, m.money)
    files.append(("non_standard_deals.csv", ["deal_id", "account", "quarter", "value", "currency", "non_standard", "types",
                                            "required_approver", "approvals_complete", "approval_gap"], rows))
    if getattr(a, "quotes", None):
        quotes, qcols = load(m, a.quotes, "quote_extra", forced, ("created", "ready_at", "approval_requested_at", "approved_at", "sent_at", "start_date"), ("quote_total",))
        why = m.withheld("quotes")
        t, rows = ({"not_assessed": why.rstrip(".")}, []) if why else quote_turnaround(m, dp, quotes, qcols, policy, period)
        keys["quote_turnaround"] = t
        lines += quote_turnaround_report(t)
        if rows:
            files.append(("quote_turnaround.csv", list(rows[0]), rows))
        r, ex = quote_data_integrity(m, dp, quotes, qcols, getattr(a, "quote_lines", None), policy, by_id, drows, dcols,
                                     forced, period)
        keys["quote_data_integrity"] = r
        lines += integrity_report(r)
        if "not_assessed" not in r:
            files.append(("quote_integrity_exceptions.csv", ["check", "deal_id", "quote_id", "rep", "deal_status", "detail"],
                          ex))
    else:
        keys["quote_turnaround"] = {"not_assessed": "needs --quotes"}
        keys["quote_data_integrity"] = {"not_assessed": "needs --quotes"}
    if getattr(a, "booking_checks", None):
        b, rows = booking_accuracy(m, a.booking_checks, policy, by_id, won, forced, period)
        keys["booking_accuracy"] = b
        lines += booking_report(b)
        files.append(("booking_checks.csv", ["deal_id", "submitted_at", "month", "quarter", "submissions", "first_result",
                                            "reason", "corrected_fields"], rows))
    else:
        keys["booking_accuracy"] = {"not_assessed": "needs --booking-checks, order management's log of booking checks"}
    return keys, lines, files
