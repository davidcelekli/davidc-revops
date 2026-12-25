"""Every failure-mode page of the RevOps wiki as interview answers, and the plan that spreads them over the cohort.

ANSWERS: mode -> (question, an answer that shows it, an answer about the same thing that does not).
ELSEWHERE: mode -> (question on a page of another wiki stage, an answer that shows it), for the modes heard in two stages.
Questions, what they listen for, and who they are asked of come from the wiki pages; severity, owner, proof and the rest
are read from the failure-mode page in service_audit.py.
"""
import functools
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2]
WIKI = BENCH.parent / "skills/revops-complete-audit/references/wiki"
STAGES = {"marketing-demand": 1, "sales-deal-execution": 2, "contract-to-cash": 3, "delivery-customer-success": 4, "renewal-expansion": 5,
          "revops-operating-system": 6}
# the profile table of the skill's SKILL.md
AXES = {"size": ("early-stage", "smb", "mid-market", "enterprise"),
        "motion": ("plg", "inside-sales", "field-sales", "hybrid-motion", "partner-channel"),
        "model": ("seat-subscription", "usage-based", "hybrid-pricing", "transactional", "services-heavy", "marketplace"),
        "offering": ("software-platform", "api-product", "data-product", "physical-product", "professional-services"),
        "complexity": ("simple-deal", "complex-deal"), "data_sensitivity": ("low-data-sensitivity", "sensitive-data"),
        "market_focus": ("horizontal-saas", "vertical-saas")}

