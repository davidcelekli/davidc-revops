"""What run_audit.py needs to know about each failure mode beyond its wiki page. All of it is the pack's own choice [pack default]:

FIRST_PROOF   a share anyone can count today that moves when the fix is in place, and the records it is counted on
NEEDS_FIRST   outcome metrics with no agreed figure until a definition, step or field exists, and which fix sets it
WORKS_ON      fixes that write on a record another fix puts in place, and what to write on until then
PRACTICE      the questions that ask about the practice a failure mode denies: a clean answer to one contradicts the finding
LEVEL_CLAIMS  what a maturity level says about one practice, and the failure modes that touch the same practice
FIT           the fix in words for a firm that sells services or goods, where the wiki page writes for usage, data or API products

The tests check every quote against the generated kit, so a changed wiki page can't leave a stale rule behind.
Standard library only, Python 3.9+.
"""

import re

# failure mode: (the share, the records it is counted on). A share that should go down says so in FALLS.
FIRST_PROOF = {
    "account-hierarchy-missing": ("share linked to their parent company", "the accounts of the 50 largest customers"),
    "agent-workflows-without-an-owner": ("share with a named owner and a written rule for when a person reviews the output",
                                         "AI workflows that touch leads, deals or customers"),
    "ai-sdr-without-baseline": ("share whose record says who answered first (a person or the AI agent) and what came of it",
                                "leads created in the last 30 days"),
    "booked-deal-differs-from-contract": ("share where amount, products and dates match the signed paper", "deals won in the last 30 days"),
    "churn-not-classified": ("share with a reason, an avoidable or unavoidable mark and a short explanation", "customers lost in the last 90 days"),
    "comp-pays-wrong-behaviour": ("share paid on automatic renewals and other deals the seller didn't influence",
                                  "commission paid in the last full quarter"),
    "comp-change-without-required-steps": ("share where the steps the law asks for are recorded as done before the plan took effect",
                                           "countries and US states where sellers on the current plan work"),
    "conflicting-metric-definitions": ("share with one written formula and owner that every report uses",
                                       "metrics shown in the latest leadership dashboards and decks"),
    "contact-only-at-renewal": ("share with a customer conversation logged in the last 90 days", "active customers past their first 90 days"),
    "context-lost-at-cs-handoff": ("share whose handoff record holds the customer's goals, what was promised and the risks",
                                   "deals won in the last 30 days"),
    "custom-deal-without-feasibility-check": ("share with a written yes from engineering or delivery dated before the signature",
                                              "custom requests in deals won in the last 90 days"),
    "decks-built-by-hand": ("share taken straight from a standing dashboard", "numbers in the latest board and all-hands decks"),
    "early-discounting": ("share where a discount was offered before the negotiation stage", "open deals at proposal stage or later"),
    "fixed-coverage-rule": ("share whose target was worked out from their own past conversion", "teams and segments with a pipeline coverage target"),
    "forecast-bias": ("share shown beside that person's own past error", "forecast calls made in the last four weeks"),
    "forecast-call-on-stale-data": ("share updated in the two days before the forecast call and with no past close date",
                                    "open deals due to close this quarter"),
    "forecast-without-category-rules": ("share with a confirmed date, a named signer and no open blocker on the record", "deals in commit today"),
    "health-score-not-validated": ("share with a score stored before the renewal date", "customers whose renewal fell due in the last 90 days"),
    "icp-not-in-data": ("share with industry and size filled in from a named source", "accounts with an open deal"),
    "idle-owned-accounts": ("share with no activity in the last 90 days", "owned accounts"),
    "lost-deals-never-reopened": ("share with a revisit date or a do-not-revisit mark, and an owner", "deals lost in the last 90 days"),
    "manual-provisioning-after-close": ("share set up without anyone retyping details from a contract or an email", "deals won in the last 30 days"),
    "marketing-measured-on-lead-volume": ("share that count pipeline or revenue rather than leads", "marketing's written targets and bonus measures"),
    "no-recycle-path": ("share with a reason and a date to contact them again", "leads that said \"not now\" in the last 90 days"),
    "onboarding-without-success-criteria": ("share with a written plan, a success measure and a target date", "customers now in onboarding"),
    "opaque-routing-rules": ("share where the team can name the rule that assigned the lead", "a sample of 50 leads routed in the last 30 days"),
    "overdue-invoices-not-chased": ("share with a named person and a next step dated this week", "invoices more than 30 days overdue"),
    "owned-account-leads-misrouted": ("share that went to the account's owner first", "leads from customers and owned accounts in the last 30 days"),
    "plan-not-reforecast": ("share watched by a written trigger that says when the plan is re-forecast", "the assumptions in this year's plan"),
    "pipeline-credit-disputed": ("share with one source, set at creation and not changed since", "opportunities created in the last 30 days"),
    "outbound-without-consent-check": ("share with a consent basis the recipient's country accepts, recorded with its date",
                                       "contacts in sequences planned for next week"),
    "opt-outs-not-honoured": ("share sent no email after the legal deadline", "addresses that opted out in the last 90 days"),
    "bulk-sender-rules-unmet": ("share with SPF, DKIM and a DMARC policy published and aligned", "domains that send marketing email in bulk"),
    "partner-registration-rules-not-enforced": ("share backed by an approved registration active on the booking date",
                                                "won deals with partner credit or a partner discount in the last 90 days"),
    "feature-requests-ranked-by-mentions": ("share linked to a CRM account", "feature requests logged in the last 90 days"),
    "gated-or-shipped-features-logged-as-gaps": ("share whose feature no plan includes and no release shipped",
                                                 "the 20 most-requested features in the last 90 days"),
    "pricing-change-surprises-customers": ("share that got a dated notice before the invoice", "customers affected by the latest price change"),
    "product-launched-before-quoting-ready": ("share that can be quoted, contracted and billed today without typing a price by hand", "products on sale"),
    "quota-without-capacity": ("share no higher than what a fully ramped seller has sold in a past year", "quotas in force"),
    "quote-order-mismatch": ("share where quote, order and invoice agree on product, quantity and price", "invoices sent in the last 30 days"),
    "quotes-outside-the-crm": ("share with a quote created from the opportunity in the CRM", "open deals at proposal stage or later"),
    "redlines-on-every-deal": ("share signed on standard terms with no changes", "the smaller half, by value, of contracts signed in the last 90 days"),
    "renewal-not-created-at-close": ("share that already have a renewal record with an owner and the contract's end date",
                                     "deals won in the last 30 days that will come up for renewal"),
    "renewals-worked-late": ("share where renewal work has started", "contracts that end in the next 120 days"),
    "reviews-without-actions": ("share that ended in written actions, each with one owner, all closed by their due date",
                                "review meetings held in the last four weeks"),
    "revops-as-ticket-queue": ("share spent on planned projects rather than incoming requests", "the RevOps team's hours in the last four weeks"),
    "rpo-read-as-forecast": ("share with an expected date of delivery or use beside it", "the signed revenue counted in next year's forecast"),
    "sdr-handoff-without-criteria": ("share whose record says why the meeting counts as qualified", "meetings SDRs handed over in the last 30 days"),
    "security-review-found-late": ("share whose record says whether the buyer will run a security review", "open deals past qualification"),
    "segments-dont-predict-deals": ("share that fall within their segment's usual deal size and sales time", "deals closed in the last 12 months"),
    "self-serve-and-sales-split": ("share matched to an account in the CRM", "people who enquired, ordered or signed up online in the last 30 days"),
    "seller-activity-stages": ("share whose stage rests on something the buyer did or confirmed, noted on the record", "a sample of 50 open deals"),
    "side-terms-outside-deal-desk": ("share that finance saw before signature", "non-standard terms in contracts signed in the last 90 days"),
    "single-threaded-deals": ("share with the decision-maker and a second contact on the record", "open deals at proposal stage or later"),
    "sla-breaches-not-tracked": ("share with a start time, an answer time and the target on the record", "items handed between teams in the last 30 days"),
    "slow-untiered-lead-response": ("share answered the same working day", "demo and contact requests in the last 30 days"),
    "stage-and-status-mixed": ("share with a stage and a separate working status", "open leads"),
    "stale-pipeline": ("share with a close date in the past", "open deals"),
    "stale-playbooks-and-battlecards": ("share with a named owner and a review in the last 90 days", "playbook and battlecard pages in use"),
    "stale-scoring-model": ("share that had scored above the threshold before they became a deal", "deals won in the last 12 months"),
    "unassigned-leads": ("share with a named owner within one working day", "leads created in the last 30 days"),
    "unbalanced-territories": ("share whose number of good-fit accounts is within 20% of the average", "territories"),
    "unbilled-usage": ("share where the billed quantity and rate match the delivery or usage record and the contract", "invoice lines for usage or extra work last month"),
    "unclear-discount-authority": ("share with the approver recorded on the quote", "discounted quotes sent in the last 30 days"),
    "unclear-expansion-ownership": ("share with one named owner for repeat business and one for added business", "active customers"),
    "undefined-lifecycle-stages": ("share that sales and marketing put in the same stage when asked separately", "a sample of 50 leads from the last 30 days"),
    "undefined-win-rate": ("share that use the one written definition", "reports and dashboards that show a win rate"),
    "undocumented-crm-fields": ("share with a written meaning, allowed values and an owner", "CRM fields in use on accounts, contacts and deals"),
    "unenforced-stage-requirements": ("share with every field their stage requires filled in", "open deals"),
    "uneven-lead-distribution": ("share given to someone who was away that day", "leads shared out by rotation in the last 30 days"),
    "unplanned-ramp-and-attrition": ("share entered with a start date, a ramp-up period and an expected leaver rate", "positions in the capacity plan"),
    "unreliable-loss-reasons": ("share with a specific cause (not blank or Other) and a note", "deals and customers lost in the last 90 days"),
    "untested-automation-changes": ("share tested outside the live system, signed off and written down", "automation changes made in the last 30 days"),
    "untiered-support-load": ("share answered within one working day", "tickets from the 20 highest-paying customers in the last 30 days"),
    "usage-forecast-as-bookings": ("share dated by when it will be delivered or used, not by when it was signed", "revenue in the current forecast"),
    "53-week-year-compared-as-52": ("share that state the number of weeks in each period compared", "growth figures in the last board or management report"),
    "ai-follows-instructions-in-customer-text": ("share where a planted instruction in the text changed nothing", "AI steps that read customer emails, calls or documents, tested this month"),
    "commitments-and-notice-dates-untracked": ("share with notice deadline, renewal terms and any minimum commitment entered in the CRM", "contracts that end in the next 180 days"),
    "contract-terms-answered-without-clause-evidence": ("share that name the document, section and page they rest on", "answers about contract terms given in the last 30 days"),
    "tiered-and-volume-pricing-confused": ("share where the quote tool and billing give the same total on each side of every bracket boundary", "products priced in brackets"),
}
FALLS = {"comp-pays-wrong-behaviour", "early-discounting", "idle-owned-accounts", "stale-pipeline", "uneven-lead-distribution"}

