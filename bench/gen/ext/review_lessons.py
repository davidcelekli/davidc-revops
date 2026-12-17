"""Cohort 3: the general lessons of three independent reviews, as checks that stay.

Each class is the idea behind a finding, not its example: words, names, sizes, dates and currency are drawn again for every
company, and beside each trap stands an ordinary twin where the opposite answer is right, so a tool that always says "not
assessed" or "unclear" fails too. Expected values come from the rows written here, the wiki pages in WIKI and the documented
rules in BASIS. No skill is imported or run. Finding types ending in _stretch are asked for by a review but not promised by
the skill's text: they are reported apart and never gate."""
import common as cm
from ext.new_common import EXTRA_PEOPLE, SCRIPTS, YES, Day, Grader, Lane, Retry, apart, business_hours, exactly, find, median, ptr, rnd, row  # noqa: F401
import csv
import datetime as dt
import io
import json

SUB, RUN = "les", "x-les-"
PY = {**SCRIPTS, "deal-journeys": "revops-stage-conversion/scripts/deal_journeys.py", "quota-capacity": "revops-quota-capacity/scripts/quota_capacity.py",
      "onboarding-support": "revops-onboarding-support/scripts/onboarding_support.py"}
CX = "{skills}/revops-contract-extract/scripts"
PAPER = "failure-modes/booked-deal-differs-from-contract.md"
WIKI = {  # finding type -> the page behind the expected value
    "les_approval_words": "metrics/non-standard-deal-share.md", "les_booking_words": "metrics/booking-accuracy.md", "les_redline_words": "failure-modes/redlines-on-every-deal.md",
    "les_odd_date": "failure-modes/forecast-call-on-stale-data.md", "les_borrowed_order": "failure-modes/conflicting-metric-definitions.md", "les_order_vote": "metrics/quota-attainment.md",
    "les_stage_times": "metrics/lead-stage-conversion-rate.md", "les_content_join": "metrics/enablement-content-usage.md", "les_snapshot_join": "metrics/pipeline-coverage.md",
    "les_zero_is_a_result": "metrics/pipeline-coverage.md", "les_first_date": "metrics/close-date-push-rate.md", "les_direction": "metrics/stakeholders-per-opportunity.md",
    "les_meeting_words": "metrics/stakeholders-per-opportunity.md", "les_lost_words": "failure-modes/churn-not-classified.md", "les_contact_words": "failure-modes/contact-only-at-renewal.md",
    "les_red_upsell": "failure-modes/health-score-not-validated.md", "les_charge_words": "metrics/remaining-performance-obligations.md", "les_seller_titles": "metrics/territory-potential-balance.md",
    "les_deal_types": "metrics/onboarding-duration.md", "les_paper_relation": PAPER, "les_paper_change": PAPER, "les_claim": PAPER}
BASIS = {  # finding type -> the sentence of the skill's own text that the key follows, shortened
    "les_approval_words": "deal-desk method, Approval completeness: the decision is read as for Booking accuracy (waiting first, then a refusal in any negated form, then a yes); an unrecognised word does not count and is named",
    "les_booking_words": "deal-desk method, Booking accuracy: the first submission decides; other wording is listed, not counted", "les_redline_words": "deal-desk method, redlines: N/A, - and unknown count as blank",
    "les_odd_date": "every method, Dates: an odd value is listed and left unread, the rest is computed", "les_borrowed_order": "deal-desk, renewals and billing methods, Dates and Day/month order: a file that shows nothing follows the order the run's other files agree on",
    "les_order_vote": "quota method, Day/month order: two thirds of the telling dates decide; a split file that no other file settles is not assessed", "les_stage_times": "lead method, Lead stage conversion: a later stage within 90 days converts; a blank later stage is a real 0%",
    "les_content_join": "win-loss method, Does the file join: no match is not assessed, a match that nobody used is a real 0%", "les_snapshot_join": "pipeline method, IDs that don't join: under 90% matched is not used",
    "les_zero_is_a_result": "pipeline method, Coverage: a conversion of 0% is a result, not a missing one", "les_first_date": "pipeline method, Close-date push rate: a snapshot within 31 days of creation, else unknown",
    "les_direction": "stage-conversion method, Engaged: direction counts only where the file can show a reply", "les_meeting_words": "stage-conversion method, contacts_engaged: attended, not cancelled or only invited",
    "les_lost_words": "renewals method, Churn not classified: negated forms are read first", "les_contact_words": "renewals method, Contact only at renewal: a conversation that didn't happen doesn't count",
    "les_red_upsell": "renewals method, New accounts: an old customer whose first row is new keeps its band", "les_charge_words": "billing method, RPO: the fees of the term less what was billed of them",
    "les_seller_titles": "territories method, Leaders who own a few accounts: a title on neither list is counted and asked about", "les_deal_types": "onboarding method: renewal and expansion words are read before new",
    "les_paper_relation": "contract method, Earlier orders and agreements: the thing acted on decides; never silent on a numbered paper",
    "les_paper_change": "contract method, Contract family: from A to B with any verb is a change; withdrawn, draft and merely discussed changes set no value",
    "les_claim": "contract method, Verify step 6: negated, asked for, turned down, past, conditional or about something else is not a pass"}
# Every company runs all the classes; siblings of one idea take turns, so that nobody gets more than 120 checks: (how many, the ring)
TURNS = {
    "odd-date": (3, [(s, "odd-date") for s in ("deal-desk", "billing-collections", "quota-capacity", "lead-lifecycle", "win-loss", "pipeline-forecast", "deal-journeys", "renewals", "onboarding-support")]),
    "order": (2, [(s, "order") for s in ("deal-desk", "renewals", "billing-collections")]),
    "abroad": (1, [("deal-desk", "words-abroad"), None]),
    "lead": (3, [("lead-lifecycle", x) for x in ("untimed", "filled-in-later", "untimed-sal", "two-meetings", "no-column")]),
    "content": (3, [("win-loss", x) for x in ("two-forms", "mailboxes", "nobody", "few-join", "no-ids-join")]),
    "snapshot": (2, [("pipeline-forecast", x) for x in ("two-forms", "no-ids-join", "none-won", "some-join")]),
    "direction": (2, [("deal-journeys", x) for x in ("no-direction", "one-outbound", "one-inbound")]),
    "charge": (3, [("billing-collections", x) for x in ("fee-words", "unknown-charge", "no-type-column", "stage-codes")]),
    "relation": (4, [("doc-extract", f"rel-{x}") for x in ("beside-plain", "whole", "may", "named", "price", "beside", "renewal", "word")]),
    "family": (4, [("doc-extract", f"fam-{x}") for x in ("signed", "talk", "withdrawn", "kept", "draft", "from-to")]),  # any four hold a signed change that counts
}
UNREADABLE = ("TBD", "31/02/2026", "n/a", "soon", "45/13/2026", "2026-13-05", "to be agreed", "Q3?")  # says nothing about day or month first either