ANSWERS = {
    # marketing and demand
    "marketing-measured-on-lead-volume": ("MKT-Q01", "Marketing is paid on lead count. Sales says most of them never had a budget.",
        "We count leads, but the target and the bonus are on pipeline that sales accepted."),
    "pipeline-credit-disputed": ("MKT-Q05", "Sales and marketing each claim the same deals; the last campaign import overwrote the source.",
        "Two fields, sourced and influenced; the first is locked at creation. We argued about it in 2023 and settled it."),
    "slow-untiered-lead-response": ("MKT-Q10", "It waits in a shared inbox until someone looks, usually two days.",
        "On call rota; a demo request at night gets a person within the hour. Ebook downloads can wait two days, on purpose."),
    "unassigned-leads": ("LLC-Q13", "It sits with no owner. We found ninety of them last month.",
        "A catch-all queue with a named owner, cleared every morning. It had ninety leads at launch and none since."),
    "no-recycle-path": ("LLC-Q07", "It is closed as lost and nobody looks again.",
        "It goes to nurture with a return date; some do get closed for good, when the company shuts."),
    "icp-not-in-data": ("ICP-Q01", "We know them when we see them; none of it is a field.",
        "Five fields, filled by enrichment. The founders still like to describe it as a feeling."),
    "ai-sdr-without-baseline": ("SDR-Q10", "An agent has written to every lead since May. Nobody noted what people converted before that.",
        "One answers web chat. For six weeks half the leads went to people, and we kept it because the two rates matched."),
    "idle-owned-accounts": ("ICP-Q05", "As many as they like, for as long as they like. One rep holds 900 and has called 40.",
        "Sixty, and an account with no activity for 90 days goes back. Four are idle now, on a written exception for parental leave."),
    "opaque-routing-rules": ("LLC-Q11", "Somewhere in three tools. The person who built it left, and nobody dares touch it.",
        "One table, read top to bottom, owned by RevOps. There are 22 rules; each has a reason beside it."),
    "owned-account-leads-misrouted": ("LLC-Q06", "It goes round robin like any other lead, and the account owner hears about it from the customer.",
        "To the account's owner, by a match on domain. Personal addresses go to a person who checks; six did last week."),
    "sdr-handoff-without-criteria": ("SDR-Q02", "If they turned up, it counts. AEs say half of them were a waste of time.",
        "Four conditions on one page, signed by both teams. AEs turned down 12% last quarter and gave the reason each time."),
    "segments-dont-predict-deals": ("ICP-Q02", "By headcount, because the CRM had it. Deal size and cycle look the same in all three groups.",
        "By locations. Deal size and cycle differ fourfold between groups; headcount looked the same everywhere, so we dropped it."),
    "self-serve-and-sales-split": ("LLC-Q18", "It doesn't. Signups live in the product database, and sales finds out when the customer mentions it.",
        "As its own stage, on the account. Most signups never reach sales, and that is the rule: only those past ten users do."),
    "stage-and-status-mixed": ("LLC-Q04", "There is one field. It says MQL, Called twice, Qualified or On holiday.",
        "Two fields: where the lead is, and what the rep is doing. They used to be one; the old field is read-only."),
    "stale-scoring-model": ("LLC-Q03", "It was set up when we bought the tool, four years ago. Nobody has checked it against wins.",
        "In September, against a year of wins. The threshold stayed where it was, because the test said it should."),
    "unbalanced-territories": ("ICP-Q04", "On nothing. They follow who joined first, and two reps have most of the good accounts.",
        "On potential and workload. Past sales differ a lot between reps, and we expected that: two patches are new."),
    "undefined-lifecycle-stages": ("LLC-Q01", "There is no document. Ask marketing and sales what a qualified lead is and you get two answers.",
        "One page, five stages, signed by both heads in January. Sales wanted a sixth and lost the argument."),
    "uneven-lead-distribution": ("LLC-Q14", "It doesn't. Leads kept going to someone who was away for three weeks, and new hires get a full share.",
        "It skips anyone marked away and gives new hires half. Shares are unequal this month because two people are ramping."),
    # sales and deal execution
    "stale-pipeline": ("SAL-Q04", "A third of open deals have a close date in the past. We tidy up at quarter end.",
        "Four, all from this week. Past dates are blocked on save, and a third push needs the manager."),
    "forecast-without-category-rules": ("FCS-Q01", "Each manager calls a number from experience; commit means whatever they need it to mean.",
        "Managers do call a number, against written rules for commit, and the two are compared on Monday."),
    "forecast-bias": ("FCS-Q04", "Two managers are always 30% high. We take it off in our heads.",
        "Within 6% for four quarters, misses on both sides. We keep every call and show each manager their own record."),
    "unclear-discount-authority": ("DDK-Q01", "It depends who you ask. Approvals are in chat.",
        "The written matrix: ten points for the manager, twenty for the desk. Chat only carries the link to the approval."),
    "fixed-coverage-rule": ("PIP-Q05", "Three times quota, for every team, because that is the rule everyone uses.",
        "It works out near three times for enterprise and two for renewals, from each team's own win rates."),
    "quotes-outside-the-crm": ("CPQ-Q01", "In a spreadsheet on the rep's laptop; most are never linked to a deal.",
        "From the opportunity. Finance exports them to a spreadsheet afterwards, for its own review."),
    "security-review-found-late": ("PSC-Q03", "Usually when their procurement team sends the questionnaire, the week we expected to sign.",
        "At discovery, in a required field. Last year one questionnaire came late, and it is in the review notes."),
    "custom-deal-without-feasibility-check": ("DDK-Q09", "The rep says yes and tells engineering after the signature. Two of those are still not built.",
        "Engineering answers in writing before the quote goes out. We said no to three last quarter and lost one of those deals."),
    "early-discounting": ("SAL-Q03", "On the first call, usually before anyone asks. It gets the next meeting.",
        "After the proposal; the field is locked until then. Buyers do ask on the first call, and reps have a line for it."),
    "product-launched-before-quoting-ready": ("CPQ-Q07", "No. It was on the website for a month before it had a price in the tool, so reps typed it in by hand.",
        "Yes, all three. The launch moved back two weeks because billing wasn't ready the first time we checked."),
    "quote-order-mismatch": ("CPQ-Q09", "We don't know. Billing finds them one by one and changes the invoice by hand.",
        "Two of 140, from a weekly comparison. Both were a changed start date, and both were fixed before billing."),
    "redlines-on-every-deal": ("PSC-Q06", "Everyone negotiates, even at two thousand a year. Legal sees every contract.",
        "Click-through under 25 thousand, ours with a fallback list above it. The largest accounts do negotiate every clause."),
    "seller-activity-stages": ("PIP-Q01", "Called, Demo done, Proposal sent, Chasing. It is a list of what the rep did.",
        "Each one names something the buyer did. The fourth is still called Proposal, but needs the buyer's written yes to the plan."),
    "side-terms-outside-deal-desk": ("DDK-Q04", "Yes, by email. Finance heard of one when the customer stopped paying and quoted it back.",
        "No; the form is locked. A rep tried in an email in June, the desk caught it, and it went through approval."),
    "single-threaded-deals": ("SAL-Q01", "One contact each, in all six. We met the person who signs on the last call, if at all.",
        "Four or more people each, and the signer by the second meeting. One win had a single contact, a sole trader."),
    "undefined-win-rate": ("PIP-Q06", "It depends on the report. Some leave out the no-decisions, some divide by everything opened.",
        "Won over won plus lost, no-decision counted as lost, by close date. Marketing asked for another version; it has another name."),
    "unenforced-stage-requirements": ("PIP-Q03", "The guide lists five fields. Nothing stops you, so most deals in proposal have two of them.",
        "Five fields, and the move is blocked without them. Managers can override, which happened three times, each with a reason."),
    "unplanned-ramp-and-attrition": ("SAL-Q13", "About seven months, and five of twenty left. The plan counts everyone at full quota from day one.",
        "About seven months, and five of twenty left. The plan has both: a ramp curve and four leavers a year."),
    "lost-deals-never-reopened": ("PIP-Q18", "Nobody. Closed lost is the end of it; we've found old losses come back to a competitor's renewal without us.",
        "The rep sets a revisit date from the reason, the competitor's renewal for most. Ops sends the due list monthly; no-need losses aren't on it."),
    "unreliable-loss-reasons": ("PIP-Q07", "A free text box. Most say Price or Other, and nobody reads them.",
        "A list of nine with a note, checked by the manager. Price is the top reason, and buyer interviews say the same."),
    # contract to cash
    "overdue-invoices-not-chased": ("BIL-Q08", "Nobody owns it. We notice when cash is short.",
        "Collections, by name, reviewed each Monday. Two invoices are past 60 days, both in dispute."),
    "manual-provisioning-after-close": ("CWH-Q04", "Support reads the contract and types it into the admin screen, in a day or a week.",
        "The closed deal creates the workspace. Only custom data feeds are set up by hand, with a ten-day promise."),
    "booked-deal-differs-from-contract": ("CWH-Q02", "Nobody does. Finance finds one when the customer complains about the invoice.",
        "The desk checks every one. Last quarter it found two differences and fixed both before the invoice."),
    "unbilled-usage": ("BIL-Q03", "Someone exports the meter and types the overage. Nobody compares it with the rate in the contract.",
        "The meter writes the line at the contract rate, and finance samples ten a month."),
    "pricing-change-surprises-customers": ("BIL-Q06", "They found out from the invoice. We refunded about forty and stopped counting.",
        "Two letters, 90 and 30 days ahead, then the invoice. Three customers complained all the same, and none was refunded."),
    "rpo-read-as-forecast": ("FIN-Q06", "It is everything signed, so the board uses it as next year's revenue.",
        "Signed and not yet recognised; next year's part is split out. The board sees it beside the forecast, with a note that it is not one."),
    # delivery and customer success
    "onboarding-without-success-criteria": ("ONB-Q04", "We show the product and ask for questions. There is no written plan.",
        "Each has a plan with a baseline and a date. One customer refused to share a baseline, and we wrote that down."),
    "context-lost-at-cs-handoff": ("ONB-Q01", "A name and a start date. The CSM asks the customer why they bought.",
        "The package, with goals and promises, before the close. The CSM still asks the customer to confirm them."),
    "untiered-support-load": ("SUP-Q02", "Everyone waits in one queue; the biggest customers wait as long as the free ones.",
        "Four hours for the top plan, a day for the rest, read weekly. One queue, sorted by promise."),
    "health-score-not-validated": ("CSM-Q01", "Logins and a gut feel. We never checked it against who left.",
        "Usage, tickets and payment, tested against last year's churn. Logins were dropped: they predicted nothing."),
    "contact-only-at-renewal": ("CSM-Q03", "When the renewal comes up. There is no date of last contact anywhere.",
        "Monthly for the top tier, twice a year for the rest, and the date is on the account. The small ones get email only, by design."),
    # renewal and expansion
    "renewal-not-created-at-close": ("REN-Q05", "Nothing. The renewal is created by hand when someone remembers.",
        "The renewal appears for next year, dated and owned. Add-ons are merged into it by hand."),
    "unclear-expansion-ownership": ("REN-Q03", "Both the rep and the CSM think they do, and nobody wrote it down.",
        "Renewals the CSM, upsell the account manager, page two of the rules. We rewrote it after a dispute."),
    "churn-not-classified": ("REN-Q10", "We know the total. The reason is blank on most of them.",
        "All three, with a reason on every lost account. 'Other' is 4% and shrinking."),
    "renewals-worked-late": ("REN-Q01", "About two weeks before, when the invoice is due. The same for every account.",
        "120 days, or 180 for anything marked at risk. One started at two weeks last quarter: the customer had signed a 60-day pilot."),
    "usage-forecast-as-bookings": ("REN-Q11", "We put the commitment in the month it was signed, like any booking, and call that the revenue.",
        "From usage trends for metered customers and by opportunity for the rest. The two are shown on separate lines and never added."),
    # operating system
    "forecast-call-on-stale-data": ("CAD-Q02", "There is no cutoff. Half the pipeline is updated during the call.",
        "Thursday 17:00. Later changes count for next week, and we list who was late."),
    "undocumented-crm-fields": ("DMO-Q08", "There isn't one. Anyone can add a field, and there are four for industry.",
        "Last month, by the CRM administrator. It lists 40 unused fields due for removal."),
    "revops-as-ticket-queue": ("RTD-Q01", "Whatever comes in. The list is the ticket queue, first come, first served.",
        "The charter says: process, data, tools, planning. Tickets get a fifth of the time, with a cap."),
    "untested-automation-changes": ("SYS-Q04", "Straight in production on a Friday. We found out on Monday.",
        "In the sandbox, with six cases, signed by the team lead. One failed there, which is the point."),
    "conflicting-metric-definitions": ("RPT-Q03", "Every quarter. Finance and sales each bring their own ARR.",
        "Once, in March. Now each metric has one owner and one formula, on the first page."),
    "account-hierarchy-missing": ("DMO-Q03", "From whatever was typed at signup. One group is eleven accounts in three segments, with no parent.",
        "From the parent. A small team at a large company is marked enterprise, and its rep can ask for an exception."),
    "agent-workflows-without-an-owner": ("RTD-Q07", "About a dozen, set up by whoever had the idea. When one wrote to the wrong customers, nobody knew whose it was.",
        "Seven, each with a named owner and a switch. One made a mistake in August; its owner had it off within the hour."),
    "comp-pays-wrong-behaviour": ("PLN-Q07", "The same rate on everything, automatic renewals included. The best paid rep opened no new account this year.",
        "More for new business, little for a renewal with more spend, nothing for an automatic one. Reps dislike the last part."),
    "decks-built-by-hand": ("RPT-Q06", "An analyst, from eight exports, for four days. The two decks had different churn last time.",
        "Both come from the same dashboard in an hour. The comments are typed by hand, and that takes most of it."),
    "plan-not-reforecast": ("PLN-Q16", "None written. We're 20% behind with three seats still empty, and the board deck still shows the January plan.",
        "Four, written in the plan: pace, seats, leavers and projected coverage. Two fired in May; we re-forecast as a named version and left quotas alone."),
    "comp-change-without-required-steps": ("PLN-Q18", "One plan for everyone, emailed in March. Nobody asked the German works council, and half the Californians never signed.",
        "A checklist per country. Germany agreed it with the works council in November; every Californian signed before January. Targets went out on day one."),
    "quota-without-capacity": ("PLN-Q01", "It started from the board's number, divided by the reps we have. Nobody asked if they could carry it.",
        "From both. The target was 15% above what the team can carry, so we moved two launches and wrote down the rest as a gap."),
    "reviews-without-actions": ("CAD-Q01", "Five meetings a week. We look at the dashboard and agree it's bad; nothing is written down.",
        "Weekly, monthly, quarterly; each ends with named actions, and the next one starts with them. Two were late last week."),
    "sla-breaches-not-tracked": ("HND-Q09", "Nothing happens. The targets are on a slide, and nobody measures them.",
        "The owner is alerted at 80% of the time, the manager at the breach. There were nine last month, all with a cause."),
    "stale-playbooks-and-battlecards": ("ENB-Q02", "In a shared drive, with no owner. The main battlecard is about a product they stopped selling in 2023.",
        "One library, an owner per page, reviewed each quarter. The oldest page is from 2023 and was checked in October."),
}