# outcome metric: (failure modes whose fix sets what it needs, what it needs, which step of that fix sets it: 0 is the first)
NEEDS_FIRST = {
    "capacity-coverage": (("unplanned-ramp-and-attrition",), "a ramp-up period and a leaver rate in the plan", 1),
    "commit-slip-rate": (("forecast-without-category-rules",), "one written rule for commit", 0),
    "competitive-win-rate": (("undefined-win-rate",), "one written definition of win rate", 0),
    "crm-update-cutoff-compliance": (("forecast-call-on-stale-data",), "a weekly cutoff for updates", 0),
    "deal-profile-by-segment": (("icp-not-in-data",), "the customer-fit fields on each account", 1),
    "forecast-category-conversion": (("forecast-without-category-rules",), "one written rule for commit", 0),
    "first-response-time": (("untiered-support-load",), "support tiers with a target each", 0),
    "forecast-accuracy": (("forecast-without-category-rules",), "one written rule for commit", 0),
    "health-score-churn-lift": (("health-score-not-validated",), "a stored score for each account", 1),
    "lead-disposition-coverage": (("stage-and-status-mixed",), "a working status kept apart from the stage", 0),
    "lead-stage-conversion-rate": (("undefined-lifecycle-stages", "stage-and-status-mixed"), "lead stages everyone counts the same way", 1),
    "mql-acceptance-rate": (("undefined-lifecycle-stages",), "one written definition of a qualified lead", 0),
    "non-standard-deal-share": (("side-terms-outside-deal-desk",), "every non-standard term logged at the deal desk", 0),
    "onboarding-duration": (("onboarding-without-success-criteria",), "a first-value milestone that says when onboarding is done", 2),
    "opportunity-stage-conversion": (("seller-activity-stages",), "stages with written entry and exit rules", 1),
    "opportunity-win-rate": (("undefined-win-rate",), "one written definition of win rate", 0),
    "pipeline-per-sdr": (("sdr-handoff-without-criteria",), "a recorded yes or no from the account executive on each handed-over meeting", 1),
    "pqa-to-opportunity-rate": (("self-serve-and-sales-split",), "a written rule for which online accounts go to sales", 1),
    "recycled-lead-reactivation-rate": (("no-recycle-path",), "a nurture status with a reason and a return date", 0),
    "renewal-opportunity-lead-time": (("renewal-not-created-at-close",), "a renewal record for every contract, which takes a one-time load for contracts already signed, since the fix only covers new deals", 0),
    "sla-compliance-rate": (("sla-breaches-not-tracked",), "a recorded start time and answer time for each handed-over item", 0),
    "sourced-pipeline-share": (("pipeline-credit-disputed",), "one source per opportunity that can't be overwritten", 0),
    "territory-potential-balance": (("unbalanced-territories",), "an agreed estimate of each territory's potential", 0),
    "tickets-per-account-by-tier": (("untiered-support-load",), "support tiers", 0),
    "time-to-value": (("onboarding-without-success-criteria",), "a first-value milestone", 2),
}