class Lessons(Lane):
    """The lane of the new outputs with its own folder, run names and random stream."""
    def __init__(self, world, data_dir):
        super().__init__(world, data_dir)
        self.order = "mdy" if self.cur == "USD" else "dmy"  # how this company writes a date by hand
        self.idx = int(cm.sha(self.slug + "/lessons/2")[:8], 16)  # this company's own number: which words it gets
        self.rest = set()  # runs of a ring that are another company's turn
        for name, (k, ring) in TURNS.items():
            at_ = int(cm.sha(f"{self.slug}/lessons/{name}")[:8], 16)
            self.rest |= {ring[(at_ + j) % len(ring)] for j in range(k, len(ring))}

    def run(self, part):
        jobs, checks, why = len(self.jobs), len(self.checks), []
        for self.attempt in range(400):
            try:
                return part(self, cm.stream(self.c["seed"], f"{self.slug}/review_lessons/{part.__name__}/{self.attempt}"))
            except Retry as e:
                why.append(str(e))
                del self.jobs[jobs:], self.checks[checks:]
        raise RuntimeError(f"{self.slug} {part.__name__}: no clean draw; {why[-3:]}")

    def local(self, day, order=None, time=""):
        y, m, d = cm.ymd(day)
        return (f"{m:02d}/{d:02d}/{y}" if (order or self.order) == "mdy" else f"{d:02d}/{m:02d}/{y}") + (f" {time}" if time else "")

    def put(self, skill, run, name, body):
        if (skill, run) in self.rest:
            return ""
        path = self.dir / f"{skill}-x" / SUB / run / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, list):
            cols, buf = list(dict.fromkeys(k for r in body for k in r)), io.StringIO()
            out = csv.writer(buf, lineterminator="\n")
            out.writerow([c.replace("_", " ").title() for c in cols] if self.odd else cols)
            out.writerows([cm.iso(v) if isinstance(v, Day) else f"{v:.2f}" if isinstance(v, float) else "" if v is None else v for v in (r.get(c) for c in cols)] for r in body)
            body = buf.getvalue()
        elif not isinstance(body, str):
            body = json.dumps(body, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
        path.write_bytes(body.encode("utf-8"))
        return f"{{data}}/{skill}-x/{SUB}/{run}/{name}"

    def launch(self, skill, run, files, **args):
        """files: {flag: rows or a config}. One job, one input file per flag."""
        argv = ["python3", "{skills}/" + PY[skill]]
        for flag, body in files.items():
            argv += [f"--{flag}", self.put(skill, run, flag.replace("-", "_") + (".csv" if isinstance(body, list) else ".json"), body)]
        for flag, v in args.items():
            argv += [f"--{flag.replace('_', '-')}", str(v)]
        self.steps(skill, run, [{"name": "run", "argv": argv + ["--as-of", "{as_of}", "--out", "{run}"]}])

    def steps(self, skill, run, steps):
        if (skill, run) not in self.rest:
            self.jobs.append({"skill": skill, "run": RUN + run, "phase": 4, "steps": steps})

    def grade(self, kind, skill, run):
        return Mark(self, kind, skill, run, WIKI[kind.removesuffix("_stretch")], {})


class Mark(Grader):
    def add(self, cls, tag, file, loc, expect, note, requires=None, hard=False):
        if (self.skill, self.run_) in self.o.rest:
            return
        base = self.kind.removesuffix("_stretch")
        c = {"id": f"les-{self.kind[4:].replace('_', '-')}-{self.run_}-{tag}", "skill": self.skill, "run": RUN + self.run_, "class": cls, "finding_type": self.kind, "output_file": file,
             "locate": loc, "expect": expect, "note": f"{note}; basis={BASIS[base]}; wiki={self.page}"}
        if requires:
            c["requires"] = requires
        if hard:
            c["hard"] = True
        self.o.checks.append(c)

    def either(self, tag, file, locs, note):
        self.yes(tag, file, {"kind": "any_of", "of": list(locs)}, note)


def some(o, r, pool, k):
    """k of the pool: the first by the company's own number, the others drawn."""
    first = pool[(o.idx + len(pool)) % len(pool)]
    return [first] + r.sample([x for x in pool if x != first], k - 1)


def text(rx, **kw):
    return {"kind": "text", "regex": rx, **kw}


def stamp(day, hour, minute=0):
    return f"{cm.iso(day)} {hour:02d}:{minute:02d}"


def at(day, hour):
    return dt.datetime.combine(cm.D0 + dt.timedelta(days=int(day)), dt.time(hour))


# ================================================================== deal desk: words for yes and no

DESK, DS, DF = "deal-desk", "deal_desk_summary.json", "non_standard_deals.csv"
NO_WORDS = ("Disapproved", "Not approved", "Unapproved", "Approval refused", "Was not accepted", "Denied", "Declined by CFO", "Hasn't been approved", "Never approved", "Approval not given", "Rejected", "Can't approve this", "Did not approve")
OK_WORDS = ("Approved", "Accepted", "Approved (replaces the expired quote)", "Accepted - supersedes the rejected draft", "Approved; cancellation fee waived", "APPROVED", "Approved, no changes needed", "approved by email")
WAIT_WORDS = ("Not yet approved", "Awaiting approval", "Pending", "Waiting for approval", "Approval pending")
NO_ABROAD = ("Abgelehnt", "Nicht genehmigt", "Rechazado", "No aprobado", "Refusé", "Non approuvé", "Niet goedgekeurd", "Não aprovado", "Avslått", "Non approvato", "Odrzucono")
OK_ABROAD = ("Genehmigt", "Aprobado", "Approuvé", "Goedgekeurd", "Aprovado", "Godkjent", "Approvato", "Zatwierdzone")
FAILED = ("Did not pass", "Not accepted", "Disapproved", "Incorrect", "Didn't pass first check", "Unapproved", "Failed", "Declined", "Not passed", "Wasn't accepted", "Returned to sales")
PASSED = ("Passed", "Approved", "Accepted", "Pass")
NO_REDLINE, REDLINE = ("N/A", "-", "unknown", "n/a", "No"), ("yes", "Redlined", "2", "Yes", "3")
TIERS = [{"max_discount": 10, "approver": "none"}, {"max_discount": 20, "approver": "Manager"}, {"max_discount": 100, "approver": "CFO"}]


def desk_deal(o, did, close, pct=0, write=Day, **kw):
    i = int(did[-2:])
    return {"deal_id": did, "account": o.names[i % len(o.names)], "rep": o.sellers[i % 4], "segment": "Mid-market", "status": "won", "close_date": write(close), "product": "Core plan", "quantity": 1,
            "list_price": f"{o.cur} {o.unit:.2f}", "net_price": f"{o.cur} {o.unit * (1 - pct / 100):.2f}", "discount_pct": pct, "term_months": 12, "payment_terms": "Net 30", "contract_start": write(close + 1), "uplift_pct": 5,
            "nonstandard_terms": "", "approver_role": "", "approved_at": "", "discount_reason": "volume" if pct else "", "redlined": "", **kw}


def desk_files(o, deals, logs, checks, quotes=None):
    book = [{"product": "Core plan", "unit": "year", "list_price": f"{o.cur} {o.unit:.2f}", "charge_type": "recurring"}]
    out = {"deals": deals, "price-book": book, "approval-requests": logs, "booking-checks": checks, "policy": {"tiers": TIERS, "term_min": 12, "term_max": 36, "standard_uplift_pct": 5, "standard_payment_terms": ["net_30"]}}
    return {**out, "quotes": quotes} if quotes else out


def desk_words(o, r):
    """Every discount of 17% needs a manager. The log says who said yes, in the words people use."""
    for run, no, ok, wait in (("words", some(o, r, NO_WORDS, 3 + o.scale), some(o, r, OK_WORDS, 3), some(o, r, WAIT_WORDS, 1)), ("words-abroad", some(o, r, NO_ABROAD, 3), ["Approved"], [])):
        abroad = run == "words-abroad"
        foreign = some(o, r, OK_ABROAD, 1) if abroad else []
        deals, logs, checks = [], [], []
        said = [(w, "no") for w in no] + [(w, "yes") for w in ok] + [(w, "wait") for w in wait] + [(w, "abroad") for w in foreign]
        r.shuffle(said)
        for i, (w, kind) in enumerate(said):
            close = o.asof - 80 + 3 * i
            deals.append(desk_deal(o, f"LW{i:02d}", close, pct=17))
            logs.append({"request_id": f"LR{i:02d}", "deal_id": f"LW{i:02d}", "level": "Manager", "requested_at": stamp(close - 6, 10), "decided_at": stamp(close - 5, 11), "decision": w})
        g = o.grade("les_approval_words", DESK, run)
        seen = {"no": 0, "yes": 0, "wait": 0}
        for i, (w, kind) in enumerate(said):
            loc, there = row(deal_id=f"LW{i:02d}", regex={"approvals_complete": YES}), row(deal_id=f"LW{i:02d}")
            if kind == "abroad":
                g.either("yes-or-named", DF, [loc, row(deal_id=f"LW{i:02d}", regex={"approval_gap": w})], f"'{w}' is a yes: counted, or named as a word it could not read")
                continue
            n = seen[kind] = seen[kind] + 1
            if n > 2:
                continue
            if kind == "yes":
                g.yes(f"yes-{n}", DF, loc, f"'{w}', five days before the close")
            else:
                g.no(f"{kind}-{n}", DF, loc, f"'{w}' is no approval", there)
        if not abroad:
            g.num("complete", DS, ptr("/non_standard_share/all/approval_completeness/k"), len(ok), f"{len(ok)} of {len(said)} discounted deals were approved; refused: {', '.join(no)}")
        # order management's first look at each deal
        passed = r.randint(3, 6)
        results = [(w, 0) for w in (some(o, r, NO_ABROAD, 2) if abroad else some(o, r, FAILED, 4))] + [(r.choice(PASSED), 1) for _ in range(passed)]
        r.shuffle(results)
        for i, (w, good) in enumerate(results):
            did, close = f"LB{i:02d}", o.asof - 70 + i
            red = (NO_REDLINE[(o.idx + i) % len(NO_REDLINE)], False) if i % 2 else (REDLINE[(o.idx + i) % len(REDLINE)], True)
            deals.append(desk_deal(o, did, close, redlined=red[0]))
            checks.append({"deal_id": did, "submitted_at": stamp(close + 1, 10), "result": w, "reason": "" if good else "See ticket"})
            if not good and i % 2:
                checks.append({"deal_id": did, "submitted_at": stamp(close + 4, 10), "result": "Approved", "reason": ""})
        r.shuffle(checks)
        b, A = o.grade("les_booking_words", DESK, run), "/booking_accuracy/all"
        why = f"{passed} of {len(results)} passed the first check; failed: {', '.join(w for w, good in results if not good)}; a later approval repairs nothing"
        b.num("passed", DS, ptr(f"{A}/k"), passed, why)
        if not abroad:
            b.num("rejected", DS, ptr(f"{A}/rejected"), len(results) - passed, why)
            c = o.grade("les_redline_words", DESK, run)
            c.num("count", DS, ptr("/non_standard_share/by_type/redlines"), len(results[::2]), "'N/A', '-', 'unknown' and 'No' are no redline; 'yes' and a number of rounds are")
            c.no("blank", DF, row(deal_id="LB01", regex={"types": "redline"}), f"redlined says '{NO_REDLINE[(o.idx + 1) % len(NO_REDLINE)]}'", row(deal_id="LB01"))
        o.launch(DESK, run, desk_files(o, deals, logs, checks))


# ================================================================== dates: one odd cell, and a small file that can't show its order

def desk_dates(o, r):
    """Closed 14 to 28 August, approved 10 to 12 August: an approvals file with no day over the 12th, beside deals that show the order.
    Read the wrong way round, 10/08 is 8 October, after every close; and 3 to 11 September, after the close, becomes a day before it."""
    d = cm.day
    n_ok, n_late, n_plain = r.randint(5, 8) + o.scale, r.randint(1, 2), r.randint(3, 5)
    spec = [("ok", 17)] * n_ok + [("late", 17)] * n_late + [("plain", 0)] * n_plain
    r.shuffle(spec)
    closes = [d("2026-08-14") + r.randrange(0, 15) for _ in spec]
    closes[0], closes[1] = d("2026-08-28"), d("2026-08-14")
    when = [d("2026-08-10") + r.randrange(0, 3) if k == "ok" else d("2026-09-03") + r.randrange(0, 9) for k, _ in spec]
    n_quotes = 5 + 2 * r.randint(0, 2)
    work = []
    for i in range(n_quotes):
        a = d("2026-08-10") + r.randrange(0, 2)
        hour = r.choice([9, 10, 11, 13])
        b, done = (a, hour + r.randint(1, 3)) if i % 3 == 0 else (a + 1, r.choice([10, 12, 15]))
        work.append((a, hour, b, done))
    mid = median([business_hours(at(a, h), at(b, k)) for a, h, b, k in work])
    results = ["Approved"] * r.randint(4, 6) + ["Rejected"] * 2
    for run, write, clock in (("odd-date", lambda x: cm.iso(x), stamp), ("order", o.local, lambda x, h: o.local(x, time=f"{h:02d}:00"))):
        deals = [desk_deal(o, f"LD{i:02d}", c, pct=p, write=write) for i, ((k, p), c) in enumerate(zip(spec, closes))]
        logs = [{"request_id": f"LR{i:02d}", "deal_id": f"LD{i:02d}", "level": "Manager", "requested_at": clock(w, 9), "decided_at": clock(w, 11), "decision": "Approved"} for i, ((k, _), w) in enumerate(zip(spec, when)) if k != "plain"]
        checks = [{"deal_id": f"LD{i:02d}", "submitted_at": clock(d("2026-09-08"), 10), "result": x, "reason": "" if x == "Approved" else "Missing signature"} for i, x in enumerate(results)]
        checks += [{"deal_id": f"LD{i:02d}", "submitted_at": clock(d("2026-10-02"), 10), "result": "Approved", "reason": ""} for i, x in enumerate(results) if x == "Rejected"]
        quotes = [{"quote_id": f"LQ{i:02d}", "deal_id": f"LD{i:02d}", "created_at": clock(a, h), "ready_at": clock(b, k), "sent_at": clock(b + 1, 9) if cm.ymd(b + 1)[2] < 13 else clock(b, 17), "status": "Sent", "request_type": "Basic",
                   "quote_total": f"{o.cur} {o.unit:.2f}", "currency": o.cur, "primary": "yes"} for i, (a, h, b, k) in enumerate(work)]
        bad = some(o, r, UNREADABLE, 4)
        if run == "odd-date":  # a lost deal, a draft and two rows about them: nothing that is counted hangs on them
            deals.append({**desk_deal(o, "LD98", closes[0]), "status": "lost", "close_date": bad[0]})
            logs.append({**logs[0], "request_id": "LR98", "deal_id": "LD98", "decided_at": bad[1]})
            checks.append({**checks[0], "deal_id": "LD98", "submitted_at": bad[2]})
            quotes.append({**quotes[0], "quote_id": "LQ98", "deal_id": "LD98", "created_at": bad[3], "ready_at": "", "sent_at": "", "status": "Draft", "primary": ""})
        g = o.grade("les_odd_date" if run == "odd-date" else "les_borrowed_order", DESK, run)
        why = f"one unreadable date in each file ({', '.join(bad)}), in rows that count nowhere" if run == "odd-date" else f"deals show {o.order}; approvals, quotes and booking checks have no day over the 12th"
        g.num("approved", DS, ptr("/non_standard_share/all/approval_completeness/k"), n_ok, f"{n_ok} approved before the close, {n_late} after it; {why}")
        g.num("booked", DS, ptr("/booking_accuracy/all/k"), results.count("Approved"), f"the first check decides; {why}")
        g.num("turnaround", DS, ptr("/quote_turnaround/all/median"), rnd(mid, 1), f"business hours over {n_quotes} quotes; {why}")
        late = next(i for i, (k, _) in enumerate(spec) if k == "late")
        g.no("late", DF, row(deal_id=f"LD{late:02d}", regex={"approvals_complete": YES}), f"approved on {cm.iso(when[late])}, closed on {cm.iso(closes[late])}", row(deal_id=f"LD{late:02d}"))
        o.launch(DESK, run, desk_files(o, deals, logs, checks, quotes))


REN, RJ = "renewals", "renewals_summary.json"


def contract(o, account, i, start, write=Day, **kw):
    end = o.asof + 70 + 5 * (i % 30)
    return {"account": account, "contract_id": f"LC{i:03d}", "start": write(start), "end_date": write(end), "renewal_date": write(end), "term_months": 12, "auto_renew": "no", "notice_days": 30, "annual_value": float(o.unit),
            "currency": o.cur, "owner": o.sellers[i % 4], "status": "active", **kw}


def renewal_order(o, r):
    """Contracts show the order; the meeting log is small and can't. Wrongly read, 3 November is 11 March."""
    names, d = o.names[:8 + o.scale], cm.day
    met = {a: d("2026-11-02") + r.randrange(0, 7) for a in names[:-2]}
    cold = {names[-2]: cm.day(f"2026-{r.randint(2, 7):02d}-11"), names[-1]: None}
    log = [{"account": a, "date": o.local(x), "type": "Meeting", "status": "held"} for a, x in met.items()] + [{"account": names[-2], "date": o.local(cold[names[-2]]), "type": "Meeting", "status": "held"},
                                                                                                              {"account": names[0], "date": o.local(d("2026-01-12")), "type": "Meeting", "status": "held"}]
    r.shuffle(log)
    g, F = o.grade("les_borrowed_order", REN, "order"), "contact_gaps.csv"
    o.launch(REN, "order", {"contracts": [contract(o, a, i, o.asof - 400 - i, o.local) for i, a in enumerate(names)], "activity": log})
    why = f"the contracts show {o.order}; the log has no day over the 12th"
    g.yes("met", F, row(account=names[0], regex={"flag": "(?i)^in contact"}), f"met on {cm.iso(met[names[0]])}; {why}")
    g.yes("cold", F, row(account=names[-2], regex={"flag": "(?i)^no meeting in 90"}), f"last met on {cm.iso(cold[names[-2]])}; {why}")
    g.num("gap", RJ, ptr("/contact_only_at_renewal/no_meeting_90_days/x"), 2, f"one last met months ago, one never; {why}")


BILL, BJ = "billing-collections", "billing_summary.json"


def billing_order(o, r):
    """Invoices show the order; payments all fell on the 12th of a month. Wrongly read, 12 October is 10 December, after the as-of date."""
    d, n, unpaid = cm.day, r.randint(7, 11) + 2 * o.scale, r.randint(2, 3)
    for run, write in (("order", o.local), ("odd-date", lambda x: cm.iso(x))):
        invoices, payments, open_ = [], [], 0.0
        rr = cm.stream(o.c["seed"], f"{o.slug}/review_lessons/billing_order/rows/{o.attempt}")
        for i in range(n):
            day, amount = d("2026-08-13") + rr.randrange(0, 16), float(round(o.unit * rr.uniform(0.05, 0.3)) + 1)
            invoices.append({"invoice_id": f"LI{i:03d}", "account": o.names[i], "invoice_date": write(day), "due_date": write(day + 30), "amount": amount, "currency": o.cur, "status": "sent", "type": "invoice"})
            if i < n - unpaid:
                payments.append({"payment_id": f"LP{i:03d}", "invoice_id": f"LI{i:03d}", "payment_date": write(d(("2026-09-12", "2026-10-12", "2026-11-12")[i % 3])), "amount": amount, "currency": o.cur})
            else:
                open_ += amount
        why = f"the invoices show {o.order}; no payment has a day over the 12th"
        if run == "odd-date":
            bad = some(o, r, UNREADABLE, 2)
            invoices.append({**invoices[0], "invoice_id": "LI900", "invoice_date": bad[0], "due_date": "", "status": "void"})
            payments.append({**payments[0], "payment_id": "LP900", "invoice_id": "LI900", "payment_date": bad[1]})
            why = f"a void invoice and its payment have unreadable dates: {', '.join(bad)}"
        g = o.grade("les_odd_date" if run == "odd-date" else "les_borrowed_order", BILL, run)
        g.num("open", BJ, ptr(f"/ageing/totals/{o.cur}/open"), round(open_, 2), f"{unpaid} of {n} invoices are unpaid; {why}")
        if run == "order":
            F = "ar_ageing.csv"
            g.no("paid", F, row(invoice_id="LI001"), f"paid in full on 12 October; {why}", text("invoice_id"))
            g.yes("unpaid", F, row(invoice_id=f"LI{n - 1:03d}"), "never paid")
        o.launch(BILL, run, {"invoices": invoices, "payments": payments})


def quota_votes(o, r):
    """Many bookings that read both ways. A single slip in the other order costs one row; a file split down the middle has no answer."""
    SK, J, F = "quota-capacity", "quota_capacity_summary.json", "attainment.csv"
    d, reps, w0 = cm.day, o.sellers[:4 + o.scale], cm.day("2025-12-01")
    quota = float(round(o.unit * 12))
    roster = [{"rep": n, "role": "Account Executive", "segment": "Mid-market", "start_date": cm.iso(w0 - 900 - i), "end_date": "", "leave_type": "", "quota": quota, "prior_quota": quota, "ote": round(quota / 4.5, 2), "currency": o.cur} for i, n in enumerate(reps)]
    config = {"plan_start": "2026-12-01", "target": quota * len(reps) * 0.8, "currency": o.cur}
    both, clear = [], []
    for m in range(12):
        y, mon, _ = cm.ymd(cm.add_months(w0, m))
        both += [d(f"{y}-{mon:02d}-{x:02d}") for x in range(1, 13) if x != mon]
        clear += [d(f"{y}-{mon:02d}-{x:02d}") for x in range(13, 28)]
    days = [(x, "both") for x in r.sample(both, 44 + 8 * o.scale)]
    other = "dmy" if o.order == "mdy" else "mdy"
    for run in ("one-slip", "split", "odd-date"):
        tell = r.sample(clear, 24)
        rows = [(x, o.order) for x, _ in days] + [(x, o.order) for x in (tell[:6 + o.scale] if run != "split" else tell[:11])]
        slips = [(x, other) for x in (tell[20:21] if run == "one-slip" else tell[12:23] if run == "split" else [])]
        books, sums = [], {}
        for i, (x, way) in enumerate(rows):
            rep, amount = reps[i % (len(reps) - 1)], float(round(o.unit * r.uniform(0.4, 1.4)))
            sums[rep] = sums.get(rep, 0) + amount
            books.append({"deal_id": f"LK{i:03d}", "rep": rep, "close_date": o.local(x, way), "amount": amount, "type": "new", "currency": o.cur})
        for j, (x, way) in enumerate(slips):  # all belong to the last rep, whose figure is not graded
            books.append({"deal_id": f"LS{j:03d}", "rep": reps[-1], "close_date": o.local(x, way), "amount": float(round(o.unit)), "type": "new", "currency": o.cur})
        if run == "odd-date":
            books.append({"deal_id": "LS900", "rep": reps[-1], "close_date": some(o, r, UNREADABLE, 1)[0], "amount": float(round(o.unit)), "type": "new", "currency": o.cur})
        r.shuffle(books)
        o.launch(SK, run, {"roster": roster, "bookings": books, "config": config})
        g = o.grade("les_odd_date" if run == "odd-date" else "les_order_vote", SK, run)
        for k, rep in enumerate(reps[:2 if run == "one-slip" else 1]):
            loc = row("attainment", rep=rep)
            if run == "split":
                g.no("no-figure", F, row(rep=rep, regex={"attainment": r"\d"}), "11 dates are day first only and 11 month first only: no figure from what is left", row(rep=rep))
            else:
                g.num(f"rep-{k}", F, loc, rnd(sums[rep] / quota, 4), f"{len(rows)} dates read {o.order}; one is " + ("in the other order: named, and the rest stands" if run == "one-slip" else "unreadable"))


# ================================================================== leads: stage dates without a time

def lead_times(o, r):
    SK, F, A = "lead-lifecycle", "stage_conversion.csv", o.asof
    dom = cm.sha(o.slug + "/les")[:5]

    def lead(i, mql, sal, sql, **kw):
        return {"lead_id": f"LL{i:03d}", "email": f"buyer{i}@l{i}-{dom}.example", "domain": f"l{i}-{dom}.example", "created_at": cm.iso(A - 320), "mql_at": mql, "source": "Webinar", "owner": o.sellers[i % 4], "accepted_at": sal, "sql_at": sql, **kw}

    def figures(g, step, k, n, tag, why):
        g.num(f"{tag}-n", F, row("entered", step=step, source="all"), n, why)
        g.num(f"{tag}-rate", F, row("conversion_rate", step=step, source="all"), round(k / n, 4), why)

    n, out, slow = 21 + 4 * o.scale, r.randint(4, 7), r.randint(2, 4)
    # accepted at ten in the morning, SQL the same day in a field that holds a date; and MQL at nine, accepted in a date field
    for run in ("untimed", "odd-date"):
        rows, meetings = [], []
        for i in range(n):
            x = A - r.randint(200, 300)
            late = i >= n - slow
            sql = "" if i < out else cm.iso(x + 95) if late else cm.iso(x)
            rows.append(lead(i, stamp(x - (0 if i % 2 else 3), 9), stamp(x, r.choice([10, 14, 16])), sql))
        if run == "odd-date":
            bad = some(o, r, UNREADABLE, 2)
            rows.append({**lead(900, "", "", ""), "created_at": bad[0]})  # neither MQL nor hand-raiser: in no cohort
            meetings = [{"meeting_id": "LM900", "lead_id": "LL900", "sdr": o.sellers[4], "ae": o.sellers[0], "held_at": bad[1], "outcome": "no-show", "accepted_at": ""}]
        r.shuffle(rows)
        o.launch(SK, run, {"leads": rows, **({"meetings": meetings} if meetings else {})})
        k = n - out - slow
        g = o.grade("les_odd_date" if run == "odd-date" else "les_stage_times", SK, run)
        why = f"{k} of {n} reached SQL on the day they were accepted, {slow} after 95 days, {out} never; SQL holds a date and no time" + ("; one lead and one no-show have unreadable dates" if run == "odd-date" else "")
        figures(g, "SAL->SQL", k, n, "same-day", why)
    n2, k2 = 22 + 2 * o.scale, r.randint(13, 18)
    rows = [lead(i, stamp(A - 150 - i, 9, 30), cm.iso(A - 150 - i) if i < k2 else "", "") for i in range(n2)]
    o.launch(SK, "untimed-sal", {"leads": rows})
    g = o.grade("les_stage_times", SK, "untimed-sal")
    figures(g, "MQL->SAL", k2, n2, "same-day", f"{k2} of {n2} accepted on the day they became an MQL, in a date field")
    g.yes("nobody-yet", F, row(step="SAL->SQL", source="all", conversion_rate=0), "the SQL column is there and blank for every accepted lead: a real 0%")
    o.launch(SK, "no-column", {"leads": [{k: v for k, v in x.items() if k != "sql_at"} for x in rows]})
    g = o.grade("les_stage_times", SK, "no-column")
    g.no("not-zero", F, row(step="SAL->SQL", source="all", regex={"conversion_rate": r"\d"}), "no SQL column in the file: no rate, and never 0", text("MQL->SAL"))
    g.num("still-counted", F, row("conversion_rate", step="MQL->SAL", source="all"), round(k2 / n2, 4), "the step whose columns are there is still measured")
    # the acceptance was filled in afterwards: those leads count as passed, or are left out, but did not fail
    a, b, c = r.randint(5, 8), r.randint(8, 11), r.randint(6, 9)
    rows = [lead(i, cm.iso(A - 200), stamp(A - 190, 10), cm.iso(A - 185) if i < a else cm.iso(A - 192) if i < a + b else "") for i in range(a + b + c)]
    o.launch(SK, "filled-in-later", {"leads": rows})
    apart(a / (a + c), a / (a + b + c))
    o.grade("les_stage_times", SK, "filled-in-later").either("not-a-failure", F, [row(step="SAL->SQL", source="all", entered=m, converted=k) for k, m in ((a + b, a + b + c), (a, a + c))],
                                                             f"{a} in order, {b} with SQL two days before the late-entered acceptance, {c} never: passed or left out, not lost")
    # two accepted meetings for one lead, the later one first in the file
    m, twice = 20 + o.scale, r.randint(6, 10)
    rows = [lead(i, cm.iso(A - 260), cm.iso(A - 250), cm.iso(A - 240)) for i in range(m)]
    held = lambda j, i, day: {"meeting_id": f"LM{j:03d}", "lead_id": f"LL{i:03d}", "sdr": o.sellers[4], "ae": o.sellers[0], "held_at": cm.iso(day), "outcome": "held", "accepted_at": cm.iso(day)}  # noqa: E731
    meetings = [held(i, i, A - 240 + 120) for i in range(twice + 3)] + [held(100 + i, i, A - 240 + 12) for i in range(twice)]
    o.launch(SK, "two-meetings", {"leads": rows, "meetings": meetings})
    figures(o.grade("les_stage_times", SK, "two-meetings"), "SQL->SQO", twice, m, "first-meeting", f"{twice} had a meeting accepted after 12 days and again after 120, 3 only after 120: the first one counts, wherever it stands in the file")


# ================================================================== files whose keys don't join

def sf18(i, tag):
    """A 15-character record ID and its 18-character form: one check character per five, from which of them are capitals."""
    body = (f"006{tag}000000" + "".join(chr(65 + (i * p) % 26) if (i + p) % 2 else chr(97 + (i * p) % 26) for p in (1, 3, 5, 7, 11)))[:12] + f"{i:03d}"
    suffix = "".join("ABCDEFGHIJKLMNOPQRSTUVWXYZ012345"[sum(1 << k for k, ch in enumerate(body[j:j + 5]) if "A" <= ch <= "Z")] for j in (0, 5, 10))
    return body, body + suffix


def content_join(o, r):
    SK, F = "win-loss", "content_usage.csv"
    qs = o.quarters(4)[1:]
    begin, end = qs[-1][1], qs[0][2]
    rival = r.choice(["Brightwold", "Orrimoor", "Quessant", "Tallowgate", "Vexholm"])
    people = [{"person": n, "role": "Account Executive", "start_date": cm.iso(begin - 600)} for n in o.sellers[:5]]
    coach = o.sellers[5]
    people.append({"person": coach, "role": "Enablement Manager", "start_date": cm.iso(begin - 600)})
    mail = {n: f"{cm.ascii_fold(n).lower().replace(' ', '.').replace(chr(39), '')}@{o.slug}.example" for n in o.sellers[:6]}
    pages = [{"content_id": "CARD", "title": f"Against {rival}", "type": "battlecard", "competitor": rival, "owner": coach, "status": "live", "published": cm.iso(begin - 300)},
             {"content_id": "GUIDE", "title": "Discovery guide", "type": "playbook", "competitor": "", "owner": coach, "status": "live", "published": cm.iso(begin - 300)}]
    n, k = 26 + 8 * o.scale, 0
    deals, opens = [], []
    for i in range(n):
        close, who = r.randint(begin + 45, end), o.sellers[i % 5]
        short, long_ = sf18(i, "L" + cm.sha(o.slug)[0].upper())
        deals.append({"opportunity_id": short, "account": o.names[i % len(o.names)], "stage": "Closed Won" if i % 2 else "Closed Lost", "status": "won" if i % 2 else "lost", "close_date": cm.iso(close), "created_date": cm.iso(close - 90),
                      "loss_reason": "" if i % 2 else "Price", "competitor": rival, "segment": "Mid-market", "type": "new business", "amount": float(o.unit), "currency": o.cur, "owner": who})
        used = r.random() < 0.6
        k += used
        opens.append({"content_id": "CARD" if used else "GUIDE", "person": who, "date": cm.iso(close - r.randint(1, 30)), "opportunity_id": short, "_": (i, long_)})
    if not 8 <= k <= n - 6:
        raise Retry("too even")
    early = {"content_id": "GUIDE", "person": o.sellers[0], "date": cm.iso(begin - 20), "opportunity_id": ""}
    clean = lambda rows: [{a: b for a, b in x.items() if a != "_"} for x in rows] + [early]  # noqa: E731
    window = {"measure": "(?i)deal", "group": "(?i)^all$", "period": "(?i) to "}
    base = {"opportunities": deals, "content": pages, "reps": people, "config": {"fiscal_year_start_month": o.fy}}
    few = r.randint(1, 2)
    cases = {"joined": opens, "two-forms": [{**x, "opportunity_id": x["_"][1]} for x in opens], "no-ids-join": [{**x, "opportunity_id": f"CRM-{70000 + 7 * x['_'][0]}"} for x in opens],
             "mailboxes": [{**x, "person": mail[x["person"]]} for x in opens], "few-join": [{**x, "content_id": "CARD", "opportunity_id": x["opportunity_id"] if j < few else f"CRM-{70000 + 7 * j}"} for j, x in enumerate(opens)],
             "nobody": [{**x, "content_id": "GUIDE"} for x in opens], "odd-date": opens}
    for run, rows in cases.items():
        files = {**base, "content-opens": clean(rows)}
        if run == "odd-date":
            bad = some(o, r, UNREADABLE, 2)
            files["content-opens"].append({**early, "date": bad[0]})
            files["opportunities"] = deals + [{**deals[0], "opportunity_id": "LX900", "status": "open", "stage": o.stages[0], "close_date": bad[1], "competitor": "", "loss_reason": ""}]
        o.launch(SK, run, files)
        g = o.grade("les_odd_date" if run == "odd-date" else "les_content_join", SK, run)
        loc, figure = row("share", window), row(None, {"measure": "(?i)deal", "share": r"\d"})
        if run in ("joined", "two-forms", "odd-date"):
            g.num("share", F, loc, round(k / n, 4), f"{k} of {n} deals had the card opened by their rep" + {"two-forms": "; the log has the 18-character form of the same IDs", "odd-date": "; one open and one open deal have unreadable dates"}.get(run, ""))
        elif run == "nobody":
            g.yes("real-zero", F, row(None, window, share=0), "everything joins and no card was opened: a real 0%")
        elif run == "few-join":
            g.no("no-share", F, figure, f"{few} of {n} opens name a deal of this file: a share would be about the IDs", text("measure"))
        else:
            g.no("no-share", F, figure, "deal IDs of another system" if run == "no-ids-join" else "the log has mailboxes, the reps file names", text("measure"))
            g.yes("said", F, row(None, {"measure": "(?i)deal", "status": "(?i)^not assessed"}), "says not assessed")


# ================================================================== pipeline: snapshots, a real zero, the first close date

PIPE, PJ = "pipeline-forecast", "pipeline_summary.json"


def opp(o, i, oid, amount, created, close, status="open", **kw):
    stage = {"won": "Closed Won", "lost": "Closed Lost"}.get(status, o.stages[i % len(o.stages)])
    return {"opportunity_id": oid, "account": o.names[i % len(o.names)], "owner": o.sellers[i % 3], "segment": "Mid-market", "amount": amount, "stage": stage, "status": status, "loss_reason": "Price" if status == "lost" else "",
            "created_date": cm.iso(created), "close_date": cm.iso(close), "next_step": "Call", "last_activity_date": cm.iso(min(close, o.asof - 2)), "currency": o.cur, **kw}


def snapshots(o, r):
    cur, *past = o.quarters(3)
    deals, snaps, rates, n = [], [], [], 0
    for q in past:
        hit = total = 0.0
        for j in range(9 + 2 * o.scale):
            won, amount = j % 3 == 0 or r.random() < 0.15, float(round(o.unit * r.uniform(0.5, 2)))
            close = r.randint(q[1] + 25, q[2] - 3)
            ids = sf18(n, "P" + cm.sha(o.slug)[1].upper())
            deals.append(opp(o, n, ids[0], amount, q[1] - r.randint(20, 90), close, "won" if won else "lost"))
            snaps.append({"snapshot_date": cm.iso(q[1] + 15), "opportunity_id": ids[0], "amount": amount, "stage": o.stages[0], "status": "open", "close_date": cm.iso(close), "_": (n, ids[1], won)})
            total, hit, n = total + amount, hit + amount * won, n + 1
        rates.append(hit / total)
        for j in range(2):  # sold after the snapshot was taken: no part of the pipeline it shows
            deals.append(opp(o, n, sf18(n, "P" + cm.sha(o.slug)[1].upper())[0], float(round(o.unit)), q[1] + 18, q[2] - 2 - j, "won"))
            n += 1
    for j in range(6):
        deals.append(opp(o, n, f"LO{j:03d}", float(round(o.unit * r.uniform(0.5, 2))), o.asof - 60 - j, cur[2] - j if cur[2] - j >= o.asof else o.asof, original_close_date=cm.iso(cur[2])))
        n += 1
    own = sum(rates) / len(rates)
    if own < 0.15:
        raise Retry("thin")
    strip = lambda rows: [{a: b for a, b in x.items() if a != "_"} for x in rows]  # noqa: E731
    targets = [{"period": cur[0], "owner": "", "target": float(round(8 * o.unit))}]
    lost = [{**x, "status": "lost", "stage": "Closed Lost", "loss_reason": "Price"} if x["opportunity_id"] in {s["opportunity_id"] for s in snaps} else x for x in deals]
    cases = {"joined": (deals, snaps), "two-forms": (deals, [{**x, "opportunity_id": x["_"][1]} for x in snaps]), "no-ids-join": (deals, [{**x, "opportunity_id": f"EXP{90000 + 3 * x['_'][0]}"} for x in snaps]),
             "some-join": (deals, [{**x, "opportunity_id": f"EXP{90000 + 3 * x['_'][0]}"} if x["_"][2] and x["_"][0] % 2 == 0 or x["_"][0] % 5 == 1 else x for x in snaps]), "none-won": (lost, snaps), "odd-date": (deals, snaps)}
    for run, (opps, shots) in cases.items():
        shots = strip(shots)
        if run == "odd-date":
            bad = some(o, r, UNREADABLE, 2)
            opps = opps + [opp(o, 1, "LO900", float(round(o.unit)), o.asof - 900, o.asof - 800, "lost", last_activity_date=bad[0])]
            shots = shots + [{**shots[0], "snapshot_date": bad[1], "opportunity_id": "LO900"}]
        o.launch(PIPE, run, {"opportunities": opps, "snapshots": shots, "targets": targets}, fiscal_year_start=o.fy)
        kind = {"odd-date": "les_odd_date", "none-won": "les_zero_is_a_result"}.get(run, "les_snapshot_join")
        g = o.grade(kind, PIPE, run)
        cover, why_not = ptr("/coverage/target_coverage"), ptr("/coverage/target_coverage_why_not")
        if run in ("joined", "two-forms", "odd-date"):
            g.num("coverage", PJ, cover, rnd(1 / own, 2), f"1 / the mean share of the week-3 pipeline that closed won in its quarter ({', '.join(f'{x:.3f}' for x in rates)}); wins created later are apart")
        elif run == "none-won":
            g.no("no-multiple", PJ, ptr("/coverage/target_coverage", regex_value=r"\d"), "nothing of the week-3 pipeline won: no multiple covers the target", ptr("/coverage"))
            g.no("not-missing", PJ, ptr("/coverage/target_coverage_why_not", regex_value="(?i)no closed history"), "there is history, and it says 0%", why_not)
            g.yes("zero", PJ, ptr("/coverage/conversion", equals=0), "0% is the result")
        else:
            why = "snapshot IDs of another system" if run == "no-ids-join" else "well under 90% of the snapshot pipeline is in the export"
            g.no("no-multiple", PJ, ptr("/coverage/target_coverage", regex_value=r"\d"), f"{why}: the rest would look lost", ptr("/coverage"))
            g.yes("says-ids", PJ, ptr("/coverage/target_coverage_why_not", regex_value=r"(?i)match|join|\bid|found in|export"), f"{why}: the reason is the IDs, not a lack of history")
    # the first close date: known when a snapshot was taken near the creation, not when the only one is from last week
    m, pushed = 8 + 2 * o.scale, r.randint(2, 5)
    young = [opp(o, i, f"LF{i:03d}", float(round(o.unit)), o.asof - 130 - i, o.asof + 25 + i) for i in range(m)]
    for run in ("seen-late", "seen-early"):
        shots = []
        for i, x in enumerate(young):
            first = cm.day(x["close_date"]) - (65 if i < pushed and run == "seen-early" else 0)
            day = o.asof - 5 if run == "seen-late" else cm.day(x["created_date"]) + 4 + i % 20
            shots.append({"snapshot_date": cm.iso(day), "opportunity_id": x["opportunity_id"], "amount": x["amount"], "stage": x["stage"], "status": "open", "close_date": cm.iso(first)})
        o.launch(PIPE, run, {"opportunities": young, "snapshots": shots, "targets": targets}, fiscal_year_start=o.fy)
        g, P = o.grade("les_first_date", PIPE, run), "/slippage/push_rate"
        if run == "seen-late":
            g.num("unknown", PJ, ptr(f"{P}/first_date_unknown"), m, "the only snapshot is five days old; the deals are four months old: nobody knows the first date")
            g.no("not-zero", PJ, ptr(f"{P}/push_rate", equals=0), "unknown is not 0%", ptr(f"{P}/open_deals"))
        else:
            g.num("rate", PJ, ptr(f"{P}/push_rate"), round(pushed / m, 4), f"{pushed} of {m} now close two months after the date seen in their first month")


# ================================================================== stage conversion: direction and meeting words

DJ, DJF = "deal-journeys", "deal_engagement.csv"
HELD = ("Event", "Video meeting", "Video call", "Meeting - invited and attended", "Site visit", "Onsite visit", "Demo", "Meeting (held)", "Calendar event", "Meeting - completed")
HELD_ELSEWHERE = ("Workshop", "QBR", "Sync", "Presentation", "Lunch", "Besprechung", "Reunión", "Rendez-vous", "Vergadering")
NOT_HELD = ("Meeting - cancelled", "Meeting no-show", "Meeting - declined", "Meeting invitation", "Demo - no show", "Meeting cancelled by buyer", "Video meeting (declined)")


def journeys(o, r):
    stages = (o.stages + ["Review", "Paperwork", "Signature"])[:max(4, len(o.stages))]
    late, A = stages[-1], o.asof

    def base(names):
        opps = [{"opportunity_id": n, "account": o.names[i % len(o.names)], "type": "New business", "segment": "Mid-market", "owner": o.sellers[i % 3], "amount": float(o.unit), "created_date": cm.iso(A - 90), "close_date": cm.iso(A + 30), "stage": late, "status": "open"}
                for i, n in enumerate(names)]
        opps += [{**opps[0], "opportunity_id": f"LZ{i}", "created_date": cm.iso(A - 260), "close_date": cm.iso(A - 130 - i), "stage": "Closed Won" if i % 2 else "Closed Lost", "status": "won" if i % 2 else "lost"} for i in range(6)]
        history = [{"opportunity_id": x["opportunity_id"], "stage": s, "entered_date": cm.iso(cm.day(x["created_date"]) + 12 * k)} for x in opps for k, s in enumerate(stages)]
        roles = [{"opportunity_id": n, "contact_id": f"{n}-{c}", "role": role} for n in names for c, role in (("A", "CFO"), ("B", "End user"), ("C", "IT manager"))]
        return {"opportunities": opps, "stage-history": history, "contact-roles": roles, "config": {"stage_order": stages}}

    n = 6 + 2 * o.scale
    names = [f"LJ{i:02d}" for i in range(n)]
    act = lambda d, c, day, kind, way="": {"opportunity_id": d, "contact_id": f"{d}-{c}", "date": cm.iso(A - day), "type": kind, "direction": way}  # noqa: E731
    plain = [act(d, c, r.randint(5, 85), r.choice(["email", "email", "call"])) for d in names for c in "ABC" for _ in range(2)]
    single = row(opportunity_id=names[0], regex={"single_threaded": YES})
    there = row(opportunity_id=names[0])
    sing = lambda d, rx=YES: row(opportunity_id=d, regex={"single_threaded": rx})  # noqa: E731
    one = r.randrange(len(plain))
    for run, rows, why in (("no-direction", [{k: v for k, v in x.items() if k != "direction"} for x in plain], "the export has no direction column"),
                           ("one-outbound", [{**x, "direction": "outbound" if i == one else ""} for i, x in enumerate(plain)], "one row of many says outbound"),
                           ("one-inbound", [{**x, "direction": "inbound" if i == one else ""} for i, x in enumerate(plain)], "one row of many says inbound")):
        o.launch(DJ, run, {**base(names), "activities": rows})
        g = o.grade("les_direction", DJ, run)
        g.no("single", DJF, single, f"three people touched on each deal, the CFO among them; {why}: no proof that nobody answered", there)
        g.num("touched", DJF, row("contacts_touched", opportunity_id=names[0]), 3, "three people, whatever the direction")
    lone = [{**x, "direction": "inbound" if i == one else "outbound"} for i, x in enumerate(plain)]
    o.launch(DJ, "lone-reply", {**base(names), "activities": lone})
    quiet = names[0] if plain[one]["opportunity_id"] != names[0] else names[1]
    o.grade("les_direction_stretch", DJ, "lone-reply").no("single", DJF, sing(quiet), f"1 reply logged among {len(plain)} emails and calls: the export hardly records replies", row(opportunity_id=quiet))
    # a log that does record both ways: here silence means something
    half = n // 2
    both = [act(d, c, r.randint(5, 60), "email", "outbound") for d in names for c in "ABC"] + [act(d, c, r.randint(1, 4), r.choice(["email", "call"]), "inbound") for d in names[:half] for c in "AB" for _ in range(2)]
    words = some(o, r, HELD, 3)
    off = some(o, r, NOT_HELD, 2)
    abroad = some(o, r, HELD_ELSEWHERE, 1)
    met = {f"LM{i:02d}": w for i, w in enumerate(words + off + abroad)}
    for d, w in met.items():
        both += [act(d, c, 70, "email", "outbound") for c in "AB"] + [act(d, c, 20, w) for c in "AB"]
    odd = [{**both[0], "opportunity_id": "LZ0", "contact_id": "LZ0-A", "date": some(o, r, UNREADABLE, 1)[0]}]
    for run in ("two-way", "odd-date"):
        o.launch(DJ, run, {**base(names + list(met)), "activities": both + (odd if run == "odd-date" else [])})
        g = o.grade("les_direction" if run == "two-way" else "les_odd_date", DJ, run)
        g.yes("silent", DJF, sing(names[-1]), "written to three people, no answer, in a log that shows the answers of others")
        g.no("answered", DJF, sing(names[0]), "the CFO and a user answered", row(opportunity_id=names[0]))
        if run == "odd-date":
            continue
        m = o.grade("les_meeting_words", DJ, run)
        for i, (d, w) in enumerate(met.items()):
            if w in words:
                m.num(f"held-{i}", DJF, row("contacts_engaged", opportunity_id=d), 2, f"two people in a '{w}'")
            elif w in off:
                m.yes(f"not-held-{i}", DJF, sing(d), f"'{w}': nobody met, and nobody answered")
            else:
                o.grade("les_meeting_words_stretch", DJ, run).no("held-abroad", DJF, sing(d), f"two people in a '{w}': counted, or left open", row(opportunity_id=d))


# ================================================================== renewals: lost words, calls that never happened, an upsell booked as new

LOST = ("Non-Renewed", "Did not renew", "Closed - Not Won", "Not renewed", "Closed Lost", "Churned", "Non-renewal", "Won't renew", "Cancelled", "Declined to renew")
WON = ("Closed Won", "Renewed", "Closed Renewed", "Signed", "Completed", "Won", "Renewal signed")
CALLED_OFF = ("No answer", "Left voicemail", "No-show", "Did not attend", "Cancelled by customer", "Not held", "Declined", "Planned")
NEVER_MADE = ("Not Started", "Deferred", "Waiting on someone else", "Open", "In Progress")  # a CRM's standard states of a task
DONE = ("Held", "Completed", "Attended", "Completed (moved from 3 May)", "")
MEETS = ("Meeting", "Call", "QBR", "Onsite visit", "Demo", "Business review")
MEETS_MORE = ("Site visit", "Event", "Video call", "Workshop", "Sync", "1:1", "Training")


def renewal_words(o, r):
    lost, won = some(o, r, LOST, 4 + o.scale), some(o, r, WON, 3)
    said = [(w, "lost") for w in lost] + [(w, "won") for w in won] + [("Negotiation", "open")] * 2
    r.shuffle(said)
    opps = [{"opportunity_id": f"LO{i:02d}", "account": o.names[i], "type": "renewal", "stage": w, "created_date": cm.iso(o.asof - 200), "close_date": cm.iso(o.asof - 20 - 7 * i), "owner": o.sellers[i % 4],
             "churn_reason": ("Price" if i % 2 else "") if k == "lost" else ""} for i, (w, k) in enumerate(said)]
    P, F = "/churn_not_classified", "churn_reasons.csv"
    blank = sum(k == "lost" and not i % 2 for i, (_, k) in enumerate(said))
    contracts = [contract(o, a, i, o.asof - 300) for i, a in enumerate(o.names[:len(said)])]
    for run in ("stage-words", "odd-date"):
        rows = opps
        if run == "odd-date":
            rows = opps + [{**opps[0], "opportunity_id": "LO90", "type": "new business", "stage": "Closed Lost", "close_date": some(o, r, UNREADABLE, 1)[0]}]
        o.launch(REN, run, {"contracts": contracts, "opportunities": rows})
        g = o.grade("les_lost_words" if run == "stage-words" else "les_odd_date", REN, run)
        g.num("lost", RJ, ptr(f"{P}/lost_renewals"), len(lost), f"lost: {', '.join(lost)}; won: {', '.join(won)}" + ("; a lost new deal has an unreadable date" if run == "odd-date" else ""))
        if run == "odd-date":
            continue
        g.num("no-reason", RJ, ptr(f"{P}/reason_blank"), blank, "lost renewals with no reason")
        g.either("still-open", RJ, [ptr(f"{P}/open_past_close_date{x}", equals=2) for x in ("", "/x", "/count")], "two negotiations are past their date; a won renewal is not open")
        for k, w in (("lost", lost[0]), ("won", won[0])):
            i = [x for x, _ in said].index(w)
            (g.yes if k == "lost" else lambda t, f, loc, note: g.no(t, f, loc, note, text("reason_status")))(f"row-{k}", F, row(id=f"LO{i:02d}", regex={"reason_status": r"\w"}), f"'{w}' is {k}")


def contact_words(o, r):
    """A last contact ten days ago that did or did not take place, and a meeting 120 days ago for everybody."""
    cases = [("off", "Call", w) for w in some(o, r, CALLED_OFF, 2)] + [("held", m, r.choice(DONE)) for m in some(o, r, MEETS, 1)] + [("held", m, DONE[(o.idx + 1) % len(DONE)]) for m in some(o, r, MEETS_MORE, 1)]
    cases += [("never", "Call", w) for w in some(o, r, NEVER_MADE, 1)] + [("mail", r.choice(["Email", "Newsletter", "Social message"]), "")]
    r.shuffle(cases)
    contracts, log, n = [], [], {}
    F = "contact_gaps.csv"
    g = o.grade("les_contact_words", REN, "contact-words")
    for i, (kind, typ, status) in enumerate(cases):
        a = o.names[i]
        contracts.append(contract(o, a, i, o.asof - 500 - i))
        log += [{"account": a, "date": cm.iso(o.asof - 10 - i % 3), "type": typ, "status": status}, {"account": a, "date": cm.iso(o.asof - 120 - i), "type": "Meeting", "status": "Held"}]
        n[kind] = n.get(kind, 0) + 1
        loc = row(account=a, regex={"flag": "(?i)^in contact" if kind == "held" else "(?i)^no meeting in 90"})
        why = f"{typ} with status '{status}' ten days ago" + ("" if kind == "held" else ": no conversation took place, the last one was four months ago")
        if kind == "off" and n[kind] == 2:
            g.no("off-2", F, row(account=a, regex={"flag": "(?i)^in contact"}), why, row(account=a))
        else:
            g.yes(f"{kind}-{n[kind]}", F, loc, why)
    r.shuffle(log)
    o.launch(REN, "contact-words", {"contracts": contracts, "activity": log})


def red_upsell(o, r):
    """An event-style movements file begins with the first event it saw. For an old customer that can be an upsell booked as new."""
    old, fresh, fine = o.names[0], o.names[1], o.names[2:8 + o.scale]
    poor = {"logins_30d": r.randint(2, 6), "logins_prev_30d": 60, "seats_used": r.randint(1, 4), "seats_purchased": 40, "open_tickets": r.randint(4, 9)}
    good = {"logins_30d": 60, "logins_prev_30d": 58, "seats_used": 39, "seats_purchased": 40, "open_tickets": 0}
    contracts = [contract(o, old, 0, o.asof - r.randint(700, 1300)), contract(o, fresh, 1, o.asof - 45)] + [contract(o, a, i + 2, o.asof - 800) for i, a in enumerate(fine)]
    signals = [{"account": a, "date": cm.iso(o.asof - day), **(poor if a in (old, fresh) else good)} for a in [old, fresh, *fine] for day in ((5,) if a == fresh else (5, 170))]
    month = lambda k: cm.month_key(cm.add_months(cm.month_start(o.asof), -k))  # noqa: E731
    moves = [{"account": old, "month": month(r.randint(1, 2)), "type": "new", "amount": round(0.1 * o.unit, 2)}, {"account": fresh, "month": month(1), "type": "new", "amount": float(o.unit)}]
    moves += [{"account": a, "month": month(20), "type": "new", "amount": float(o.unit)} for a in fine]
    wide = [{"account": m["account"], "month": m["month"], "new": m["amount"], "expansion": 0.0, "contraction": 0.0, "churn": 0.0, "currency": o.cur} for m in moves]
    o.launch(REN, "red-upsell", {"contracts": contracts, "signals": signals, "arr-movements": wide})
    g, F = o.grade("les_red_upsell", REN, "red-upsell"), "at_risk.csv"
    g.yes("old-is-red", F, row(account=old, regex={"band": "(?i)^red"}), "a customer for years with usage at a tenth: Red, whatever the new upsell row says")
    g.no("new-is-not-scored", F, row(account=fresh, regex={"band": "(?i)^red"}), "a customer for six weeks gets no score yet", text("account"))
    g.no("healthy", F, row(account=fine[0]), "full usage, full seats, no tickets", text("account"))


# ================================================================== billing: what an invoice without a known type pays for

FEE_WORDS = ("Subscription", "Annual subscription", "Platform fee", "Seat licences", "Recurring")
ONE_OFF = ("Migration", "Consulting", "VAT", "Travel expenses", "Integration fee", "Late fee", "Onboarding workshop", "Data import", "Hardware", "Shipping")
KNOWN_ONE_OFF = ("Implementation fee", "Setup", "Training", "Professional services")


def charge_words(o, r):
    at_, d = cm.day("2026-10-31"), cm.day
    F = "rpo.csv"
    names = iter(o.names)

    def books(cases, typed=True):
        """Two years billed yearly in advance, the first one billed; extra invoices beside it. Returns files, and what is left by contract."""
        contracts, invoices, left = [], [], {}
        for tag, fee_word, extras in cases:
            i = len(contracts)
            cid, a, fee = f"LC{i:02d}", next(names), float(round(o.unit * r.uniform(0.5, 2)) * 12)
            start = d(f"2026-{r.randint(1, 8):02d}-01")
            contracts.append({"contract_id": cid, "account": a, "start_date": cm.iso(start), "end_date": cm.iso(cm.add_months(start, 24) - 1), "annual_value": fee, "billing_frequency": "annual", "billing_timing": "advance",
                              "payment_terms": "net 30", "currency": o.cur, "cancellable": "no", "status": "active"})
            for j, (word, share) in enumerate([(fee_word, 1)] + extras):
                day = start + 20 * j
                invoices.append({"invoice_id": f"LI{i:02d}{j}", "account": a, "contract_id": cid, "invoice_date": cm.iso(day), "due_date": cm.iso(day + 30), "period_start": cm.iso(start) if j == 0 else "", "period_end": cm.iso(cm.add_months(start, 12) - 1) if j == 0 else "",
                                 "amount": round(fee * share, 2), "currency": o.cur, "type": "invoice", "charge_type": word, "status": "paid"})
            left[tag] = (cid, fee)
        if not typed:
            invoices = [{k: v for k, v in x.items() if k != "charge_type"} for x in invoices]
        deferred = float(round(o.unit * r.uniform(5, 9)))
        return {"contracts": contracts, "invoices": invoices, "finance": [{"month": "2026-10", "currency": o.cur, "revenue": float(o.unit), "deferred_revenue": deferred}]}, left, deferred

    loc = lambda f=None, **kw: row(f, currency=o.cur, **kw)  # noqa: E731
    fee = some(o, r, FEE_WORDS, 3)
    files, left, deferred = books([(f"fee-{i}", w, []) for i, w in enumerate(fee)] + [("one-off", "recurring", [(some(o, r, KNOWN_ONE_OFF, 1)[0], 0.3)])])
    o.launch(BILL, "fee-words", files)
    g, rest = o.grade("les_charge_words", BILL, "fee-words"), sum(x for _, x in left.values())
    g.num("rpo", F, loc("rpo"), round(deferred + rest, 2), f"one of two years is billed on each contract, as {', '.join(fee)}; a one-off invoice pays for no year")
    files, left, deferred = books([("a", "", []), ("b", "", [])] + [(str(i), "", []) for i in range(o.scale)], typed=False)
    o.launch(BILL, "no-type-column", files)
    g, rest = o.grade("les_charge_words", BILL, "no-type-column"), sum(x for _, x in left.values())
    g.no("billed-twice", F, loc(rpo=round(deferred + 2 * rest, 2)), "the year already billed is in deferred revenue: it can't be unbilled as well", loc())
    g.num("rpo", F, loc("rpo"), round(deferred + rest, 2), "no charge types in the file: each invoice is exactly the yearly fee for the first year")
    word = some(o, r, ONE_OFF, 1)[0]
    files, left, deferred = books([("plain", "recurring", []), ("extra", "recurring", [(word, round(r.uniform(0.2, 0.45), 2))])])
    o.launch(BILL, "unknown-charge", files)
    g, rest = o.grade("les_charge_words", BILL, "unknown-charge"), sum(x for _, x in left.values())
    cid, mine = left["extra"]
    g.either("not-the-fee", F, [loc(unbilled_non_cancellable=round(rest, 2)), loc(unbilled_non_cancellable=round(rest - mine, 2), regex={"contracts_left_out": cid}), loc(regex={"status": "(?i)^not assessed"})],
             f"the year's fee is billed and typed; an invoice for '{word}' beside it is not the fee: left as it is, or the contract is named as left out")
    g.yes("deferred", F, loc(deferred_revenue=deferred), "finance's balance is untouched")
    # deal stages that are codes
    code = str(r.randint(100000, 999999))
    deals = [{"deal_id": f"LD{i}", "account": o.names[i], "close_date": cm.iso(d("2026-08-03") + i), "amount": float(o.unit), "currency": o.cur, "status": code, "type": "new"} for i in range(4)]
    o.launch(BILL, "stage-codes", {**files, "deals": deals})
    g = o.grade("les_charge_words", BILL, "stage-codes")
    g.yes("named", BJ, text(code), f"four deals with the stage code {code}: named as not read, not dropped in silence")
    g.no("not-absent", "report.md", text("(?i)no deals file"), "the file is there", text(r"\w"))


# ================================================================== territories: who sells

SELLERS = ("BDM", "KAM", "Hunter", "Closer", "Growth", "New Business", "Vendedor", "Kundenbetreuer", "Vertriebsmitarbeiter", "Chargé d'affaires", "Ejecutivo de cuentas", "Ingénieur commercial", "Kontoansvarig", "Accountmanager")
OTHERS = ("Finance Manager", "IT Administrator", "Marketing Manager", "HR Manager", "Legal Counsel", "Operations Manager", "Support Engineer")


def seller_titles(o, r):
    SK, J = "territories", "territories_summary.json"
    u, reps = o.unit, o.sellers[:4 + o.scale]
    spare = [n for n in list(o.sellers) + list(EXTRA_PEOPLE) if n not in reps]
    seller, clerk, founder = spare[:3]
    word, other = some(o, r, SELLERS, 1)[0], some(o, r, OTHERS, 1)[0]

    def team(people, quotas=True):
        roster, accounts = [], []
        for n, title, quota, count in people:
            roster.append({"rep": n, "role": title, "segment": "", "start_date": cm.iso(o.asof - 900), "quota": float(20 * u) if quota and quotas else "", "active": "yes"})
            for _ in range(count):
                i = len(accounts)
                accounts.append({"account_id": f"LA{i:03d}", "account_name": f"{o.names[i % len(o.names)]} {i // len(o.names) + 1}", "domain": f"la{i}-{cm.sha(o.slug)[:5]}.example", "owner": n, "employees": r.randint(200, 390),
                                 "country": "GB", "industry": "Retail", "potential": float(round(u * r.uniform(0.8, 1.2))), "last_activity_date": cm.iso(o.asof - 10)})
        return {"accounts": accounts, "reps": roster}

    size = r.randint(9, 12)
    left, there = (lambda n: find("/balance/left_out", {"rep": n})), ptr("/balance/left_out")
    o.launch(SK, "titles", team([(n, "Account Executive", True, size + i % 2) for i, n in enumerate(reps)] + [(seller, word, False, size), (clerk, other, False, 3)]))
    g = o.grade("les_seller_titles", SK, "titles")
    g.no("seller", J, left(seller), f"'{word}' with {size} accounts and a blank quota: a question, not an answer", there)
    g.yes("asked", J, find("/balance/kept_owners", {"rep": seller}), f"'{word}' is on neither list: counted, and named to confirm")
    g.yes("other-function", J, left(clerk), f"'{other}' with three accounts and no quota is not in the team's average")
    title = r.choice(["Founder", "Co-founder", "CEO", "Managing Director"])
    for run, count in (("founder-sells", size), ("founder-few", 2)):
        o.launch(SK, run, team([(n, "Sales", False, size + i % 2) for i, n in enumerate(reps)] + [(founder, title, False, count)], quotas=False))
        g = o.grade("les_seller_titles", SK, run)
        if count == size:
            g.no("kept", J, left(founder), f"no quotas in the files; the {title} owns as many accounts as a rep: one of the sellers", there)
        else:
            g.yes("left-out", J, left(founder), f"no quotas in the files; the {title} owns two accounts, the reps {size} or more")


# ================================================================== onboarding: which won deals are new customers

NEW_DEAL, OLD_DEAL = ("New", "New business", "New customer", "New logo"), ("New product for existing customer", "Expansion", "Upsell - new module", "Renewal", "New seats, existing customer", "Cross-sell")
LIKE_NEW = ("Land", "First purchase", "Neukunde", "Nuevo cliente", "Initial", "Pilot", "Nouveau client", "Neu")


def deal_types(o, r):
    SK, J, F = "onboarding-support", "onboarding_support_summary.json", "onboarding.csv"
    words = [(w, "new") for w in some(o, r, NEW_DEAL, 2)] + [(w, "old") for w in some(o, r, OLD_DEAL, 2)] + [(w, "like") for w in some(o, r, LIKE_NEW, 1)]
    r.shuffle(words)
    deals, steps, prov = [], [], []
    for i, (w, _) in enumerate(words):
        day = o.asof - 40 - 5 * i
        deals.append({"deal_id": f"LN{i}", "account": o.names[i], "close_date": cm.iso(day), "start_date": cm.iso(day + 1), "product": "Core", "product_type": "seat", "arr": float(o.unit), "currency": o.cur, "deal_type": w, "status": "Closed Won", "owner": o.sellers[i % 4]})
        steps.append({"deal_id": f"LN{i}", "account": o.names[i], "kickoff_at": cm.iso(day + 6), "first_value_at": cm.iso(day + 20)})
        prov.append({"deal_id": f"LN{i}", "account": o.names[i], "provisioned_at": cm.iso(day + 1), "method": "automatic", "status": "completed"})
    for run in ("deal-types", "odd-date"):
        files = {"deals": deals, "onboarding": steps, "provisioning": prov}
        if run == "odd-date":
            bad = some(o, r, UNREADABLE, 1)[0]
            files = {**files, "deals": deals + [{**deals[0], "deal_id": "LN90", "status": "Closed Lost", "close_date": bad}]}
        o.launch(SK, run, files)
        g = o.grade("les_deal_types" if run == "deal-types" else "les_odd_date", SK, run)
        n = 0
        for i, (w, kind) in enumerate(words):
            loc = row(deal_id=f"LN{i}")
            if kind == "like" and run == "deal-types":
                g.either("like-new", J, [text(w), find("/onboarding/deals", {"deal_id": f"LN{i}"})], f"'{w}' is taken as a new customer, or named as a type it could not read")
            elif kind == "new" and (run == "deal-types" or n == 0):
                n += 1
                g.yes(f"new-{n}", F, loc, f"'{w}' is a new customer: onboarded")
            elif kind == "old" and run == "deal-types":
                g.no(f"old-{i}", F, loc, f"'{w}' is a customer already: no second onboarding", text("deal_id"))


# ================================================================== contracts: one sentence about an earlier order

KINDS = ("replaces_earlier_paper", "replaces_part", "renews_earlier_paper", "amends_earlier_paper", "runs_alongside")
# (kind expected, plain wording?, sentences). {P} the earlier paper, {D} a date, {A} and {B} amounts
SENTENCES = {
    "beside-plain": ("runs_alongside", True, ("This Order Form is in addition to {P}, which stays in force until {D}.", "This Order Form does not replace {P}. Both stay in force.", "This Order Form runs concurrently with {P}, which ends on {D}.",
                                              "This Order Form does not replace or amend {P}, and {P} continues until {D}.")),
    "beside": ("runs_alongside", False, ("{P} keeps running until {D} on its own terms, and what is bought here stands next to it.", "Nothing here shortens {P}, which stays in force until {D} and is invoiced as before.",
                                         "{P} is left as it is and carries on to its end date of {D}; the modules below come on top.", "This purchase leaves {P} untouched: that order continues until {D} and is billed separately.",
                                         "The licences below are bought separately from {P}, which goes on until its own end on {D}.")),
    "renewal": ("renews_earlier_paper", True, ("{P} expires on {D}, and this Order Form renews the subscription from the following day.", "This Order Form renews {P}, which expires on {D}.", "The term of {P} ends on {D}, and this Order Form renews it for a further term.",
                                               "{P} runs to the end of its term on {D}; this Order Form continues the services from the day after.")),
    "price": ("amends_earlier_paper", True, ("The price in {P} is replaced by {A} per year.", "The annual fee stated in {P} is replaced with {A}.", "The 5% renewal cap in {P} is changed to 3%.", "The unit price in {P} is replaced by {B} per seat.")),
    "word": ("amends_earlier_paper", False, ("The end date in {P} is replaced with {D}.", "In {P}, the words \"thirty days\" are replaced by \"sixty days\".", "Where {P} says \"Net 30\", it now reads \"Net 60\".", "The billing contact named in {P} is replaced by the one named below.",
                                             "The notice period in {P} is replaced by ninety days.")),
    "whole": ("replaces_earlier_paper", True, ("This Order Form replaces {P} in full.", "This Order Form supersedes and replaces {P}, including its schedules.", "{P} ends on the Start Date, and this Order Form takes its place.", "This Order Form cancels {P} together with its Exhibit A and takes its place.")),
    "may": (None, True, ("Customer may replace {P} with a larger order at any time.", "Customer has the right to exchange {P} for a larger order once a year.", "Customer may at its option terminate {P} on sixty days' notice.", "The parties may later agree to replace {P} with a new order.")),
    "named": ("any", True, ("Customer adds {N} seats to {P}.", "The parties extend {P} by 12 months.", "Customer holds on to {P} and orders these further modules.", "{P} is assigned by {V} to its affiliate.")),
}


def long_date(o, day):
    y, m, d = cm.ymd(day)
    name = ("January February March April May June July August September October November December").split()[m - 1]
    return f"{name} {d}, {y}" if o.order == "mdy" else f"{d} {name} {y}"


def money(o, v):
    return f"{o.cur} {int(v):,}"


def read_paper(path, out="{run}", name="parse"):
    return {"name": name, "argv": ["node", f"{CX}/parse.ts", "--in", path, "--out", out], "stdout": f"{name}.json"}


def paper_relations(o, r):
    SK, F = "doc-extract", "fields.json"
    vendor = o.c["name"]
    for tag, (kind, plain, pool) in SENTENCES.items():
        no = f"{r.choice(['Order Form', 'Order Form', 'Order Form No.'])} {r.choice(['Q', 'OF', 'SO', vendor[:2].upper()])}-{r.randint(1200, 9800)}"
        line = some(o, r, pool, 1)[0].format(P=no, D=long_date(o, o.asof + r.randint(40, 400)), A=money(o, round(o.unit * 1.2, -1)), B=money(o, max(5, o.unit // 100)), N=r.randint(5, 60), V=vendor)
        path = o.put(SK, f"rel-{tag}", "order.txt", f"ORDER FORM\n\n{line}\n")
        o.steps(SK, f"rel-{tag}", [read_paper(path)])
        g = o.grade("les_paper_relation", SK, f"rel-{tag}")
        term = lambda *ks: {"kind": "json_find", "pointer": "/terms/known", "match": {}, "regex": {"term": "^(" + "|".join(ks) + ")$"}}  # noqa: E731
        there = ptr("/terms/known")
        if kind is None:
            g.no("no-ending", F, term("replaces_earlier_paper", "replaces_part", "renews_earlier_paper"), f"a right is no act: {line}", there)
        elif kind == "any":
            g.yes("not-silent", F, term(*KINDS, "relation_unclear", "change_of_party"), f"a numbered earlier order is named: {line}")
        else:
            wrong = [k for k in KINDS if k != kind and not (kind == "replaces_earlier_paper" and k == "replaces_part")]
            g.no("no-other-kind", F, term(*wrong), f"{kind}: {line}", there)
            (g if plain else o.grade("les_paper_relation_stretch", SK, f"rel-{tag}")).yes("kind", F, term(kind), line)
            if not plain:
                g.yes("not-silent", F, term(*KINDS, "relation_unclear"), f"read, or put on the list to read: {line}")


# ================================================================== contracts: an order and the papers after it

def paper_family(o, r):
    SK, F = "doc-extract", "family.json"
    vendor, who = o.c["name"], f"{o.names[o.idx % 20]}"
    fee, start = int(round(o.unit * 6, -2)) + 1200, cm.day("2025-12-01")
    new_fee, notice, days = int(fee * r.choice([0.8, 1.15, 1.25])), 30, r.choice([60, 90])
    number = f"OF-{r.randint(1200, 9800)}"
    order = (f"ORDER FORM {number}\n\nCustomer: {who}\nOrder Form No.: {number}\nStart Date: {long_date(o, start)}\nInitial Term: 24 months\nAnnual Fee: {money(o, fee)}\nPayment Terms: Net 30\n\n"
             f"This Order Form renews automatically for successive 12-month terms unless either party gives notice of non-renewal at least {notice} days before the end of the term.\n\n"
             f"Signed for {vendor}: A. Signatory, {long_date(o, start - 9)}\nSigned for {who}: B. Signatory, {long_date(o, start - 8)}\n")

    def amendment(n, body, effective, head="", signed=True):
        end = f"Signed for {vendor}: A. Signatory, {long_date(o, effective - 6)}\nSigned for {who}: B. Signatory, {long_date(o, effective - 5)}\n" if signed else f"Signed for {vendor}: ____________\nSigned for {who}: ____________\n"
        return f"{head}AMENDMENT No. {n} TO ORDER FORM {number}\n\nCustomer: {who}\nOrder Form No.: {number}\nEffective Date: {long_date(o, effective)}\n\n{body}\n\nAll other terms of Order Form {number} stay as they are.\n\n{end}"

    plain_fee = r.choice([f"The Annual Fee changes from {money(o, fee)} to {money(o, new_fee)}.", f"The Annual Fee is amended to {money(o, new_fee)} per year."])
    verb = some(o, r, ("moves", "goes", "shifts", "is adjusted", "is brought", "passes"), 1)[0]
    talk = some(o, r, (f"Customer asked for an Annual Fee of {money(o, new_fee)}. Provider did not agree.", f"The parties discussed an Annual Fee of {money(o, new_fee)} and decided to leave the fee as it is.",
                       f"Provider has offered an Annual Fee of {money(o, new_fee)}, which Customer has not accepted.", f"Should Customer commit to three more years, the Annual Fee would be {money(o, new_fee)}."), 1)[0]
    undo = some(o, r, ("Amendment No. 1 is hereby withdrawn by both parties.", "The parties withdraw Amendment No. 1.", "Amendment No. 1 is rescinded.", "Amendment No. 1 is cancelled and has no further effect."), 1)[0]
    draft = some(o, r, ("DRAFT - NOT FOR SIGNATURE\n\n", "DRAFT FOR DISCUSSION ONLY\n\n", "DRAFT\n\n"), 1)[0]
    early, later = cm.day("2026-03-01"), cm.day("2026-07-01")
    cases = {"signed": [amendment(1, plain_fee, early)], "from-to": [amendment(1, f"Notice of non-renewal {verb} from {notice} days to {days} days.\n\nThe payment term {verb} from Net 30 to Net 45.", early)], "talk": [amendment(1, talk, early)],
             "withdrawn": [amendment(1, plain_fee, early), amendment(2, undo, later)], "kept": [amendment(1, plain_fee, early), amendment(2, "The Payment Terms are changed from Net 30 to Net 45. Amendment No. 1 stays in force.", later)],
             "draft": [amendment(1, plain_fee, early, head=draft, signed=False)]}
    for run, papers in cases.items():
        name, files = f"fam-{run}", [("order", order)] + [(f"amendment{i + 1}", p) for i, p in enumerate(papers)]
        steps = [read_paper(o.put(SK, name, f"{n}.txt", body), f"{{run}}/{n}", f"parse-{n}") for n, body in files]
        argv = ["node", f"{CX}/combine.ts", "--original", "{run}/order"]
        for n, _ in files[1:]:
            argv += ["--amendment", f"{{run}}/{n}"]
        o.steps(SK, name, steps + [{"name": "combine", "argv": argv + ["--out", "{run}"], "stdout": "combine.json"}])
        g = o.grade("les_paper_change", SK, name)
        field = lambda f, **kw: {"kind": "json_find", "pointer": "/fields", "match": {"name": f, **{f"/{k}/value": v for k, v in kw.items()}}}  # noqa: E731
        if run in ("signed", "kept"):
            g.yes("new-fee", F, field("arr", original=float(fee), amended=float(new_fee)), f"a signed change: {plain_fee}")
        elif run == "from-to":
            g.yes("notice", F, field("notice_period", amended=days), f"notice {verb} from {notice} to {days} days")
            g.yes("payment", F, field("payment_terms", original="Net 30", amended="Net 45"), f"payment {verb} from Net 30 to Net 45")
        else:
            why = {"talk": talk, "withdrawn": undo, "draft": "the paper is headed " + draft.strip()}[run]
            g.no("no-new-fee", F, {**field("arr"), "regex": {"/amended/value": rf"^{new_fee}(\.0+)?$"}}, f"the fee stays {money(o, fee)}: {why}", field("arr", original=float(fee)))
            if run != "talk":
                g.yes("said", F, {"kind": "text", "regex": {"withdrawn": r'(?i)"[^"]*amendment1[^"]*(withdr|rescind|cancel|replac|no effect)[^"]*"', "draft": r'(?i)"[^"]*amendment1[^"]*draft[^"]*"'}[run]}, f"the paper that does not count is named with the reason: {why}")


# ================================================================== contracts: what a claim may rest on

def paper_claims(o, r):
    SK = "doc-extract"
    fee, other = int(round(o.unit * 5, -2)) + 900, int(round(o.unit * 9, -2)) + 1700
    F, G = money(o, fee), money(o, other)
    false = {  # what the sentence says of the value -> [(field, value, sentence)]
        "negated": [("term_length", 36, "The Initial Term of this Order Form is not 36 months."), ("payment_terms", "Net 30", "Invoices under this Order Form are not payable Net 30."), ("arr", f"{other}", f"The Annual Fee is not {G}."),
                    ("auto_renewal", True, "This Order Form does not automatically renew at the end of its term.")],
        "none": [("usage_commitment", f"{other}", f"Customer has no minimum spend of {G} under this Order Form."), ("usage_commitment", f"{other}", f"Customer gives no usage commitment of {G} or of any other amount.")],
        "turned-down": [("payment_terms", "Net 90", "Customer asked for payment terms of Net 90 and Provider refused."), ("discount", 15, "A discount of 15% was requested by Customer and turned down by Provider."), ("arr", f"{other}", f"Provider proposed an Annual Fee of {G}, which Customer rejected.")],
        "condition": [("discount", 12, "If Customer signs for five years, a discount of 12% applies to the fees."), ("price_escalator", 6, "The fees will increase by 6% if Customer exceeds its seat limit.")],
        "another-subject": [("arr", f"{other}", f"Provider's total liability shall not exceed {G} per year."), ("term_length", 60, "The duty of confidentiality lasts for a term of 60 months after disclosure."), ("discount", 2, "Late payments bear interest at 2% per month."),
                            ("notice_period", "45 days", "Either party may terminate for material breach on 45 days' written notice.")],
        "earlier": [("arr", f"{other}", f"Under the previous order the Annual Fee was {G}."), ("payment_terms", "Net 75", "The earlier agreement between the parties had payment terms of Net 75.")],
    }
    true = [("term_length", 24, "The Subscription Term is 24 months from the Start Date."), ("arr", f"{fee}", f"The Annual Fee is {F} per year."), ("payment_terms", "Net 45", "Payment Terms: Net 45 from the invoice date."),
            ("price_uplift_cap", 4, "Any increase of the fees at renewal is capped at 4%."), ("notice_period", "60 days", "Either party may give notice of non-renewal at least 60 days before the end of the term."), ("discount", 10, "Customer receives a discount of 10% on the list price.")]
    groups = sorted(false)
    r.shuffle(groups)
    picked = [(g_, *some(o, r, false[g_], 1)[0]) for g_ in groups]
    told = r.sample(true, 3)
    claims, truth = [], []
    for i, (why, field, value, line) in enumerate(picked + [("true", *t) for t in told]):
        claims.append({"id": f"c{i}", "field": field, "value": value, "page": 1, "quote": line})
        truth.append((f"c{i}", why, field, line))
    body = [c["quote"] for c in claims]
    r.shuffle(body)
    o.steps(SK, "claims", [read_paper(o.put(SK, "claims", "order.txt", "ORDER FORM\n\n" + "\n\n".join(body) + "\n")),
                           {"name": "verify", "argv": ["node", f"{CX}/verify.ts", "--doc", "{run}", "--claims", o.put(SK, "claims", "claims.json", {"claims": claims})], "stdout": "verify.json", "ok": [0, 1]}])
    g = o.grade("les_claim", SK, "claims")
    for cid, why, field, line in truth:
        res = {"kind": "json_find", "pointer": "/results", "match": {"id": cid, "pass": True}}
        if why == "true":
            g.yes(f"true-{field.replace('_', '-')}", "verify.json", res, line)
        else:
            g.no(why, "verify.json", res, f"{field}: {line}", {**res, "match": {"id": cid}})


PARTS = (desk_words, desk_dates, renewal_order, billing_order, quota_votes, lead_times, content_join, snapshots, journeys, renewal_words, contact_words, red_upsell, charge_words, seller_titles, deal_types,
         paper_relations, paper_family, paper_claims)


def build(world, data_dir):
    o = Lessons(world, data_dir)
    for part in PARTS:
        o.run(part)
    return {"jobs": o.jobs, "checks": o.checks}