ELSEWHERE = {
    "ai-sdr-without-baseline": ("RTD-Q07", "One agent that books meetings. Support owns it and fixes it; we have no figure from before it started."),
    "booked-deal-differs-from-contract": ("SYS-Q03", "A person ticks a box. The amount on the deal is the rep's last guess, and the contract says something else."),
    "churn-not-classified": ("RPT-Q11", "The board sees one churn number. There is a reason field, and it is empty."),
    "comp-pays-wrong-behaviour": ("FIN-Q07", "Finance sees one total a year. It turned out we paid full commission on renewals nobody worked."),
    "conflicting-metric-definitions": ("FIN-Q01", "Not written down. Sales counts ARR at signature and finance at go-live, so the two never match."),
    "contact-only-at-renewal": ("REN-Q02", "Nobody calls between onboarding and the renewal notice."),
    "context-lost-at-cs-handoff": ("CWH-Q10", "An email with the customer's name. What was promised stays with the rep."),
    "forecast-bias": ("CAD-Q05", "Recorded, yes. Week three has been a quarter above the result in each of the last four quarters."),
    "forecast-without-category-rules": ("CAD-Q05", "There are calls, but commit means something else on each team, so last quarter's can't be added up."),
    "idle-owned-accounts": ("HND-Q05", "Forever. Nothing happens; a third have had no activity this year."),
    "manual-provisioning-after-close": ("SYS-Q02", "Nothing. Someone reads the email and sets the customer up by hand, and we hear about it when they can't log in."),
    "opaque-routing-rules": ("SYS-Q06", "Maybe forty, in three tools. Two of them assign the owner, and we don't know which runs last."),
    "owned-account-leads-misrouted": ("CSM-Q09", "To the web form, so it lands with a random new-business rep and takes a week to come back."),
    "pricing-change-surprises-customers": ("CPQ-Q08", "There is a list for products. Price changes aren't on it, and customers learn of them from the invoice."),
    "quota-without-capacity": ("ICP-Q11", "From the target. We divided it by the open seats and hired against that."),
    "quote-order-mismatch": ("BIL-Q01", "Typed from the order form. One in ten has a different quantity from the quote."),
    "quotes-outside-the-crm": ("SYS-Q01", "Accounts and deals are in the CRM. Quotes are in documents on people's drives."),
    "renewal-not-created-at-close": ("DMO-Q04", "New business only. There is no renewal type; we add one by hand if we remember."),
    "renewals-worked-late": ("PIP-Q13", "They use the new-business stages, and the record is opened a couple of weeks before the date."),
    "self-serve-and-sales-split": ("SAL-Q08", "When a rep notices. One customer had bought online the day before and got a higher quote from us."),
    "side-terms-outside-deal-desk": ("FIN-Q08", "Eleven. Most were promises in emails that never reached us."),
    "slow-untiered-lead-response": ("HND-Q11", "Same queue as everything else, about a day and a half. We never chose a target."),
    "stale-pipeline": ("CAD-Q04", "Nothing changed. The same forty deals with last quarter's dates are on the list again."),
    "unbalanced-territories": ("PLN-Q05", "Equal heads per region. One region has four times the accounts of another."),
    "unclear-expansion-ownership": ("CSM-Q08", "It isn't written. Whoever hears about it first works it, and twice both did."),
    "undefined-win-rate": ("RPT-Q02", "Everyone knows what ARR and retention are, and those are written. Win rate isn't; each dashboard has its own."),
    "unenforced-stage-requirements": ("SYS-Q07", "None block and none warn. The list is in the onboarding deck."),
    "unplanned-ramp-and-attrition": ("SDR-Q07", "We took last year's number plus two. Promotions and leavers aren't in it, and we were six short by June."),
    "unreliable-loss-reasons": ("REN-Q07", "Seven say Other. We'd have to ask the CSM, and two of those have left."),
    "usage-forecast-as-bookings": ("FCS-Q07", "The same way: the signed amount, spread over the months. We were 40% out last year."),
}
# Modes added after the cohort-3 plan was frozen. They are planted on top of it by `add_late`, so every company keeps the
# modes and answers it already had: putting them in the least-planted-first order of `assign` would reshuffle all fifty.
LATE = {
    "outbound-without-consent-check": [
        ("MKT-Q12", "Whatever the list vendor says. We email the UK, Germany and Canada from the same sequence, and nobody records a basis or a date.",
         "A basis, date and source on every contact. Germany and Canada need consent, so cold lists there stay unsent until someone opts in."),
        ("SDR-Q12", "Nobody checks; the sequence takes the whole list. The bought list came with a line saying it was compliant, and that is all we have.",
         "The sequence tool blocks any contact without a basis for its country. Bought lists come with the vendor's consent records, and we sample them.")],
    "opt-outs-not-honoured": [
        ("MKT-Q13", "When someone gets round to exporting the list. The sales tool kept emailing people for three weeks after they unsubscribed.",
         "Within the hour: one suppression list that every tool reads before a send. The legal limit is ten business days; we keep well inside it.")],
    "bulk-sender-rules-unmet": [
        ("MKT-Q14", "Two domains send about twenty thousand a day. DMARC isn't set up on the second one, and the newsletter has no one-click unsubscribe.",
         "One bulk domain with SPF, DKIM and DMARC. Every marketing email carries one-click unsubscribe, and spam complaints stay under 0.1%.")],
    "partner-registration-rules-not-enforced": [
        ("DDK-Q12", "Nobody at booking. We paid a reseller margin last quarter on a registration that had expired two months before the close.",
         "Deal desk, at booking: approved, unexpired and first for that account, or no partner discount. Two were refused last quarter.")],
    "feature-requests-ranked-by-mentions": [
        ("SUP-Q11", "By votes in the portal. One customer filed forty tickets about dark mode, so that tops the roadmap list; nobody knows which accounts or how much ARR sit behind the others.",
         "Each request is linked to its CRM account, and the review sees how many accounts and how much ARR ask for each theme, counting a loud account once.")],
    "gated-or-shipped-features-logged-as-gaps": [
        ("SUP-Q11", "Everything goes in as a gap. Half the SSO requests came from Starter customers, and SSO is in Enterprise; audit export shipped in August and is still on the list.",
         "Before a request counts as a gap we check the customer's plan and the release notes. Requests for a feature on a higher plan go to the account manager.")],
}
LATE_SICK, LATE_WELL = 4, 2
ANSWERS.update({m: rows[0] for m, rows in LATE.items()})
BASE = [m for m in ANSWERS if m not in LATE]
CAUSES = [("forecast-without-category-rules", "forecast-bias"), ("manual-provisioning-after-close", "booked-deal-differs-from-contract"),
          ("context-lost-at-cs-handoff", "onboarding-without-success-criteria")]