# failure mode: (the fix that puts in place what this one works on, what that is, what to use until then)
WORKS_ON = {
    "manual-provisioning-after-close": ("quotes-outside-the-crm", "quotes in the CRM", "capture the same details in fields on the opportunity"),
    "unclear-discount-authority": ("quotes-outside-the-crm", "quotes in the CRM", "record each approval on the opportunity"),
    "quote-order-mismatch": ("quotes-outside-the-crm", "quotes in the CRM", "compare the order with the signed paper"),
    "booked-deal-differs-from-contract": ("quotes-outside-the-crm", "quotes in the CRM", "compare each won deal with the signed paper"),
}

PRACTICE = {
    "account-hierarchy-missing": "DMO-Q02 DMO-Q03", "agent-workflows-without-an-owner": "RTD-Q07 SYS-Q12", "ai-sdr-without-baseline": "SDR-Q10",
    "booked-deal-differs-from-contract": "CWH-Q02 CPQ-Q09 FIN-Q08", "churn-not-classified": "REN-Q10 RPT-Q11", "comp-pays-wrong-behaviour": "PLN-Q07",
    "conflicting-metric-definitions": "RPT-Q03 FIN-Q01 DMO-Q06 CAD-Q09", "contact-only-at-renewal": "CSM-Q03 REN-Q02",
    "context-lost-at-cs-handoff": "ONB-Q01 CWH-Q10 HND-Q02", "custom-deal-without-feasibility-check": "DDK-Q09 DDK-Q10",
    "decks-built-by-hand": "RPT-Q06 CAD-Q08", "early-discounting": "SAL-Q03", "fixed-coverage-rule": "PIP-Q05", "forecast-bias": "FCS-Q04",
    "forecast-call-on-stale-data": "CAD-Q02 CAD-Q03", "forecast-without-category-rules": "FCS-Q01 FCS-Q02", "health-score-not-validated": "CSM-Q01 CSM-Q02",
    "icp-not-in-data": "ICP-Q01", "lost-deals-never-reopened": "PIP-Q18 PIP-Q19", "plan-not-reforecast": "PLN-Q16 PLN-Q17",
    "comp-change-without-required-steps": "PLN-Q18", "idle-owned-accounts": "ICP-Q05 HND-Q05", "manual-provisioning-after-close": "CWH-Q04 CWH-Q05 SYS-Q02",
    "marketing-measured-on-lead-volume": "MKT-Q01 MKT-Q03", "no-recycle-path": "LLC-Q07 SDR-Q06", "onboarding-without-success-criteria": "ONB-Q04 ONB-Q06",
    "opaque-routing-rules": "LLC-Q11", "overdue-invoices-not-chased": "BIL-Q08", "owned-account-leads-misrouted": "LLC-Q06 LLC-Q12",
    "pipeline-credit-disputed": "MKT-Q05 MKT-Q06", "outbound-without-consent-check": "SDR-Q12 MKT-Q12", "opt-outs-not-honoured": "MKT-Q13",
    "bulk-sender-rules-unmet": "MKT-Q14", "partner-registration-rules-not-enforced": "DDK-Q12", "feature-requests-ranked-by-mentions": "SUP-Q11",
    "gated-or-shipped-features-logged-as-gaps": "SUP-Q11", "pricing-change-surprises-customers": "BIL-Q06", "product-launched-before-quoting-ready": "CPQ-Q07 CPQ-Q08",
    "quota-without-capacity": "PLN-Q01 ICP-Q11", "quote-order-mismatch": "CPQ-Q09 CWH-Q02", "quotes-outside-the-crm": "CPQ-Q01",
    "redlines-on-every-deal": "PSC-Q06", "renewal-not-created-at-close": "REN-Q05", "renewals-worked-late": "REN-Q01 CSM-Q11",
    "reviews-without-actions": "CAD-Q01 CAD-Q04", "revops-as-ticket-queue": "RTD-Q01", "rpo-read-as-forecast": "FIN-Q06",
    "sdr-handoff-without-criteria": "SDR-Q02 SDR-Q03", "security-review-found-late": "PSC-Q03", "segments-dont-predict-deals": "ICP-Q02",
    "self-serve-and-sales-split": "LLC-Q18 SAL-Q08", "seller-activity-stages": "PIP-Q01", "side-terms-outside-deal-desk": "DDK-Q04 FIN-Q02 CWH-Q03",
    "single-threaded-deals": "SAL-Q01", "sla-breaches-not-tracked": "HND-Q08 HND-Q09 RPT-Q12", "slow-untiered-lead-response": "HND-Q11 MKT-Q10 LLC-Q05 SDR-Q01",
    "stage-and-status-mixed": "LLC-Q04", "stale-pipeline": "SAL-Q04 PIP-Q04", "stale-playbooks-and-battlecards": "ENB-Q02", "stale-scoring-model": "LLC-Q03",
    "unassigned-leads": "LLC-Q13", "unbalanced-territories": "ICP-Q04", "unbilled-usage": "BIL-Q03 CWH-Q07", "unclear-discount-authority": "DDK-Q01",
    "unclear-expansion-ownership": "REN-Q03 CSM-Q08", "undefined-lifecycle-stages": "LLC-Q01", "undefined-win-rate": "PIP-Q06",
    "undocumented-crm-fields": "DMO-Q08", "unenforced-stage-requirements": "PIP-Q03 SYS-Q07", "uneven-lead-distribution": "LLC-Q14",
    "unplanned-ramp-and-attrition": "PLN-Q02 PLN-Q04", "unreliable-loss-reasons": "PIP-Q07", "untested-automation-changes": "SYS-Q04 DMO-Q11 RTD-Q06",
    "untiered-support-load": "SUP-Q02", "usage-forecast-as-bookings": "FCS-Q07 FIN-Q05 REN-Q11",
    "53-week-year-compared-as-52": "RPT-Q13", "ai-follows-instructions-in-customer-text": "SYS-Q08",
    "commitments-and-notice-dates-untracked": "BIL-Q04", "contract-terms-answered-without-clause-evidence": "CWH-Q02",
    "tiered-and-volume-pricing-confused": "CPQ-Q11",
}
PRACTICE = {k: tuple(v.split()) for k, v in PRACTICE.items()}

# (area code, level, words of the level, kind, failure modes, only when the answer matches, only when heard in these questions)
#   "has"    the level says the practice is in place: a finding that denies it clashes, at this level and every level above
#   "lacks"  the level says the practice is missing: a clean answer about it clashes, at this level and every level below
#   "nothing" the level says there is nothing at all: a finding that describes a poor version of it clashes, at this level only
HAS, LACKS, NOTHING = "has", "lacks", "nothing"
_BY_HAND = r"by hand|when someone remembers|in the last|weeks before"
LEVEL_CLAIMS = [
    ("BIL", 2, "Billing schedules are generated from the booked deal", HAS, "quote-order-mismatch booked-deal-differs-from-contract", None, "BIL-Q01 CWH-Q08"),
    ("BIL", 2, "An ageing report and DSO are reviewed monthly", HAS, "overdue-invoices-not-chased", None, None),
    ("BIL", 3, "Usage flows from metering to invoices at contract rates, reconciled monthly", HAS, "unbilled-usage", None, None),
    ("BIL", 3, "Price changes have dated notices and migration rules", HAS, "pricing-change-surprises-customers", None, None),
    ("BIL", 1, "Overdue invoices are chased when someone notices", LACKS, "overdue-invoices-not-chased", None, None),
    ("BIL", 1, "Usage is billed from spreadsheets", LACKS, "unbilled-usage", None, None),
    ("CWH", 2, "Order management checks deals against the paper", HAS, "booked-deal-differs-from-contract", None, None),
    ("CWH", 3, "Quotes sync to the opportunity", HAS, "quotes-outside-the-crm", None, None),
    ("CWH", 3, "standard products provision automatically", HAS, "manual-provisioning-after-close", None, None),
    ("CWH", 1, "A person reads each contract to set up billing and provisioning by hand", LACKS, "manual-provisioning-after-close", None, None),
    ("CPQ", 2, "Quotes are created from the opportunity", HAS, "quotes-outside-the-crm", None, None),
    ("CPQ", 2, "approvals are recorded on the quote", HAS, "unclear-discount-authority", r"chat|verbal|email|depends who", None),
    ("CPQ", 3, "billing, delivery and provisioning parameters flow downstream without retyping", HAS, "manual-provisioning-after-close", None, None),
    ("CPQ", 3, "the four integrity counts are reviewed weekly", HAS, "quote-order-mismatch", None, None),
    ("CPQ", 3, "launches use a checklist", HAS, "product-launched-before-quoting-ready", None, None),
    ("CPQ", 0, "won deals have no quote in the CRM", LACKS, "quotes-outside-the-crm", None, None),
    ("CPQ", 1, "quotes aren't linked to opportunities", LACKS, "quotes-outside-the-crm", None, None),
    ("CSM", 2, "Tiers with a target cadence", HAS, "contact-only-at-renewal", None, None),
    ("CSM", 2, "A formula health score on the account record", HAS, "health-score-not-validated", r"\bgut\b|\bfeel|by hand|opinion", None),
    ("CSM", 3, "Expansion and renewal lanes are written down", HAS, "unclear-expansion-ownership", None, None),
    ("CSM", 3, "Renewal planning starts about four months out", HAS, "renewals-worked-late", None, None),
    ("CSM", 4, "the score is calibrated against actual churn at least yearly", HAS, "health-score-not-validated", None, None),
    ("CSM", 0, "No tiers, no health score", LACKS, "health-score-not-validated contact-only-at-renewal", None, None),
    ("CSM", 0, "no health score", NOTHING, "health-score-not-validated", None, None),
    ("CSM", 1, "A health colour is set by hand", LACKS, "health-score-not-validated", None, None),
    ("CSM", 1, "cadence is up to each one", LACKS, "contact-only-at-renewal", None, None),
    ("SUP", 2, "Each plan has a response target", HAS, "untiered-support-load", None, None),
    ("SUP", 0, "Tickets arrive in personal email or chat", NOTHING, "untiered-support-load", r"\bqueue\b|help ?desk", None),
    ("SUP", 1, "there is one queue for everyone", LACKS, "untiered-support-load", r"^(?!.*\b(?:one|same|single) queue\b)", None),
    ("DDK", 2, "a written matrix and standard exist", HAS, "unclear-discount-authority", None, None),
    ("DDK", 3, "custom and roadmap requests have their own approvers", HAS, "custom-deal-without-feasibility-check", None, None),
    ("DDK", 3, "finance sees all non-standard terms before signature", HAS, "side-terms-outside-deal-desk", None, None),
    ("DDK", 4, "service level and accuracy are reported", HAS, "sla-breaches-not-tracked", None, None),
    ("DDK", 0, "no written discount policy", LACKS, "unclear-discount-authority", None, None),
    ("DDK", 1, "approvals happen in chat with no record on the quote", LACKS, "unclear-discount-authority", None, None),
    ("FIN", 1, "Written definitions exist", HAS, "conflicting-metric-definitions", r"\bnot written|\bno (?:written|definition)|nothing (?:is )?written", None),
    ("FIN", 2, "Finance sees every non-standard term before signature through the deal desk", HAS, "side-terms-outside-deal-desk", None, None),
    ("FIN", 2, "Commission data reaches finance per deal", HAS, "comp-pays-wrong-behaviour", None, "FIN-Q07"),
    ("FIN", 3, "Revenue forecast in committed, expected and variable streams", HAS, "usage-forecast-as-bookings", None, None),
    ("FIN", 3, "RPO reported with its exclusions", HAS, "rpo-read-as-forecast", None, None),
    ("FIN", 0, "ARR, bookings and revenue are used interchangeably", LACKS, "conflicting-metric-definitions", None, None),
    ("FIN", 0, "Finance reads contracts after the fact to find terms", LACKS, "side-terms-outside-deal-desk", None, None),
    ("FIN", 1, "sales and finance report different figures", LACKS, "conflicting-metric-definitions", None, None),
    ("FIN", 1, "Usage revenue is forecast like bookings", LACKS, "usage-forecast-as-bookings", None, None),
    ("MKT", 2, "written stage definitions", HAS, "undefined-lifecycle-stages", None, None),
    ("MKT", 3, "marketing is targeted on pipeline, not leads", HAS, "marketing-measured-on-lead-volume", None, None),
    ("MKT", 3, "the source field is enforced on import", HAS, "pipeline-credit-disputed", None, None),
    ("MKT", 4, "scoring is recalibrated against closed-won deals", HAS, "stale-scoring-model", None, None),
    ("MKT", 4, "product signals and marketing leads meet in one account model", HAS, "self-serve-and-sales-split", None, None),
    ("MKT", 0, "no lead stages or source fields", LACKS, "undefined-lifecycle-stages pipeline-credit-disputed", None, None),
    ("MKT", 1, "marketing and sales define them differently", LACKS, "undefined-lifecycle-stages", None, None),
    ("MKT", 1, "the lead source is free text", LACKS, "pipeline-credit-disputed", None, None),
    ("MKT", 1, "MQLs are counted and targeted", LACKS, "marketing-measured-on-lead-volume", None, None),
    ("ONB", 2, "A handoff template exists and is mostly filled in", HAS, "context-lost-at-cs-handoff", None, None),
    ("ONB", 2, "some accounts have success plans", HAS, "onboarding-without-success-criteria", r"\bno (?:written )?plan|\bnone\b", None),
    ("ONB", 3, "Every account has a success plan with a baseline and dated target", HAS, "onboarding-without-success-criteria", None, None),
    ("ONB", 0, "The seller emails the CSM, or nobody", LACKS, "context-lost-at-cs-handoff", None, None),
    ("ONB", 0, "No defined onboarding", LACKS, "onboarding-without-success-criteria", None, None),
    ("ONB", 1, "the handoff is a call or chat message", LACKS, "context-lost-at-cs-handoff", None, None),
    ("ONB", 1, "No success plan, no first-value definition", LACKS, "onboarding-without-success-criteria", None, None),
    ("PSC", 2, "paper is fixed by segment, with written size floors for redlines and customer paper", HAS, "redlines-on-every-deal", None, None),
    ("PSC", 2, "Qualification asks about security review and DPA", HAS, "security-review-found-late", None, None),
    ("PSC", 0, "No standard paper or DPA", LACKS, "redlines-on-every-deal", None, None),
    ("PSC", 1, "Reviews are found when the buyer sends them", LACKS, "security-review-found-late", None, None),
    ("REN", 2, "Renewal opportunities are created at close for new business", HAS, "renewal-not-created-at-close", None, None),
    ("REN", 2, "A written start point exists", HAS, "renewals-worked-late", None, None),
    ("REN", 2, "Lost renewals carry a churn reason", HAS, "churn-not-classified", None, None),
    ("REN", 2, "Lost renewals carry a churn reason", HAS, "unreliable-loss-reasons", None, "REN-Q07 RPT-Q11"),
    ("REN", 3, "Owners for renewal, expansion and net-new are written down", HAS, "unclear-expansion-ownership", None, None),
    ("REN", 4, "health scores and save plays are checked against actual churn", HAS, "health-score-not-validated", None, None),
    ("REN", 0, "No renewal opportunities", NOTHING, "renewal-not-created-at-close renewals-worked-late", _BY_HAND, "REN-Q05 PIP-Q13 DMO-Q04"),
    ("REN", 0, "No renewal opportunities", LACKS, "renewal-not-created-at-close", None, None),
    ("REN", 0, "Renewals are found when the invoice is due or the customer cancels", LACKS, "renewals-worked-late", None, None),
    ("REN", 1, "Renewal opportunities are created by hand, often in the last months", LACKS, "renewal-not-created-at-close renewals-worked-late", None, None),
    ("REN", 1, "Ownership is informal", LACKS, "unclear-expansion-ownership", None, None),
    ("REN", 1, "Lost renewals have no reason", LACKS, "churn-not-classified", None, None),
    ("SAL", 2, "stage exit criteria", HAS, "seller-activity-stages", None, None),
    ("SAL", 3, "the CRM requires buyer contacts, trigger event and technical sign-off before late stages", HAS,
     "single-threaded-deals unenforced-stage-requirements", None, None),
    ("SAL", 3, "discount fields locked before negotiation", HAS, "early-discounting", None, None),
    ("SAL", 3, "close-date pushes counted and reviewed weekly", HAS, "stale-pipeline", None, None),
    ("SAL", 4, "win rate, cycle, deal size and velocity reported by source, segment and seller", HAS, "undefined-win-rate", None, None),
    ("SAL", 4, "the playbook, roles and pay are changed from that evidence each quarter", HAS, "stale-playbooks-and-battlecards comp-pays-wrong-behaviour", None, None),
    ("SAL", 0, "no written stages or qualification", LACKS, "seller-activity-stages unenforced-stage-requirements", None, None),
    ("SAL", 1, "reps move deals on activity", LACKS, "seller-activity-stages", None, None),
    ("SAL", 1, "one contact per deal is common", LACKS, "single-threaded-deals", None, None),
    ("SAL", 1, "discount offered whenever asked", LACKS, "early-discounting", None, None),
    ("SDR", 2, "written qualification criteria", HAS, "sdr-handoff-without-criteria", None, None),
    ("SDR", 2, "tiered response targets", HAS, "slow-untiered-lead-response", None, None),
    ("SDR", 3, "ramp and attrition are in the capacity plan", HAS, "unplanned-ramp-and-attrition", None, None),
    ("SDR", 4, "is reviewed by a named person", HAS, "agent-workflows-without-an-owner", None, None),
    ("SDR", 4, "any AI agent went live after a shadow period against a human baseline", HAS, "ai-sdr-without-baseline", None, None),
    ("SDR", 0, "no SDR function", NOTHING, "sdr-handoff-without-criteria unplanned-ramp-and-attrition", None, "SDR-Q02 SDR-Q03 SDR-Q04 SDR-Q07 SDR-Q08"),
    ("SDR", 1, "meetings are handed over with no written criteria", LACKS, "sdr-handoff-without-criteria", None, None),
]
LEVEL_CLAIMS = [(a, n, w, k, tuple(f.split()), re.compile(r, re.I) if r else None, tuple(q.split()) if q else ()) for a, n, w, k, f, r, q in LEVEL_CLAIMS]