@functools.lru_cache(None)
def questions():
    """{id: {stage, page, listens, asked_of, not_of}} as the wiki's area and connective pages state them."""
    out = {}
    slugs = lambda kind, text: re.findall(rf"{kind}/([a-z0-9-]+)\.md", text)  # noqa: E731
    for f in sorted([*WIKI.glob("areas/*.md"), *WIKI.glob("connective/*.md")]):
        text = f.read_text(encoding="utf-8")
        stage = STAGES[re.search(r"rel: part_of, to: /stages/([a-z-]+)\.md", text).group(1)]
        for m in re.finditer(r"(?ms)^- \*\*([A-Z]{3}-Q\d\d)\*\*(.*?)(?=^- \*\*[A-Z]{3}-Q\d\d|^#|\Z)", text):
            part = lambda name: (re.search(rf"(?s)- {name}:(.*?)(?=\n\s+- |\Z)", m.group(2)) or [None, ""])[1]  # noqa: E731,B023
            out[m.group(1)] = {"stage": stage, "page": f"{f.parent.name}/{f.name}", "listens": slugs("failure-modes", part("Listen for")),
                               "asked_of": slugs("segments", part("Ask if")), "not_of": slugs("segments", part("Skip if"))}
    return out


def axis(segment):
    return next(a for a, values in AXES.items() if segment in values)