# The fix for firms the wiki page doesn't write for. `only` lists the segments the page's own words fit; None keeps the page's step.
# [pack default], reasoned from the wiki's segment pages: staffed backlog, completed work and acceptance for services; order lines,
# delivery and sell-through for goods. A firm that sells services or goods never gets the page's own words for software.
_METERED = ("usage-based", "hybrid-pricing")
_ENQUIRE = ("Match people who enquire or book online to accounts in the CRM, by company email address or by asking for the company name.",
            "Write down which online activity sends an account to sales, for example a second enquiry or a request for a quote. "
            "Send whole accounts, not single contacts, and test the rule on past customers.",
            "Write who owns an account once it reaches that point. Treat an enquiry from an existing customer as added business for that customer's owner.")
_ONLINE = ("Match people who enquire, order or sign up online to accounts in the CRM, by company email address or by asking for the company name.",
           "Write down which online activity sends an account to sales, for example a second order, a large basket or a request for a quote. "
           "Send whole accounts, not single contacts, and test the rule on past customers.",
           "Write who owns an account once it reaches that point. Treat an enquiry from an existing customer as added business for that customer's owner.")
FIT = {
    "manual-provisioning-after-close": {
        "only": ("data-product", "api-product"),
        "services": ("Capture what the delivery team needs on the quote, not after close: scope, deliverables, start date, people and skills needed, "
                     "and the customer's contact.",
                     "Keep one list of services, each tied to a standard delivery plan.",
                     "When the booking check passes, open the project and its billing plan from the quote, so nobody types it again."),
        "goods": ("Capture what the warehouse or partner needs on the quote, not after close: item codes, quantities, delivery address and date, and who ships.",
                  "Keep one product list, with every item on sale tied to a stock code.",
                  "When the booking check passes, create the delivery order and the invoice from the quote, so nobody types them again."),
        "other": ("Capture what set-up needs on the quote, not after close: product and plan, quantity or committed amount, start date, "
                  "administrator contact and any special set-up.",
                  None,
                  "Pass these details automatically from the CRM to the product and to billing when the booking check passes.")},
    "rpo-read-as-forecast": {
        "only": _METERED,
        "services": ("Forecast revenue in three parts, each as a range: signed work already staffed and dated, signed work with no start date yet, and work "
                     "still being sold.",
                     "Show signed work not yet delivered as the starting point next to that forecast, and say what it leaves out, such as later changes in scope.",
                     "Base the delivery forecast on hours or milestones completed in past projects, and revise it each quarter."),
        "goods": ("Forecast revenue in three parts, each as a range: open orders with a delivery date, open orders without one, and repeat orders expected "
                  "from past buying.",
                  "Show open orders as the starting point next to that forecast, and say what they leave out, such as returns and cancelled orders.",
                  "Base repeat orders on what customers or partners bought in past periods, and revise it each quarter."),
        "other": ("Forecast revenue in three parts, each as a range: contracted fees for the period, renewals and added business expected, and new customers.",
                  "Show contracted fees not yet recognised as the starting point next to that forecast, and say what they leave out.",
                  "Base renewals and added business on what past customers did, and revise it each quarter.")},
    "usage-forecast-as-bookings": {
        "only": _METERED,
        "services": ("Forecast revenue by when the work is delivered, not by when it is signed, in three parts: signed and staffed, signed with no start date, "
                     "and still being sold.",
                     "Base it on hours or milestones completed in past projects, and revise it each quarter.",
                     "Keep signed value and delivered value in two columns with fixed definitions, so one is never read as the other."),
        "goods": ("Forecast revenue by when goods are delivered, not by when the order is signed, in three parts: orders with a delivery date, orders without "
                  "one, and expected repeat orders.",
                  "Base repeat orders on what customers or partners bought in past periods, and revise it each quarter.",
                  "Keep ordered value and delivered value in two columns with fixed definitions, so one is never read as the other."),
        "other": ("Spread each contract over the months it covers instead of counting it in the month it was signed, and forecast three parts: contracted "
                  "fees, expected renewals and added business, and new customers.",
                  "Base renewals and added business on what past customers did, and revise it each quarter.",
                  "Keep signed value and recognised revenue in two columns with fixed definitions, so one is never read as the other.")},
    "unbilled-usage": {
        "only": _METERED + ("api-product",),
        "services": ("Load the agreed scope, the rates and the rule for extra work into billing when the project is set up, from the booked deal.",
                     "Bill extra work every month from approved time or delivery records.",
                     "Compare delivered work with invoice lines every month and report the gap."),
        "goods": ("Load the agreed quantities, prices and the rule for extra units into billing when the order is booked.",
                  "Bill extra units every month from delivery records.",
                  "Compare delivered quantities with invoice lines every month and report the gap."),
        "other": ("Load the agreed volume, the rates and the rule for anything above it into billing when the customer is set up, from the booked deal.",
                  "Bill what goes above the agreed volume every month, from the system's own records.",
                  "Compare recorded volume with invoice lines every month and report the gap.")},
    "self-serve-and-sales-split": {"only": (), "services": _ENQUIRE, "goods": _ONLINE, "other": (None, None, None)},
    "onboarding-without-success-criteria": {
        "only": (),
        "services": (None, None, "Define first value for each service as a recorded event, for example the first deliverable the customer accepts. Prefer a "
                                 "result the customer cares about to a task your team finished."),
        "goods": (None, None, "Define first value for each product line as a recorded event, for example the first complete delivery in use or on sale. Prefer a "
                              "result the customer cares about to a task your team finished."),
        "other": (None, None, None)},
    "renewals-worked-late": {
        "only": (),
        "services": (None, None, "Start the next contract at a set point in the current one, for example 90 days before it ends, with a call on results, scope and price."),
        "goods": (None, None, "Start the next order or contract at a set point, for example 90 days before the current one ends, with a call on volumes, range and price."),
        "other": (None, None, None)},
    "contact-only-at-renewal": {
        "only": (),
        "services": (None, None, "Add risk triggers. A late milestone, an unpaid invoice or a change of contact starts an extra check-in."),
        "goods": (None, None, "Add risk triggers. A falling order volume, a return or a late payment starts an extra check-in."),
        "other": (None, None, None)},
    "health-score-not-validated": {
        "only": (),
        "services": (None, None, "Test against outcomes. Compare the score bands with which customers really renewed or left, and with one simple rule such as "
                                 "\"a milestone is late\"."),
        "goods": (None, None, "Test against outcomes. Compare the score bands with which customers really ordered again or left, and with one simple rule such as "
                              "\"orders are falling\"."),
        "other": (None, None, None)},
    "segments-dont-predict-deals": {
        "only": (),
        "services": ("Test candidate measures against won deals: revenue, number of sites or cases, or the size of the budget for this kind of work.", None, None),
        "goods": ("Test candidate measures against won deals: revenue, number of sites or outlets, or yearly order volume.", None, None),
        "other": (None, None, None)},
    "comp-pays-wrong-behaviour": {
        "only": (),
        "services": ("Pay for the stages where sellers change the outcome, such as winning new work and added scope, not only for large contracts.",
                     "Credit renewals on the increase only, and pay nothing on automatic renewals and price rises already in the contract.",
                     "Credit orders that came in without a seller only where the seller played a part, within a set time, and check a sample."),
        "goods": ("Pay for the stages where sellers change the outcome, such as first orders and new product lines, not only for large orders.",
                  "Credit repeat orders on the increase only, and pay nothing on automatic reorders and price rises already agreed.",
                  "Credit online and partner orders only where the seller played a part, within a set time, and check a sample."),
        "other": (None, None, None)},
    "pricing-change-surprises-customers": {
        "only": (),
        "services": (None, None, "When the way you charge changes, for example from hours to a fixed fee, give existing customers a set time to choose the old or the new way."),
        "goods": (None, None, "When the way you charge changes, for example a new pack size or minimum order, give existing customers a set time to choose the old or the new way."),
        "other": (None, None, None)},
    "account-hierarchy-missing": {
        "only": (),
        "services": (None, None, "Write the segment and roll-up rules, for example: the top company's size sets the segment, its subsidiaries inherit segment and "
                                 "territory, and exceptions are written down. Show sales, open deals and support cases at the top company, counted once. "
                                 "Make the change when you next set territories and quotas."),
        "goods": (None, None, "Write the segment and roll-up rules, for example: the top company's size sets the segment, its branches inherit segment and "
                              "territory, and exceptions are written down. Show orders, open deals and support cases at the top company, counted once. "
                              "Make the change when you next set territories and quotas."),
        "other": (None, None, None)},
    "unclear-expansion-ownership": {
        "only": (),
        "services": (None, "Pay for the lane: the person who owns renewals or added business is the one whose pay depends on it.", None),
        "goods": (None, "Pay for the lane: the person who owns repeat orders or added product lines is the one whose pay depends on it.", None),
        "other": (None, None, None)},
}
# A firm that sells goods or services and also charges for use or by subscription (or the other way round) forecasts both.
_RECURRING = {"usage-based", "hybrid-pricing", "seat-subscription", "vertical-saas", "horizontal-saas"}
_BOTH = {"recurring": "Forecast subscription fees and charges that vary with use apart from these: the fees over the months they cover, the "
                      "charges from what customers used in past periods.",
         "goods": "Forecast goods apart from these, by delivery date: dated orders, undated orders and expected repeat orders.",
         "services": "Forecast staffed work apart from these, by when it is delivered."}
BOTH_IN = {"rpo-read-as-forecast", "usage-forecast-as-bookings"}


# failure mode: (step, segments, an example that fits a product paid by use better than the wiki's own)
PAID_BY_USE = ("onboarding-without-success-criteria", 2, {"usage-based", "api-product"},
               "For a product paid by use, that is for example the first live use in the customer's own product, not a share of licences.")


def second_stream(failure, slugs):
    """A sentence for the firm's other kind of revenue, where the fix is worded for one kind only."""
    if failure not in BOTH_IN:
        return None
    if firm_kind(slugs) != "other":
        return _BOTH["recurring"] if _RECURRING & slugs else None
    return _BOTH["goods"] if "physical-product" in slugs else _BOTH["services"] if {"professional-services", "services-heavy"} & slugs else None


PRODUCT = {"software-platform", "api-product", "data-product"}
FIRM = {"services": "a firm that sells services", "goods": "a firm that sells goods"}


def firm_kind(slugs):
    """services, goods or other, from the profile's segments. A firm that also sells software keeps the software wording."""
    if PRODUCT & slugs:
        return "other"
    if "physical-product" in slugs:
        return "goods"
    return "services" if {"professional-services", "services-heavy"} & slugs else "other"


def fitted(failure, slugs):
    """The steps in words that fit this company: a tuple with None where the wiki's own step fits, or None when all of it does."""
    f = FIT.get(failure)
    kind = firm_kind(slugs)
    if not f or (kind == "other" and (not slugs or set(f["only"]) & slugs)):
        return None
    steps = f[kind]
    return steps if any(steps) else None