def fits(q, segments):
    """Is the question in the plan for this profile? One whose axis is not known stays in."""
    q, known = questions()[q], {axis(s) for s in segments}
    if set(q["not_of"]) & set(segments):
        return False
    return not q["asked_of"] or bool(set(q["asked_of"]) & set(segments)) or any(axis(s) not in known for s in q["asked_of"])


def draw(slug, mode):
    return hashlib.sha256(f"{slug}/{mode}".encode()).hexdigest()


def assign(slug, segments, seen, shown, well, sick_n=10, well_n=9):
    """One company: the modes it has (least planted first, at least one per stage, one cause-and-effect pair) and the modes it only
    looks like having. `seen`, `shown` and `well` count what earlier companies got."""
    size = next((s for s in AXES["size"] if s in segments), "")
    sick, used = {}, set()

    def options(m):
        rows = [(ANSWERS[m][0], ANSWERS[m][1])] + ([ELSEWHERE[m]] if m in ELSEWHERE else [])
        rows = [r for r in rows if r[0] not in used and fits(r[0], segments)]
        return sorted(rows, key=lambda r: (shown[m, questions()[r[0]]["stage"]], rows.index(r)))

    def take(m, stage=None):
        rows = [r for r in options(m) if stage is None or questions()[r[0]]["stage"] == stage]
        if m in sick or not rows:
            return False
        sick[m] = rows[0]
        used.add(rows[0][0])
        return True

    order = lambda: sorted(BASE, key=lambda m: (len(seen[m]), size in seen[m], draw(slug, m)))  # noqa: E731
    for m in CAUSES[int(draw(slug, "pair")[:6], 16) % 3]:
        take(m)
    for stage in range(1, 7):
        if not any(questions()[r[0]]["stage"] == stage for r in sick.values()):
            any(take(m, stage) for m in order())
    # modes heard in two wiki stages but shown in only one so far come first
    def half(m):
        rows = [ANSWERS[m], ELSEWHERE[m]] if m in ELSEWHERE and seen[m] else []
        return not any(not shown[m, questions()[r[0]]["stage"]] and fits(r[0], segments) and r[0] not in used for r in rows)

    for m in sorted(order(), key=half):
        if len(sick) >= sick_n:
            break
        take(m)
    fine = {}
    for m in sorted(BASE, key=lambda m: (well[m], draw(slug + "/well", m))):
        q, _, good = ANSWERS[m]
        if len(fine) < well_n and m not in sick and q not in used and fits(q, segments):
            fine[m] = (q, good)
            used.add(q)
    for m, (q, _) in sick.items():
        seen[m].append(size)
        shown[m, questions()[q]["stage"]] += 1
    for m in fine:
        well[m] += 1
    return {"sick": sick, "well": fine}