# Examples of the unit revenue is counted in, for a profile that doesn't say; and what to count apart for the way the firm sells.
UNITS = (("marketplace", ("gross sales through the marketplace", "fees earned")), ("physical-product", ("order value", "units sold")),
         ("professional-services", ("fees billed", "value of signed work")), ("services-heavy", ("fees billed", "value of signed work")),
         ("transactional", ("order value",)), ("usage-based", ("usage revenue", "committed spend")), ("hybrid-pricing", ("ARR", "usage revenue")),
         ("seat-subscription", ("ARR", "contract value")))
COUNT_APART = (
    ("plg", "Customers can sign up and pay without a seller, so wherever a fix counts deals, count self-serve accounts too, apart from them."),
    ("partner-channel", "Part of the selling is done by partners, so count partner deals and direct deals apart in every baseline, and say for each fix "
                        "whether partners have to follow it too."),
    ("marketplace", "A marketplace has two sides, so count buyers and sellers apart in every baseline."),
    ("professional-services", "Revenue comes from staffed work, so read signed work next to the people available to deliver it."),
)


def unit_examples(slugs):
    out = []
    for seg, units in UNITS:
        if seg in slugs:
            out += [u for u in units if u not in out]
    out = out[:3] or ["order value", "contract value", "ARR"]
    return ", ".join(out[:-1]) + " or " + out[-1] if len(out) > 1 else out[0]