@functools.lru_cache(None)
def cohort():
    """{slug: roster entry} of the third cohort, in roster order."""
    rows = json.loads((BENCH / "roster.json").read_text(encoding="utf-8"))["companies"]
    return {c["slug"]: c for c in rows if c.get("cohort") == 3 and c.get("wiki_segments")}


def add_late(plans):
    """Plant each LATE mode at LATE_SICK companies of different sizes and give LATE_WELL others its look-alike, on top of `plans`."""
    size = lambda slug: next((s for s in AXES["size"] if s in cohort()[slug]["wiki_segments"]), "")  # noqa: E731
    used = {slug: {q for q, _ in [*p["sick"].values(), *p["well"].values()]} for slug, p in plans.items()}
    load = Counter()
    for m, rows in LATE.items():
        def row(slug, k):
            free = [r for r in rows if r[0] not in used[slug] and fits(r[0], cohort()[slug]["wiki_segments"])]
            return sorted(free, key=lambda r: (k + rows.index(r)) % len(rows))[0] if free else None
        picked, sizes = [], set()
        for slug in sorted(plans, key=lambda s: (load[s], draw(s, m))):
            if len(picked) == LATE_SICK:
                break
            if row(slug, len(picked)) and (size(slug) not in sizes or len(sizes) >= 2):
                picked.append(slug)
                sizes.add(size(slug))
        for k, slug in enumerate(picked):
            q, bad, _ = row(slug, k)
            plans[slug]["sick"][m] = (q, bad)
            used[slug].add(q)
            load[slug] += 1
        fine = [s for s in sorted(plans, key=lambda s: draw(s + "/well", m)) if s not in picked and row(s, 0)][:LATE_WELL]
        for slug in fine:
            q, _, good = row(slug, 0)
            plans[slug]["well"][m] = (q, good)
            used[slug].add(q)
    return plans


@functools.lru_cache(None)
def cohort_plan():
    seen, shown, well = defaultdict(list), Counter(), Counter()
    return add_late({slug: assign(slug, c["wiki_segments"], seen, shown, well) for slug, c in cohort().items()})


def plan(slug, segments):
    if slug in cohort():
        return cohort_plan()[slug]
    return assign(slug, segments, defaultdict(list), Counter(), Counter())


# the 13 funnel areas, which are the ones with a maturity rubric
AREAS = {"marketing": "MKT", "sdr-bdr": "SDR", "sales": "SAL", "deal-desk": "DDK", "cpq-quoting": "CPQ", "procurement-security-review": "PSC",
         "closed-won-handoff": "CWH", "billing-collections": "BIL", "finance-revenue-recognition": "FIN", "onboarding-implementation": "ONB",
         "customer-success": "CSM", "customer-support": "SUP", "renewals-expansion": "REN"}
TEMPLATES = {f.stem: re.findall(r"rel: implements, to: /failure-modes/([a-z0-9-]+)\.md", f.read_text(encoding="utf-8"))
             for f in sorted((WIKI / "templates").glob("*.md"))}


def page(mode):
    """One failure mode as the wiki states it."""
    text = (WIKI / f"failure-modes/{mode}.md").read_text(encoding="utf-8")
    rel = lambda name, folder: re.findall(rf"rel: {name}, to: /{folder}/([a-z0-9-]+)\.md", text)  # noqa: E731
    text = re.sub(r"\[([^\]^]+)\]\([^)]*\)", r"\1", text)
    own = re.search(r"(?m)(?:^|(?<=[\s.*\]]))Owners?(?: and snag)?:(?:\*\*)?\s+(.+?)(?:[.;,:]|$)", text)
    return {"severity": re.search(r"x-revops-severity: (\w+)", text).group(1), "effort": re.search(r"x-revops-effort: (\w)", text).group(1),
            "causes": rel("causes", "failure-modes"), "proof": rel("fix_verified_by", "metrics"), "watch": rel("signalled_by", "metrics"),
            "homes": [f"areas/{x}" for x in rel("occurs_in", "areas")] + [f"connective/{x}" for x in rel("occurs_in", "connective")],
            "templates": [t for t, modes in TEMPLATES.items() if mode in modes],
            "owner": re.sub(r"\[\^[^\]]*\]", "", own.group(1)).strip() if own else None}


def covered():
    """{wiki page: finding types} of the audit runs: every failure mode, the pages a finding on it must cite, rubrics and segments."""
    out = defaultdict(set)
    for m in ANSWERS:
        p = page(m)
        out[f"failure-modes/{m}.md"] |= {"failure_mode_found", "healthy_answer_not_diagnosed", "severity_and_effort", "stage_scope"}
        for kind, rows in (("finding_area", p["homes"]), ("finding_template", [f"templates/{t}" for t in p["templates"]]),
                           ("watch_metric", [f"metrics/{x}" for x in p["watch"]]), ("proof_metric", [f"metrics/{x}" for x in p["proof"][:1]])):
            for x in rows:
                out[f"{x}.md"].add(kind)
    for a in AREAS:
        out[f"areas/{a}.md"] |= {"maturity_level", "maturity_rubric", "unscored_stays_unscored"}
    for c in cohort().values():
        for x in c["wiki_segments"]:
            out[f"segments/{x}.md"].add("segment_in_profile")
    return out
