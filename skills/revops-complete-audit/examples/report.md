# RevOps audit: Northwind Analytics (simulated sample company)

As of 2026-12-11. Profile: Horizontal SaaS, Hybrid motion, Hybrid pricing, Inside sales, Mid-market, Product-led growth (PLG), Sensitive data, Simple deals, Software platform.

Every finding cites the wiki page it comes from. Brackets after a statement give the wiki's footnote id and evidence label (`standard`, `filing`, `research`, `survey`, `company`, `practitioner`, `vendor`, `operator`, `pack-default` for this audit's own rules). Statements marked unsourced are hypotheses, not established fact. Maturity levels are the auditor's judgement against the wiki's rubric. A code such as SAL-Q01 is the number of an interview question.

## Summary

- 292 questions planned for this profile, 15 answered, 277 planned but unanswered.
- 13 failure modes found: 8 high, 5 medium.
- First 30 days: **#1 Stale pipeline left open**, `references/wiki/failure-modes/stale-pipeline.md`.
- First 30 days: **#8 Discounting before value is agreed**, `references/wiki/failure-modes/early-discounting.md`.

## Before anyone acts: what is still to be settled

This report says what is wrong and in what order to look at it. It can't settle the following: the first step of the plan below does.

- **Who answers for each action.** The owners are roles from the wiki, not people in this company; for 13 of 13 the wiki names more than one role for the fix (or for its area, where it names none for the fix), so the plan picks one to answer: the first that is one person. For every action name one person in that role and the first deliverable; the plan gives the date it is due.
- **Where the evidence disagrees.** This report's checks of answers against each other and against the levels found nothing that speaks against what comes first (#1, #2, #3, #8). They did find a clash on #6, the level of Deal desk against #6 and the level of Marketing: see "Levels and answers to check" below.
- **What it is worth.** The order comes from severity and effort, not from what a finding costs, so #8 (medium severity) starts in the first 30 days while #2, #4, #5, #6, #7, #9, #13 (high) wait. The answers under #1, #9, #11, #12, #13 already hold a number to start from. Change the order once the plan's first step has put a figure and a deadline beside each.
- **How you will know it worked.** Each fix has a first proof: a share that can be counted today and should move once the fix is in place. 14 metrics prove the fixes over time. Write down a target for each, and today's value where it can be read, before anything changes. There is no agreed figure yet for Opportunity stage conversion, Forecast accuracy, Health score churn lift and PQA conversion to opportunity, so a number heard today is an estimate: the plan says what each needs first and when it starts.
- **How much it rests on.** 15 of 292 planned questions were answered, and 11 of 13 findings rest on a single answer (#1, #4, #5, #6, #7, #8, #9, #10, #11, #12, #13). Ask a second person, or check the records, before spending money on one of those.
- **Whether it applies here.** The wiki describes #5 for another kind of company. Confirm the fix fits this one.

| # | Finding | Starts | Who answers for it | First proof (count it by day 7) | Then the outcome | Rests on |
|---|---|---|---|---|---|---|
| 1 | Stale pipeline left open | Days 1-30 | RevOps leader | The share with a close date in the past, among open deals | Close-date push rate | 1 answer |
| 2 | Stages describe seller activity, not buyer progress | Days 31-60 | RevOps leader | The share whose stage rests on something the buyer did or confirmed, noted on the record, among a sample of 50 open deals | Opportunity stage conversion (agreed figure from 2027-02-08 (day 60), after #2) | 2 answers |
| 3 | Stage requirements that aren't enforced | Days 31-60 | RevOps leader | The share with every field their stage requires filled in, among open deals | Stage field completeness | 2 answers |
| 4 | Forecast by gut, with no category rules | Days 31-60 | RevOps leader | The share with a confirmed date, a named signer and no open blocker on the record, among deals in commit today | Forecast accuracy (agreed figure from 2027-02-08 (day 60), after #4) | 1 answer |
| 5 | Manual provisioning after close | Days 31-60 | RevOps leader | The share set up without anyone retyping details from a contract or an email, among deals won in the last 30 days | Time to provision, Won without provisioning | 1 answer |
| 6 | Unclear discount authority | Days 31-60 | deal desk lead | The share with the approver recorded on the quote, among discounted quotes sent in the last 30 days | Average discount by band | 1 answer |
| 7 | Booked deal differs from the contract | Days 31-60 | RevOps leader | The share where amount, products and dates match the signed paper, among deals won in the last 30 days | Booking accuracy | 1 answer |
| 8 | Discounting before value is agreed | Days 1-30 | head of sales | The share where a discount was offered before the negotiation stage, among open deals at proposal stage or later | Opportunity win rate | 1 answer |
| 9 | Renewals worked late, through new-business stages | Days 31-60 | RevOps leader | The share where renewal work has started, among contracts that end in the next 120 days | Renewal opportunity lead time | 1 answer |
| 10 | Health score never tested against churn | Days 31-60 | CS operations lead | The share with a score stored before the renewal date, among customers whose renewal fell due in the last 90 days | Health score churn lift (agreed figure from 2027-02-08 (day 60), after #10) | 1 answer |
| 11 | Marketing measured on lead volume | Days 31-60 | head of marketing | The share that count pipeline or revenue rather than leads, among marketing's written targets and bonus measures | Sourced pipeline share | 1 answer |
| 12 | RevOps run as a ticket queue | Days 31-60 | RevOps leader | The share spent on planned projects rather than incoming requests, among the RevOps team's hours in the last four weeks | Forecast accuracy (agreed figure from 2027-02-08 (day 60), after #4), Metric definition coverage | 1 answer |
| 13 | Self-serve and sales run as separate funnels | Days 61-90 | RevOps leader | The share matched to an account in the CRM, among people who enquired, ordered or signed up online in the last 30 days | PQA conversion to opportunity (agreed figure from 2027-03-10 (day 90), after #13) | 1 answer |

## Maturity by stage

| Stage | Areas scored | Mean level | Lowest | Findings | Not scored |
|---|---|---|---|---|---|
| 1. Marketing and demand | 1 | 1.0 | 1 | 2 | Business development (SDR/BDR), ICP, segmentation and territories, Lead lifecycle |
| 2. Sales and deal execution | 2 | 1.5 | 1 | 7 | CPQ and quoting, Procurement, security and compliance review, Pipeline: stages, hygiene, coverage and win/loss, Revenue forecasting |
| 3. Contract to cash and revenue recognition | 2 | 1.0 | 1 | 2 | Finance and revenue recognition |
| 4. Delivery and customer success | 1 | 1.0 | 1 | 1 | Customer support, Product delivery, onboarding and implementation |
| 5. Renewal and expansion | 1 | 1.0 | 1 | 1 | - |
| 6. The RevOps operating system | 0 | n/a | n/a | 3 | Data model, Enablement: playbooks, SOPs and battlecards, Go-to-market planning, quotas and compensation, Handoffs, Operating cadences, Reporting and dashboards, RevOps team design and hiring, Systems |

A finding that touches several stages is counted in each, so the Findings column adds up to more than 13.

Connective topics have no maturity rubric in the wiki, so they are judged by their findings only and never scored 0.

## Maturity by area

| Area | Level | What the rubric says at this level | To reach the next level | Page |
|---|---|---|---|---|
| Billing and collections | 1 Informal | A billing tool holds every customer, but schedules are typed from the contract. Usage is billed from spreadsheets. Overdue invoices are chased when someone notices.[mgi: research][unsourced] | Billing schedules are generated from the booked deal. Payment terms beyond the standard are approved. An ageing report and DSO are reviewed monthly.[operator: operator][phrules: company][stripe: vendor] | `references/wiki/areas/billing-collections.md` |
| Closed-won handoff | 1 Informal | A signed document is expected at close, but not enforced. A person reads each contract to set up billing and provisioning by hand.[operator: operator] | Closed won requires a signed document and order fields. Order management checks deals against the paper. A report lists won deals with no provisioning.[glkpi: company][operator: operator] | `references/wiki/areas/closed-won-handoff.md` |
| CPQ and quoting | not scored | | | `references/wiki/areas/cpq-quoting.md` |
| Customer success | 1 Informal | CSMs are assigned, but cadence is up to each one. A health colour is set by hand. Last contact dates aren't in the CRM.[unsourced] | Tiers with a target cadence and accounts-per-CSM ratio. A formula health score on the account record. Business reviews for the top tier.[tunguz: practitioner][glhealth: company] | `references/wiki/areas/customer-success.md` |
| Customer support | not scored | | | `references/wiki/areas/customer-support.md` |
| Deal desk | 2 Written | a written matrix and standard exist; requests go through one channel; turnaround is roughly known.[operator: operator][unsourced] | the quoting tool enforces bands and re-approval on edits; requests are timestamped; custom and roadmap requests have their own approvers; finance sees all non-standard terms before signature.[gitorder: company][gitdd: company][evolv: filing] | `references/wiki/areas/deal-desk.md` |
| Finance and revenue recognition | not scored | | | `references/wiki/areas/finance-revenue-recognition.md` |
| Marketing | 1 Counting leads | MQLs are counted and targeted, but marketing and sales define them differently, and the lead source is free text.[fw2018: company] | written stage definitions, an SLA with sales, and MQL acceptance reported against a target such as 70–90%.[pedguide: vendor][shoutex: vendor] | `references/wiki/areas/marketing.md` |
| Product delivery, onboarding and implementation | not scored | | | `references/wiki/areas/onboarding-implementation.md` |
| Procurement, security and compliance review | not scored | | | `references/wiki/areas/procurement-security-review.md` |
| Renewals and expansion | 1 Informal | Renewal opportunities are created by hand, often in the last months. Ownership is informal. Lost renewals have no reason.[unsourced] | Renewal opportunities are created at close for new business. A written start point exists. Lost renewals carry a churn reason. GRR and NRR are reported overall.[operator: operator][sfben: practitioner] | `references/wiki/areas/renewals-expansion.md` |
| Sales | 1 Informal | stages exist in the CRM, but reps move deals on activity; one contact per deal is common; discount offered whenever asked.[ebsta24: vendor][unsourced] | stage exit criteria, a qualification checklist and role ownership by segment are written; technical wins and trials have criteria on paper.[operator: operator][gitwin: company] | `references/wiki/areas/sales.md` |
| Business development (SDR/BDR) | not scored | | | `references/wiki/areas/sdr-bdr.md` |

### Levels and answers to check

Each line sets two statements about the same practice side by side. Both can hold, for example for different teams or products, but as they stand one of them is probably wrong. Where the count shows the level is too high or too low, change the level.

- **#6 Unclear discount authority** rests on "Discount comes up on the first call when buyers ask about price. Managers approve in chat." But asked "Who can approve a discount, up to what level, and where is that written?", the answer was "Up to 15% the manager, above that the VP. It is written in the sales handbook." To settle it, count the share with the approver recorded on the quote, among discounted quotes sent in the last 30 days.
- **Deal desk is scored level 2 Written**, which says "a written matrix and standard exist". Against it: #6 Unclear discount authority, where the answer was "Discount comes up on the first call when buyers ask about price. Managers approve in chat." To settle it, count the share with the approver recorded on the quote, among discounted quotes sent in the last 30 days.
- **Marketing is scored level 1 Counting leads**, which says "marketing and sales define them differently". Against it: asked "Show me your written definitions of each lead stage. Who signed off on them?", the answer was "Lead stages are written in a shared doc that sales and marketing both signed last year." To settle it, count the share that sales and marketing put in the same stage when asked separately, among a sample of 50 leads from the last 30 days.

## Findings, ranked

This audit's own rule: score = severity weight (high 3, medium 2, low 1) x effort weight (S 3, M 2, L 1); ties broken by downstream failures caused, then times heard, then page path.

### 1. Stale pipeline left open

Severity high, effort S, score 9. Page: `references/wiki/failure-modes/stale-pipeline.md`. Area: Pipeline: stages, hygiene, coverage and win/loss (`references/wiki/connective/pipeline-management.md`).

In general (the wiki's description; not every part need hold here): Opportunities with past or repeatedly pushed close dates, or no activity, stay open, inflating pipeline and coverage.

- Asked "How many open deals have a close date in the past, or have been pushed more than three times? What happens to them?" (SAL-Q04, `references/wiki/areas/sales.md`), the answer was: "About a third of open deals have a past close date; we clean them up at quarter end." Evidence: opportunity export, open deals with close date before the audit date (as named in the interview; not supplied or checked for this report).
- Fix: Block past close dates on new or changed records.[sfval: vendor][trailheadval: vendor]
- Fix: Count pushes. A scheduled flow can move overdue dates out 30 days and add one to a counter.[rcoop: practitioner] Reconfirm a twice-pushed date with the champion and lower its category; no deal is pushed a third time without a manager review.[revspire: vendor] One operator also required a reason and next step with every push and kept deals pushed more than twice out of commit.[operator: operator]
- Fix: Close stalled deals as lost, including deals with no next step, and open a new opportunity if the buyer returns.[gitlab: company][pointnine: practitioner]
- Owner: RevOps and sales managers.
- Owner roles: CRM administrator (`references/wiki/roles/crm-administrator.md`, area owner), RevOps analyst (`references/wiki/roles/revops-analyst.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: Close-date push rate (`references/wiki/metrics/close-date-push-rate.md`), Commit slip rate (`references/wiki/metrics/commit-slip-rate.md`), Days since buyer evidence (`references/wiki/metrics/days-since-buyer-evidence.md`)
- Metric that proves the fix: Close-date push rate (`references/wiki/metrics/close-date-push-rate.md`)
- Templates: Weekly pipeline hygiene checklist and report spec (`references/wiki/templates/pipeline-hygiene-checklist.md`), Validation rule and stage-gate catalogue (`references/wiki/templates/validation-rule-catalogue.md`)
- For a company like this (Hybrid motion, Product-led growth (PLG); `references/wiki/connective/pipeline-management.md`): Product-led (references/wiki/segments/plg.md) and hybrid motion (references/wiki/segments/hybrid-motion.md): What changes: sales enters from product data; What good looks like: opportunity opened from usage and billing thresholds;[posthog: company] free-to-paid kept apart from sales win rate[lenny: survey]; Warning sign: self-serve and sales funnels counted twice[unsourced]
- For a company like this (Simple deals; `references/wiki/connective/pipeline-management.md`): SMB (references/wiki/segments/smb.md) and simple deals (references/wiki/segments/simple-deal.md): What changes: short cycles, high volume; What good looks like: light qualification such as BANT;[gongbant: vendor] monthly coverage;[k30: practitioner] automated auto-close[rcoop: practitioner]; Warning sign: quarterly coverage read on day one of a 30-day-cycle business[k30: practitioner]
- For a company like this (Sensitive data; `references/wiki/connective/pipeline-management.md`): Sensitive data (references/wiki/segments/sensitive-data.md): What changes: security and privacy reviews; What good looks like: data-processing and security questions asked at qualification[posthog: company][operator: operator]; Warning sign: close dates pushed for review at the last stage[unsourced]
- Cases: Public case: XL Fleet tells investors its CRM pipeline supports its forecast, and the SEC finds most of it speculative or stale (2023) (`references/wiki/cases/public-xl-fleet-stale-pipeline.md`)
- Left alone, leads to: Fixed coverage rule

### 2. Stages describe seller activity, not buyer progress

Severity high, effort M, score 6. Page: `references/wiki/failure-modes/seller-activity-stages.md`. Area: Pipeline: stages, hygiene, coverage and win/loss (`references/wiki/connective/pipeline-management.md`).

In general (the wiki's description; not every part need hold here): Opportunity stages are named after things the seller does (demo, proposal sent) and have no exit criteria, so a stage says little about whether the buyer will buy.

- Asked "Walk me through your opportunity stages. For each, what has the buyer done to be in it?" (PIP-Q01, `references/wiki/connective/pipeline-management.md`), the answer was: "Stages are named after what the rep did: demo done, proposal sent."
- Asked "What must be true, and recorded, before a deal can move into the value or proposal stage?" (SAL-Q02, `references/wiki/areas/sales.md`), the answer was: "Reps move a deal to proposal once they have sent a deck. Nothing is required in the CRM." Evidence: opportunity export: 0 of 12 stage fields required (as named in the interview; not supplied or checked for this report).
- Fix: Redefine each stage by what the buyer has done or confirmed.[kdemo: practitioner]
- Fix: Write entry and exit criteria for each stage, applied the same way by every seller, and map the qualification method's elements to stages, as GitLab's published stages do.[firstround: practitioner][gitlab: company]
- Fix: Set stage probabilities from your own conversion history, not defaults.[ktri: practitioner]
- Owner: RevOps with sales leadership.
- Owner roles: CRM administrator (`references/wiki/roles/crm-administrator.md`, area owner), RevOps analyst (`references/wiki/roles/revops-analyst.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: Opportunity stage conversion (`references/wiki/metrics/opportunity-stage-conversion.md`)
- Metric that proves the fix: Opportunity stage conversion (`references/wiki/metrics/opportunity-stage-conversion.md`)
- Templates: Opportunity stage definitions (`references/wiki/templates/opportunity-stage-definitions.md`)
- For a company like this (Hybrid motion, Product-led growth (PLG); `references/wiki/connective/pipeline-management.md`): Product-led (references/wiki/segments/plg.md) and hybrid motion (references/wiki/segments/hybrid-motion.md): What changes: sales enters from product data; What good looks like: opportunity opened from usage and billing thresholds;[posthog: company] free-to-paid kept apart from sales win rate[lenny: survey]; Warning sign: self-serve and sales funnels counted twice[unsourced]
- For a company like this (Simple deals; `references/wiki/connective/pipeline-management.md`): SMB (references/wiki/segments/smb.md) and simple deals (references/wiki/segments/simple-deal.md): What changes: short cycles, high volume; What good looks like: light qualification such as BANT;[gongbant: vendor] monthly coverage;[k30: practitioner] automated auto-close[rcoop: practitioner]; Warning sign: quarterly coverage read on day one of a 30-day-cycle business[k30: practitioner]
- For a company like this (Sensitive data; `references/wiki/connective/pipeline-management.md`): Sensitive data (references/wiki/segments/sensitive-data.md): What changes: security and privacy reviews; What good looks like: data-processing and security questions asked at qualification[posthog: company][operator: operator]; Warning sign: close dates pushed for review at the last stage[unsourced]
- Cases: Operator case: CRM governance with stage gates and canary-tested automations (`references/wiki/cases/operator-crm-governance-and-automation-release.md`, for the area), Public case: XL Fleet tells investors its CRM pipeline supports its forecast, and the SEC finds most of it speculative or stale (2023) (`references/wiki/cases/public-xl-fleet-stale-pipeline.md`, for the area)
- Left alone, leads to: Fixed coverage rule, Stage requirements that aren't enforced (also found)

### 3. Stage requirements that aren't enforced

Severity medium, effort S, score 6. Page: `references/wiki/failure-modes/unenforced-stage-requirements.md`. Area: Pipeline: stages, hygiene, coverage and win/loss (`references/wiki/connective/pipeline-management.md`).

In general (the wiki's description; not every part need hold here): Required information for each stage is written down or shown on screen but not enforced, so opportunities advance with blank or placeholder fields.

- Asked "What has to be true before a deal can be marked closed won, and what stops a rep marking it won early?" (CWH-Q01, `references/wiki/areas/closed-won-handoff.md`), the answer was: "A deal can be marked won without a signed order form attached."
- Asked "What must be true, and recorded, before a deal can move into the value or proposal stage?" (SAL-Q02, `references/wiki/areas/sales.md`), the answer was: "Reps move a deal to proposal once they have sent a deck. Nothing is required in the CRM." Evidence: opportunity export: 0 of 12 stage fields required (as named in the interview; not supplied or checked for this report).
- Fix: Enforce the few fields that prove each stage's exit criteria: stage-required properties or pipeline rules in HubSpot, validation rules in Salesforce.[hsdeal: vendor][hsrules: vendor][sfval: vendor]
- Fix: Examples from public documentation: products before passing an early stage, no close dates in the past (on new or changed records only), a reason and competitor on loss, and written detail on large losses.[sfval: vendor][trailheadval: vendor][gitlab: company]
- Fix: One operator's company enforced, by validation rule, a value case with linked executive backer and advocate, technical sign-off before the trial ended, and a quote matching the contract before the commercial offer closed.[operator: operator]
- Owner: RevOps, with the CRM administrator.
- Owner roles: CRM administrator (`references/wiki/roles/crm-administrator.md`, area owner), RevOps analyst (`references/wiki/roles/revops-analyst.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: Stage exit criteria met (`references/wiki/metrics/stage-exit-criteria-met.md`), Stage field completeness (`references/wiki/metrics/stage-field-completeness.md`)
- Metric that proves the fix: Stage field completeness (`references/wiki/metrics/stage-field-completeness.md`)
- Templates: Opportunity stage definitions (`references/wiki/templates/opportunity-stage-definitions.md`), Validation rule and stage-gate catalogue (`references/wiki/templates/validation-rule-catalogue.md`)
- For a company like this (Hybrid motion, Product-led growth (PLG); `references/wiki/connective/pipeline-management.md`): Product-led (references/wiki/segments/plg.md) and hybrid motion (references/wiki/segments/hybrid-motion.md): What changes: sales enters from product data; What good looks like: opportunity opened from usage and billing thresholds;[posthog: company] free-to-paid kept apart from sales win rate[lenny: survey]; Warning sign: self-serve and sales funnels counted twice[unsourced]
- For a company like this (Simple deals; `references/wiki/connective/pipeline-management.md`): SMB (references/wiki/segments/smb.md) and simple deals (references/wiki/segments/simple-deal.md): What changes: short cycles, high volume; What good looks like: light qualification such as BANT;[gongbant: vendor] monthly coverage;[k30: practitioner] automated auto-close[rcoop: practitioner]; Warning sign: quarterly coverage read on day one of a 30-day-cycle business[k30: practitioner]
- For a company like this (Sensitive data; `references/wiki/connective/pipeline-management.md`): Sensitive data (references/wiki/segments/sensitive-data.md): What changes: security and privacy reviews; What good looks like: data-processing and security questions asked at qualification[posthog: company][operator: operator]; Warning sign: close dates pushed for review at the last stage[unsourced]
- Closest case for this company: Public case: UiPath cuts guidance after large deals shrink, slip and hit a late procurement error (2024) (`references/wiki/cases/public-uipath-late-procurement-error.md`; automation software, Software platform, Complex deals, listed company, 2024). Why it applies: Shares the company's offering (Software platform). Ask, for each commit deal, who signs, what the paper path is and whether there is time to finish it in the quarter, and inspect the deal size as well as the close date.[gitmedd: company][uipath: filing] What differs: Differs on deal complexity: the case is Complex deals, the company Simple deals. UiPath relied on large multi-year expansion deals at existing customers and reported the miss on an earnings call, cutting guidance the same day it announced a change of CEO.[uipath: filing]
- Further reading: Operator case: CRM governance with stage gates and canary-tested automations (`references/wiki/cases/operator-crm-governance-and-automation-release.md`)
- Left alone, leads to: Loss reasons nobody can learn from

### 4. Forecast by gut, with no category rules

Severity high, effort M, score 6. Page: `references/wiki/failure-modes/forecast-without-category-rules.md`. Area: Sales (`references/wiki/areas/sales.md`), Revenue forecasting (`references/wiki/connective/revenue-forecasting.md`).

In general (the wiki's description; not every part need hold here): Forecast categories exist in the CRM but have no written evidence rules, so each rep's commit means something different and the forecast is a guess.

- Asked "Walk me through a forecast week. Who submits what, on which day, and how does it roll up to the number the company reports?" (FCS-Q01, `references/wiki/connective/revenue-forecasting.md`), the answer was: "Managers send a number on Monday; there are no written rules for commit or best case."
- Fix: Write evidence rules for each category. A vendor's commit checklist: a buyer with authority, a confirmed start date, a mutual action plan, an understood purchase process and a reason to buy now.[sloftfc: vendor] One operator added: pricing agreed, signing started, no known blockers, manager sign-off.[operator: operator]
- Fix: Name the numbers. One CRO asked each leader for a commit (worst case), a most likely and a stretch number every week.[frdegnan: practitioner]
- Fix: Let stages suggest, not decide. Map stages to default categories, let reps move a deal only within the rules, and record manager adjustments separately.[sfth: vendor] Forecasting research advises written reasons for every judgmental adjustment, and tracking whether they helped.[fildes07: research]
- Owner: RevOps with sales leadership.
- Owner roles: Customer success operations (`references/wiki/roles/customer-success-operations.md`, area owner), Enablement manager (`references/wiki/roles/enablement-manager.md`, area owner), RevOps leader (`references/wiki/roles/revops-leader.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: Close-date push rate (`references/wiki/metrics/close-date-push-rate.md`), Commit evidence coverage (`references/wiki/metrics/commit-evidence-coverage.md`), Commit slip rate (`references/wiki/metrics/commit-slip-rate.md`), Forecast category conversion (`references/wiki/metrics/forecast-category-conversion.md`)
- Metric that proves the fix: Forecast accuracy (`references/wiki/metrics/forecast-accuracy.md`)
- Templates: Forecast call agenda and forecast category definitions (`references/wiki/templates/forecast-call-agenda.md`)
- For a company like this (Hybrid motion, Product-led growth (PLG); `references/wiki/connective/revenue-forecasting.md`): Product-led (references/wiki/segments/plg.md) and hybrid motion (references/wiki/segments/hybrid-motion.md): Roll-up: self-serve forecast apart from sellers'[unsourced]; Main model: historical for self-serve, pipeline for sales-assisted deals[unsourced]; Categories and rules: no double count of self-serve revenue in seller accounts[echai: practitioner]; Accuracy focus: error by lane[unsourced]
- For a company like this (Mid-market; `references/wiki/areas/sales.md`): Mid-market (references/wiki/segments/mid-market.md): What changes: Inside AEs with pooled or ratio-based SEs.[consensus: vendor]; What good looks like: An AE:SE ratio in the common 3:1–5:1 band, with SEs kept off unqualified demos.[consensus: vendor]; Warning sign: About 37% of demos going to unqualified leads, the survey average.[consensus: vendor]
- For a company like this (Product-led growth (PLG); `references/wiki/areas/sales.md`): PLG (references/wiki/segments/plg.md): What changes: Sales enters from product and billing thresholds.[posthog: company]; What good looks like: Reps work only accounts with a realistic path to a threshold, such as $20,000 a year at one company.[posthog: company]; Warning sign: Self-serve customers who outgrow it with nobody assigned.[unsourced]
- For a company like this (Hybrid motion; `references/wiki/areas/sales.md`): Hybrid motion (references/wiki/segments/hybrid-motion.md): What changes: Self-serve and demo-led entry for the same product.[ramp26: company][figma: filing]; What good looks like: Clear rules for when a self-serve account gets a seller, as Figma and Ramp run both paths.[figma: filing][ramp26: company]; Warning sign: Sales and self-serve competing for the same account; see Self-serve and sales split (references/wiki/failure-modes/self-serve-and-sales-split.md).[unsourced]
- Closest case for this company: Public case: UiPath cuts guidance after large deals shrink, slip and hit a late procurement error (2024) (`references/wiki/cases/public-uipath-late-procurement-error.md`; automation software, Software platform, Complex deals, listed company, 2024). Why it applies: Shares the company's offering (Software platform). Ask, for each commit deal, who signs, what the paper path is and whether there is time to finish it in the quarter, and inspect the deal size as well as the close date.[gitmedd: company][uipath: filing] What differs: Differs on deal complexity: the case is Complex deals, the company Simple deals. UiPath relied on large multi-year expansion deals at existing customers and reported the miss on an earnings call, cutting guidance the same day it announced a change of CEO.[uipath: filing]
- Left alone, leads to: Forecast bias: sandbagging and happy ears

### 5. Manual provisioning after close

Severity high, effort M, score 6. Page: `references/wiki/failure-modes/manual-provisioning-after-close.md`. Area: Closed-won handoff (`references/wiki/areas/closed-won-handoff.md`), Systems (`references/wiki/connective/systems.md`).

In general (the wiki's description; not every part need hold here): After a deal is won, a technical or product team retypes delivery parameters from the order form by hand, so customers wait, some won deals are never provisioned, and entitlements drift from the contract.

- Asked "After a deal is won, how does the customer get access? Who sets it up, and from what data?" (CWH-Q04, `references/wiki/areas/closed-won-handoff.md`), the answer was: "Support creates the workspace by hand from an email the rep sends after signature."
- Fix: Capture what set-up needs on the quote, not after close: product and plan, quantity or committed amount, start date, administrator contact and any special set-up. *(adapted from the wiki's step, in general words)*
- Fix: Keep one product catalogue, with every sellable product mapped to an entitlement in the product.[operator: operator]
- Fix: Pass these details automatically from the CRM to the product and to billing when the booking check passes. *(adapted from the wiki's step, in general words)*
- Owner: RevOps for the data and integration; the product or delivery team for the set-up.[operator: operator]
- Owner roles: Business systems analyst (`references/wiki/roles/business-systems-analyst.md`, area owner), CRM administrator (`references/wiki/roles/crm-administrator.md`, area owner), Deal desk (`references/wiki/roles/deal-desk.md`, area owner), GTM engineer (`references/wiki/roles/gtm-engineer.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: Time to provision (`references/wiki/metrics/time-to-provision.md`), Won without provisioning (`references/wiki/metrics/won-without-provisioning.md`)
- Metric that proves the fix: Time to provision (`references/wiki/metrics/time-to-provision.md`), Won without provisioning (`references/wiki/metrics/won-without-provisioning.md`)
- Templates: Closed-won handoff package (`references/wiki/templates/closed-won-handoff-package.md`)
- For a company like this (Mid-market; `references/wiki/areas/closed-won-handoff.md`): Mid-market (references/wiki/segments/mid-market.md): What changes: Order form plus master agreement, with special terms added by hand.[operator: operator]; What good looks like: Any hand-added term is checked before the deal counts.[unsourced]; Warning sign: Special terms live only in the PDF.[unsourced]
- For a company like this (Hybrid motion; `references/wiki/areas/closed-won-handoff.md`): Hybrid motion (references/wiki/segments/hybrid-motion.md): What changes: MongoDB bills self-serve usage monthly in arrears and sales-led customers on annual contracts.[mongoq: filing]; What good looks like: The contract attaches to the existing self-serve account.[unsourced]; Warning sign: Double billing when the self-serve plan isn't cancelled.[unsourced]
- For a company like this (Simple deals; `references/wiki/areas/closed-won-handoff.md`): Simple deal (references/wiki/segments/simple-deal.md) and Complex deal (references/wiki/segments/complex-deal.md): What changes: Complex deals carry ramps, custom products, several desks and redlines.[operator: operator]; What good looks like: Simple deals provision with no human step; complex deals are won only when every desk has approved.[operator: operator]; Warning sign: A person still starts provisioning for a standard deal.[operator: operator]
- For a company like this (Sensitive data; `references/wiki/areas/closed-won-handoff.md`): Sensitive data (references/wiki/segments/sensitive-data.md): What changes: A data-processing agreement sets how data is processed and returned.[gdpr: standard]; What good looks like: Its terms (data types, sub-processors, deletion) reach the delivery team.[gdpr: standard]; Warning sign: Provisioning in a region or with a sub-processor the agreement doesn't allow.[gdpr: standard]
- Cases: Operator case: a deal desk with a separate custom-product desk (`references/wiki/cases/operator-deal-desk-and-custom-product-desk.md`), Snyder Performance Engineering: Wholesale order handoff (`references/wiki/cases/public-snyder-wholesale-fulfillment.md`)
- Left alone, leads to: Booked deal differs from the contract (also found)
- Note: the wiki scopes this failure to API product, Complex deals, Data product, Usage-based; confirm it applies here

### 6. Unclear discount authority

Severity high, effort M, score 6. Page: `references/wiki/failure-modes/unclear-discount-authority.md`. Area: CPQ and quoting (`references/wiki/areas/cpq-quoting.md`), Deal desk (`references/wiki/areas/deal-desk.md`).

In general (the wiki's description; not every part need hold here): Nobody can say in writing who may approve which discount or term, or the CRM doesn't enforce it, so discounts are set by whoever answers first and drift deeper at quarter end.

- Asked "At what stage do reps first talk about discount, and who approves it?" (SAL-Q03, `references/wiki/areas/sales.md`), the answer was: "Discount comes up on the first call when buyers ask about price. Managers approve in chat."
- Fix: Write the matrix. Set discount bands per approver, by segment, using the discount approval matrix (references/wiki/templates/discount-approval-matrix.md). A practitioner's order: bright-line rules first, then enforce them in CPQ, with reps deciding nothing outside a small range.[saastrdisc: practitioner] A published example from 2013: reps up to 20% off list; three management levels up to 30%, 40% and 60%; above that, the chief executive.[larkinwp: research] A vendor training example: above 25% to the sales manager, above 50% to a senior vice president, legal in parallel.[sfappr: vendor] One operator ran rep, then sales manager, then sales VP, with different bands for mid-market and enterprise.[operator: operator] These are examples, not benchmarks.
- Fix: Tie discount to something the company gets. A product-led company publishes a ladder: the discount rises with yearly spend, is only given for upfront payment, and adjusts for more years paid upfront or longer payment terms.[posthog: company] Approval requests should state the reason, the previous discount and what the company gets in return.[gitorder: company]
- Fix: Enforce it in the quoting tool. A quote above the rep's band can't be sent until approved, and an edited quote needs approval again.[gitorder: company]
- Owner: the deal desk or sales operations writes and maintains the matrix, often starting as part of one RevOps person's job;[revopscoop: practitioner] in one operator's chain the sales VP held the final say.[operator: operator]
- Owner roles: Business systems analyst (`references/wiki/roles/business-systems-analyst.md`, area owner), CRM administrator (`references/wiki/roles/crm-administrator.md`, area owner), Deal desk (`references/wiki/roles/deal-desk.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: Average discount by band (`references/wiki/metrics/average-discount-by-band.md`), Non-standard deal share (`references/wiki/metrics/non-standard-deal-share.md`)
- Metric that proves the fix: Average discount by band (`references/wiki/metrics/average-discount-by-band.md`)
- Templates: Discount approval matrix (`references/wiki/templates/discount-approval-matrix.md`)
- For a company like this (Mid-market; `references/wiki/areas/cpq-quoting.md`): Mid-market (references/wiki/segments/mid-market.md): What changes: more products, discounts and payment options[operator: operator]; What good looks like: CPQ tied to the CRM; standard order form; approvals only on exceptions[operator: operator]; Warning sign: quotes in spreadsheets; amount typed by hand[operator: operator]
- For a company like this (Product-led growth (PLG); `references/wiki/areas/cpq-quoting.md`): Product-led (references/wiki/segments/plg.md): What changes: self-serve plans plus sales contracts above a spend threshold[posthog: company]; What good looks like: checkout is the quote below it; sales quotes follow published discount levels[phrules: company]; Warning sign: —
- For a company like this (Sensitive data; `references/wiki/areas/cpq-quoting.md`): Sensitive data (references/wiki/segments/sensitive-data.md): What changes: data-processing terms are part of the order[gdpr: standard]; What good looks like: standard data-processing agreement linked from the order form; security documents self-served[gitnego: company][gitassure: company]; Warning sign: —
- For a company like this (Product-led growth (PLG); `references/wiki/areas/deal-desk.md`): SMB (references/wiki/segments/smb.md), PLG (references/wiki/segments/plg.md): What changes: High volume, standard paper; sales leads come from product and billing thresholds.[phsales: company]; What good looks like: A published ladder tied to spend and upfront payment, with no approval inside it and no discount on monthly plans.[phrules: company]; Warning sign: Sales discounts below the self-serve price.[unsourced]
- Cases: Operator case: a deal desk with a separate custom-product desk (`references/wiki/cases/operator-deal-desk-and-custom-product-desk.md`)
- Left alone, leads to: Side terms agreed outside the deal desk

### 7. Booked deal differs from the contract

Severity high, effort M, score 6. Page: `references/wiki/failure-modes/booked-deal-differs-from-contract.md`. Area: Closed-won handoff (`references/wiki/areas/closed-won-handoff.md`), Data model (`references/wiki/connective/data-model.md`).

In general (the wiki's description; not every part need hold here): The won opportunity, the billing schedule and the signed paper disagree, because terms were changed after approval, added by hand, or agreed outside the contract, and nobody compares them.

- Asked "How is a new customer's invoice schedule created: from the booked deal, or typed from the contract?" (BIL-Q01, `references/wiki/areas/billing-collections.md`), the answer was: "Finance types the invoice schedule from the PDF contract."
- Fix: One source for the deal: the approved quote syncs to the opportunity; reps can't edit products or amounts on the opportunity directly.[operator: operator]
- Fix: Re-approval on change: any change to an approved quote goes back through approval.[glorder: company]
- Fix: An order check at close: order management or finance compares every won deal with the signed paper and records the result; GitLab targets 95% approved without rejection.[glkpi: company]
- Owner: RevOps for the sync and rules; finance or order management for the check.
- Common snag: the check becomes a quarter-end bottleneck and deals are waved through, so check during the quarter.[unsourced]
- Owner roles: Business systems analyst (`references/wiki/roles/business-systems-analyst.md`, area owner), CRM administrator (`references/wiki/roles/crm-administrator.md`, area owner), Deal desk (`references/wiki/roles/deal-desk.md`, area owner), RevOps leader (`references/wiki/roles/revops-leader.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: Booking accuracy (`references/wiki/metrics/booking-accuracy.md`)
- Metric that proves the fix: Booking accuracy (`references/wiki/metrics/booking-accuracy.md`)
- Templates: Closed-won handoff package (`references/wiki/templates/closed-won-handoff-package.md`)
- For a company like this (Mid-market; `references/wiki/failure-modes/booked-deal-differs-from-contract.md`): Common where reps add terms by hand to order forms, as in some mid-market teams, and in enterprise deals with redlines.[operator: operator]
- For a company like this (Mid-market; `references/wiki/areas/closed-won-handoff.md`): Mid-market (references/wiki/segments/mid-market.md): What changes: Order form plus master agreement, with special terms added by hand.[operator: operator]; What good looks like: Any hand-added term is checked before the deal counts.[unsourced]; Warning sign: Special terms live only in the PDF.[unsourced]
- For a company like this (Hybrid motion; `references/wiki/areas/closed-won-handoff.md`): Hybrid motion (references/wiki/segments/hybrid-motion.md): What changes: MongoDB bills self-serve usage monthly in arrears and sales-led customers on annual contracts.[mongoq: filing]; What good looks like: The contract attaches to the existing self-serve account.[unsourced]; Warning sign: Double billing when the self-serve plan isn't cancelled.[unsourced]
- For a company like this (Simple deals; `references/wiki/areas/closed-won-handoff.md`): Simple deal (references/wiki/segments/simple-deal.md) and Complex deal (references/wiki/segments/complex-deal.md): What changes: Complex deals carry ramps, custom products, several desks and redlines.[operator: operator]; What good looks like: Simple deals provision with no human step; complex deals are won only when every desk has approved.[operator: operator]; Warning sign: A person still starts provisioning for a standard deal.[operator: operator]
- Closest case for this company: Public case: Synchronoss books licence revenue while side letters change the deal (2016) (`references/wiki/cases/public-synchronoss-side-letters.md`; software and services for telecommunications companies, Software platform, listed company, 2016). Why it applies: Shares the company's offering (Software platform). Every document negotiated with a deal counts toward its terms, so finance needs the side letters, separately dated agreements and emails, not only the first contract signed.[order: standard] What differs: Synchronoss turned existing SaaS arrangements into perpetual licences to recognise revenue upfront, while side letters changed payment and contingency; it later restated about $190 million of revenue and paid a $12.5 million SEC penalty.[order: standard][secpr: standard]
- Further reading: Public case: Computer Associates charged over software contracts signed after quarter end (1998–2000, charged 2004) (`references/wiki/cases/public-computer-associates-unsigned-contracts.md`)

### 8. Discounting before value is agreed

Severity medium, effort S, score 6. Page: `references/wiki/failure-modes/early-discounting.md`. Area: Sales (`references/wiki/areas/sales.md`).

In general (the wiki's description; not every part need hold here): Reps offer or discuss discounts before the buyer has agreed the value, which goes with lower win rates and lower prices.

- Asked "At what stage do reps first talk about discount, and who approves it?" (SAL-Q03, `references/wiki/areas/sales.md`), the answer was: "Discount comes up on the first call when buyers ask about price. Managers approve in chat."
- Fix: Lock discount fields and approval requests until the negotiation stage.[ebsta24: vendor]
- Fix: Tie every discount to a give-get, such as a larger commitment, longer term, upfront payment, design-partner work or a two-year reference, from a published ladder.[phrules: company][abel: practitioner]
- Fix: Price early deals from what the problem costs the buyer, and treat each pricing conversation as an experiment.[koomen: practitioner]
- Owner: sales leadership with the Deal desk (references/wiki/areas/deal-desk.md); RevOps sets the field rules.
- Owner roles: Enablement manager (`references/wiki/roles/enablement-manager.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: Average discount by band (`references/wiki/metrics/average-discount-by-band.md`)
- Metric that proves the fix: Opportunity win rate (`references/wiki/metrics/opportunity-win-rate.md`)
- Templates: Discount approval matrix (`references/wiki/templates/discount-approval-matrix.md`)
- For a company like this (Product-led growth (PLG); `references/wiki/failure-modes/early-discounting.md`): SMB (references/wiki/segments/smb.md) and product-led (references/wiki/segments/plg.md) teams use a fixed ladder with no early negotiation.[phrules: company]
- For a company like this (Mid-market; `references/wiki/areas/sales.md`): Mid-market (references/wiki/segments/mid-market.md): What changes: Inside AEs with pooled or ratio-based SEs.[consensus: vendor]; What good looks like: An AE:SE ratio in the common 3:1–5:1 band, with SEs kept off unqualified demos.[consensus: vendor]; Warning sign: About 37% of demos going to unqualified leads, the survey average.[consensus: vendor]
- For a company like this (Product-led growth (PLG); `references/wiki/areas/sales.md`): PLG (references/wiki/segments/plg.md): What changes: Sales enters from product and billing thresholds.[posthog: company]; What good looks like: Reps work only accounts with a realistic path to a threshold, such as $20,000 a year at one company.[posthog: company]; Warning sign: Self-serve customers who outgrow it with nobody assigned.[unsourced]
- For a company like this (Hybrid motion; `references/wiki/areas/sales.md`): Hybrid motion (references/wiki/segments/hybrid-motion.md): What changes: Self-serve and demo-led entry for the same product.[ramp26: company][figma: filing]; What good looks like: Clear rules for when a self-serve account gets a seller, as Figma and Ramp run both paths.[figma: filing][ramp26: company]; Warning sign: Sales and self-serve competing for the same account; see Self-serve and sales split (references/wiki/failure-modes/self-serve-and-sales-split.md).[unsourced]
- Cases: Public case: HP's quarter-end discounts teach its channel to expect third-month discounts (2015–2016) (`references/wiki/cases/public-hp-quarter-end-discount-pattern.md`), Public case: Marvell sets top-down targets, then buys quarter-end pull-ins with concessions (2015) (`references/wiki/cases/public-marvell-quarter-end-pull-ins.md`)

### 9. Renewals worked late, through new-business stages

Severity high, effort M, score 6. Page: `references/wiki/failure-modes/renewals-worked-late.md`. Area: Renewals and expansion (`references/wiki/areas/renewals-expansion.md`), Pipeline: stages, hygiene, coverage and win/loss (`references/wiki/connective/pipeline-management.md`).

In general (the wiki's description; not every part need hold here): Renewal opportunities aren't created ahead of term end, or run through new-business stages with no due date or renewable amount, so risk is found too late and renewal rates can't be measured.

- Asked "How many days before the renewal date does renewal work start, and does it start earlier for at-risk accounts?" (REN-Q01, `references/wiki/areas/renewals-expansion.md`), the answer was: "Renewal work starts about 30 days before the date, for every account."
- Fix: Create the renewal opportunity automatically when the deal is won, linked to it, with term and auto-renewal fields.[sfben: practitioner][revrenew: practitioner]
- Fix: Use renewal stages when the work differs. One example: a health check, the renewal conversation, then pricing and terms.[hspipes: vendor][operator: operator]
- Fix: Start renewal work at a set point in the term, such as day 270 of an annual subscription, with a call on usage, seats and tier.[gitrenew: company]
- Owner: RevOps with customer success.
- Owner roles: Compensation analyst (`references/wiki/roles/compensation-analyst.md`, area owner), CRM administrator (`references/wiki/roles/crm-administrator.md`, area owner), Customer success operations (`references/wiki/roles/customer-success-operations.md`, area owner), RevOps analyst (`references/wiki/roles/revops-analyst.md`, area owner), RevOps leader (`references/wiki/roles/revops-leader.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: Renewal opportunity lead time (`references/wiki/metrics/renewal-opportunity-lead-time.md`)
- Metric that proves the fix: Renewal opportunity lead time (`references/wiki/metrics/renewal-opportunity-lead-time.md`)
- Templates: Opportunity stage definitions (`references/wiki/templates/opportunity-stage-definitions.md`), Renewal playbook and churn reason codes (`references/wiki/templates/renewal-playbook-and-churn-codes.md`)
- For a company like this (Product-led growth (PLG); `references/wiki/failure-modes/renewals-worked-late.md`): Usage-priced renewals hinge on committed against actual consumption, and small self-serve accounts often renew without an opportunity.[unsourced]
- For a company like this (Hybrid motion, Product-led growth (PLG); `references/wiki/areas/renewals-expansion.md`): Product-led (references/wiki/segments/plg.md), Hybrid motion (references/wiki/segments/hybrid-motion.md): What changes: Self-serve accounts renew in billing.[phsales: company] Atlassian's first sales team focused on renewals.[dietrich: practitioner]; What good looks like: Usage thresholds route growing accounts to a person; expansion ARR drives seller pay.[phsales: company][verna: practitioner]; Warning sign: Self-serve and sales both claim one expansion.
- For a company like this (Hybrid motion, Product-led growth (PLG); `references/wiki/connective/pipeline-management.md`): Product-led (references/wiki/segments/plg.md) and hybrid motion (references/wiki/segments/hybrid-motion.md): What changes: sales enters from product data; What good looks like: opportunity opened from usage and billing thresholds;[posthog: company] free-to-paid kept apart from sales win rate[lenny: survey]; Warning sign: self-serve and sales funnels counted twice[unsourced]
- For a company like this (Simple deals; `references/wiki/areas/renewals-expansion.md`): SMB (references/wiki/segments/smb.md), Transactional (references/wiki/segments/transactional.md), Simple deal (references/wiki/segments/simple-deal.md): What changes: Many small, sticky renewals.; What good looks like: Finance or operations sends and automates renewals for high-renewal products; one founder did this past $20M ARR.[lemkin: practitioner] Only at-risk or expanding accounts get a worked opportunity.[tunguzcs: practitioner]; Warning sign: Sales reps handling renewals and selling less new business.[lemkin: practitioner]
- Cases: Operator case: renewal opportunities created at close, with churn coded avoidable or unavoidable (`references/wiki/cases/operator-renewal-at-close-and-churn-coding.md`)

### 10. Health score never tested against churn

Severity medium, effort M, score 4. Page: `references/wiki/failure-modes/health-score-not-validated.md`. Area: Customer success (`references/wiki/areas/customer-success.md`).

In general (the wiki's description; not every part need hold here): The customer health score uses inputs and weights someone chose, and nobody has checked whether red accounts actually churn more than green ones.

- Asked "What goes into your customer health score, and why those inputs?" (CSM-Q01, `references/wiki/areas/customer-success.md`), the answer was: "CSMs set a red/amber/green colour by feel. It has never been checked against churn."
- Fix: Use the Customer health score spec (references/wiki/templates/customer-health-score-spec.md).
- Fix: Store snapshots. Save each account's score and inputs monthly.[hackernoon: practitioner]
- Fix: Test against outcomes. Compare bands with actual renewals and churn, placing each by its renewal due date, and benchmark the score against a one-line usage-drop rule.[gainsight: vendor][hackernoon: practitioner] The operator's teams calibrated inputs and weights against actual churn this way.[operator: operator]
- Owner: CS operations or RevOps, with the CS leader signing off weight changes.[unsourced]
- Owner roles: Customer success operations (`references/wiki/roles/customer-success-operations.md`, area owner), Data scientist (`references/wiki/roles/data-scientist.md`, area owner)
- Metric to watch: Health score churn lift (`references/wiki/metrics/health-score-churn-lift.md`)
- Metric that proves the fix: Health score churn lift (`references/wiki/metrics/health-score-churn-lift.md`)
- Templates: Customer health score spec (`references/wiki/templates/customer-health-score-spec.md`)
- For a company like this (Mid-market; `references/wiki/areas/customer-success.md`): Mid-market (references/wiki/segments/mid-market.md): What changes: Reviews twice a year in one investor's rules of thumb.[tunguz: practitioner]; What good looks like: A tiered cadence such as every two to three weeks, plus risk-triggered calls.[operator: operator]; Warning sign: The same cadence for every account.[tunguz: practitioner]
- For a company like this (Product-led growth (PLG); `references/wiki/areas/customer-success.md`): PLG (references/wiki/segments/plg.md): What changes: Usage is visible in the product; one product-led company scores health on engagement and stickiness.[phhealth: company]; What good looks like: Product signals, grouped by account, decide when a human joins.[pocus: vendor][phsales: company] Where a buyer is in the user base but the account isn't product-qualified, CS runs hands-on activation.[verna: practitioner]; Warning sign: Large self-serve accounts with no owner.[unsourced]
- For a company like this (Hybrid pricing; `references/wiki/areas/customer-success.md`): Usage-based (references/wiki/segments/usage-based.md), Hybrid pricing (references/wiki/segments/hybrid-pricing.md): What changes: Revenue follows consumption. Datadog credits its net retention to usage growth at existing customers, and MongoDB its growth to consumption by large customers.[ddog10k: filing][mongodb: filing]; What good looks like: Usage trends drive check-ins and expansion forecasts, not open opportunities.[revengine: practitioner][operator: operator]; Warning sign: Overage grows but nobody proposes a bigger commitment.[operator: operator]
- For a company like this (Software platform; `references/wiki/areas/customer-success.md`): API product (references/wiki/segments/api-product.md), Software platform (references/wiki/segments/software-platform.md): What changes: Adoption is keys, products called and use cases.[operator: operator] Datadog reports 61% of customers on four or more products.[ddog10q: filing]; What good looks like: Health includes use cases live, products in use, and both technical and business contacts.[operator: operator]; Warning sign: A customer uses one module and is scored healthy.[operator: operator]
- Closest case for this company: Gainsight: Retrospective renewal signal analysis (`references/wiki/cases/public-gainsight-renewal-signals.md`; Software platform, 2017). Why it applies: Shares the company's offering (Software platform). Test a health or risk score against accounts whose renewal outcome is known, using indicators recorded before the decision, such as feature usage and active-user share.[public-record: company] What differs: This was the company's own retrospective analysis of its own customers; it reported associations, not prospective accuracy or the effect of acting on the score.[public-record: company]
- Further reading: Operator case: tiering support by customer value, with a health score checked against churn (`references/wiki/cases/operator-support-tiering-and-health-score.md`)
- Left alone, leads to: Renewals worked late, through new-business stages (also found)

### 11. Marketing measured on lead volume

Severity medium, effort M, score 4. Page: `references/wiki/failure-modes/marketing-measured-on-lead-volume.md`. Area: Marketing (`references/wiki/areas/marketing.md`), Lead lifecycle (`references/wiki/connective/lead-lifecycle.md`).

In general (the wiki's description; not every part need hold here): Marketing's target is leads or MQLs, not pipeline, so volume rises while quality and sales acceptance fall.

- Asked "How much do you spend on marketing, and on sales and marketing together, as a share of revenue? What do you compare it with?" (MKT-Q01, `references/wiki/areas/marketing.md`), the answer was: "About 18% of revenue on marketing. Marketing is goaled on MQL volume; nobody reports pipeline sourced." Evidence: interview with the head of marketing.
- Fix: Move marketing's primary target from MQLs to pipeline it sourced, with a quality floor: an acceptance rate that, if missed, triggers a scoring review (one template audits scoring when more than 30% of MQLs are rejected for two months).[rework: vendor]
- Fix: Judge channels on win rate and contract value as well as volume.[ebsta: vendor]
- Owner: the head of marketing and the CRO, with RevOps defining the measures.
- Owner roles: CRM administrator (`references/wiki/roles/crm-administrator.md`, area owner), Marketing operations (`references/wiki/roles/marketing-operations.md`, area owner), RevOps leader (`references/wiki/roles/revops-leader.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: MQL acceptance rate (`references/wiki/metrics/mql-acceptance-rate.md`)
- Metric that proves the fix: Sourced pipeline share (`references/wiki/metrics/sourced-pipeline-share.md`)
- Templates: Lead and account routing rules spec (`references/wiki/templates/lead-account-routing-spec.md`, for the area)
- For a company like this (Mid-market; `references/wiki/failure-modes/marketing-measured-on-lead-volume.md`): Worst in inbound-heavy mid-market teams with a large SDR function to feed.[unsourced]
- For a company like this (Mid-market; `references/wiki/areas/marketing.md`): Mid-market (references/wiki/segments/mid-market.md): What changes: Inbound and outbound both matter; What good looks like: Inbound (31%) and outbound (25%) lead the $5–50K band;[gu: survey] written MQL definitions and an SLA with sales.[pedguide: vendor]; Warning sign: MQL acceptance well under about 70%.[operator: operator]
- For a company like this (Product-led growth (PLG); `references/wiki/areas/marketing.md`): PLG (references/wiki/segments/plg.md): What changes: The product is the first channel; What good looks like: Free-to-paid measured (median 8% in a 2026 survey);[f2p: practitioner] product-qualified leads passed to sales.[pql: vendor]; Warning sign: Sign-ups sent to sales without fit, value and intent tests.[pql: vendor]
- For a company like this (Hybrid motion; `references/wiki/areas/marketing.md`): Hybrid motion (references/wiki/segments/hybrid-motion.md), Usage-based (references/wiki/segments/usage-based.md): What changes: Self-serve and sales on one base; What good looks like: Low-touch trial and adoption, sales on expansion (Atlassian);[atlassian: filing] sign-ups and marketplace listings nurtured low-touch (Elastic).[elastic: filing]; Warning sign: Usage signals that never reach the account's rep.[operator: operator]
- Closest case for this company: Toast: Finance and Marketing test demand generation (`references/wiki/cases/public-toast-finance-lift.md`, for the area; restaurant software, Software platform, Vertical SaaS). Why it applies: Shares the company's offering (Software platform). Marketing and Finance worked on measurement together, using matched-market tests for incremental traffic.[public-record: vendor] The check is to write down the endpoint and test unit first, and keep traffic lift, wins and incremental acquisition cost as separate numbers. What differs: Differs on market focus: the case is Vertical SaaS, the company Horizontal SaaS. This was a restaurant software seller with a relatively short purchasing cycle, and the account is a Google-hosted case; it reports more new customer wins in the broader program but does not isolate their cause.[public-record: vendor]
- Further reading: Honeycomb: Co-sell registration and partner credit (`references/wiki/cases/public-honeycomb-partner-registration.md`, for the area), Public case: GitLab's published rules for leads of departed owners and ramping SDRs (2023–2025) (`references/wiki/cases/public-gitlab-lead-ownership-rules.md`, for the area), Public case: Peninsula gives its best leads to last quarter's top sellers (2017 judgment) (`references/wiki/cases/public-peninsula-performance-lead-allocation.md`, for the area), eBay: Paid-search incrementality (`references/wiki/cases/public-ebay-paid-search.md`, for the area), PRECISION: Lead scoring and nurture at an industrial supplier (`references/wiki/cases/public-precision-lead-scoring.md`, for the area), Public case: Merrill Lynch account distributions that rewarded past success (2012) (`references/wiki/cases/public-merrill-lynch-account-distribution.md`, for the area)
- Left alone, leads to: Stale scoring model

### 12. RevOps run as a ticket queue

Severity medium, effort M, score 4. Page: `references/wiki/failure-modes/revops-as-ticket-queue.md`. Area: RevOps team design and hiring (`references/wiki/connective/revops-team-design.md`).

In general (the wiki's description; not every part need hold here): RevOps has no written mandate or authority, so it spends its time on incoming requests and admin, and planning, data and process work never gets done.

- Asked "What does RevOps own, what does it support, and where is that written down?" (RTD-Q01, `references/wiki/connective/revops-team-design.md`), the answer was: "RevOps is two people who take requests from a shared channel; nothing written about what they own."
- Fix: Write the mandate first. Define RevOps as a capability before designing structure or roles.[forr23: research] Name what RevOps owns, supports and doesn't touch.
- Fix: One front door: an intake form, a scoring rule and service tiers; see the RevOps intake template (references/wiki/templates/revops-intake-and-prioritisation.md). Changes to the CRM follow the change path on Systems (references/wiki/connective/systems.md).[glsys: company]
- Fix: Protect project time. At one scaled company, ops team members get at least 50% of their time for their department's strategic project.[workato: practitioner]
- Owner: the RevOps leader (references/wiki/roles/revops-leader.md), with the executive they report to.
- Owner roles: RevOps leader (`references/wiki/roles/revops-leader.md`, fix section)
- Metric to watch: SLA compliance rate (`references/wiki/metrics/sla-compliance-rate.md`)
- Metric that proves the fix: Forecast accuracy (`references/wiki/metrics/forecast-accuracy.md`), Metric definition coverage (`references/wiki/metrics/metric-definition-coverage.md`)
- Templates: RevOps intake and prioritisation (`references/wiki/templates/revops-intake-and-prioritisation.md`, for the area)
- For a company like this (Sensitive data; `references/wiki/connective/revops-team-design.md`): Sensitive data (references/wiki/segments/sensitive-data.md): Practice: Audited change; What good looks like: Systems and comp changes recorded for audit.[glcomm: company][anth: company]; Warning sign: Agent or automation changes without a record.[glsys: company]
- Cases: fonio.ai: Building RevOps before the first sales hire (`references/wiki/cases/public-fonio-first-revops-hire.md`, for the area)

### 13. Self-serve and sales run as separate funnels

Severity high, effort L, score 3. Page: `references/wiki/failure-modes/self-serve-and-sales-split.md`. Area: Lead lifecycle (`references/wiki/connective/lead-lifecycle.md`).

In general (the wiki's description; not every part need hold here): Product signups and sales leads live in separate systems and stages, so product signals never reach sales and nobody owns the accounts in between.

- Asked "When does a self-serve or product-led account get a seller, and what happens if the customer is mid-purchase?" (SAL-Q08, `references/wiki/areas/sales.md`), the answer was: "Self-serve accounts over 20 seats get a rep, but the rep cannot see what the customer already bought online."
- Fix: Join product users to CRM accounts. Anthropic converts personal emails to work emails so signups can be matched to a company (vendor case study).[clay: vendor]
- Fix: Define PQL and PQA thresholds and route accounts, not signups. A PQL is one user; a PQA groups connected users to show the account's potential, and working only PQLs means chasing the easiest prospects.[poyar: vendor] One practitioner example scores accounts 1–100 daily and sends 80+ to sales; thresholds need testing.[verna: practitioner][pocus: vendor] A new signup is not an MQL.[verna: practitioner]
- Fix: Write the ownership rule by threshold, and log a paying account entering sales as expansion. A qualified signal from an existing customer goes to customer success.[pocus: vendor]
- Owner: RevOps, with product and data teams.
- Owner roles: CRM administrator (`references/wiki/roles/crm-administrator.md`, area owner), Marketing operations (`references/wiki/roles/marketing-operations.md`, area owner), Sales operations (`references/wiki/roles/sales-operations.md`, area owner)
- Metric to watch: PQA conversion to opportunity (`references/wiki/metrics/pqa-to-opportunity-rate.md`)
- Metric that proves the fix: PQA conversion to opportunity (`references/wiki/metrics/pqa-to-opportunity-rate.md`)
- Templates: Lead and account routing rules spec (`references/wiki/templates/lead-account-routing-spec.md`, for the area)
- For a company like this (Product-led growth (PLG); `references/wiki/failure-modes/self-serve-and-sales-split.md`): Only applies to product-led and hybrid companies.
- For a company like this (Product-led growth (PLG); `references/wiki/failure-modes/self-serve-and-sales-split.md`): It is worst where self-serve plans reach large contract sizes (inference).[unsourced]
- For a company like this (Product-led growth (PLG); `references/wiki/failure-modes/self-serve-and-sales-split.md`): Enterprise stays mainly sales-led even in product-led companies.[verna: practitioner]
- For a company like this (Product-led growth (PLG); `references/wiki/failure-modes/self-serve-and-sales-split.md`): Separate self-serve reporting on its own is not the failure.
- Closest case for this company: Intercom: Staged subscription billing cutover (`references/wiki/cases/public-intercom-billing-cutover.md`; Hybrid motion). Why it applies: Shares the company's motion (Hybrid motion). Use one integration layer for self-service and sales-led subscriptions, migrate customers in waves, and keep CRM, tax and billing records consistent at each wave.[public-record: vendor] What differs: Intercom ran both purchase paths and wanted more flexible pricing; the account is Stripe's, with an intermediate snapshot and no billing-accuracy figures.[public-record: vendor]
- Closest case for this company: Public case: Datadog's land-and-expand model (`references/wiki/cases/public-datadog-land-and-expand.md`; observability software, Enterprise, Product-led growth (PLG) / Inside sales / Partner and channel / Hybrid motion, Usage-based, Software platform, listed company, 2026). Why it applies: Shares the company's motion (Hybrid motion and Inside sales and Product-led growth (PLG)), offering (Software platform). Give expansion a named owner and track revenue by customer size band and by number of products used, so concentration and breadth are visible each quarter.[ddogs1: filing][ddog10q: filing] What differs: Differs on size: the case is Enterprise, the company Mid-market. Datadog is a listed, usage-priced company with about 32,700 customers and about 3,600 staff in sales and marketing, selling through self-service, inside sales, an enterprise sales force and partners, with committed usage plus overage billed in arrears.[ddog10k: filing][ddogs1: filing] For a smaller or differently priced company: Run the same check at a smaller or seat-priced company from a CRM export: group customers into size bands (for example under and over $10,000 a year), show each band's share of recurring revenue and products per customer, and name who owns renewals and upsell for each band.
- Further reading: Operator case: prepaid credits, burn-down and early renewal (`references/wiki/cases/operator-usage-credits-and-early-renewal.md`)
- Left alone, leads to: Leads at owned accounts misrouted

## 30/60/90-day plan

This audit's own rule: effort sets the starting window (S in 30 days, M in 60, L in 90), adjusted along the wiki's causal links so a downstream symptom never runs ahead of an upstream root cause found in the same audit; the first 30 days hold at most 3 fixes, the rest move to days 31-60. A fix whose result can only be read after another fix comes after that one when both start in the same window. One role answers for each fix: the first the wiki names that is one person, with a team read as the person who leads it. A fix is due at the end of its window and checked 30 days later. Each line gives the first step of the fix; its other steps are under the finding and are due the same day.

The company profile doesn't say when the fiscal year starts or the unit revenue is counted in, so the windows below count days, not fiscal quarters, and the first step has to settle which unit the figures use (for example ARR or usage revenue). Customers can sign up and pay without a seller, so wherever a fix counts deals, count self-serve accounts too, apart from them.

### Days 1-30

Why #8 starts before #2, #4, #5, #6, #7, #9, #13 (high): #2, #4, #5, #6, #7, #9, #13 take longer (effort M or L). If the first step shows that a high one can't wait, swap them.

- Size the findings before fixing them: beside each one, the high ones first, write what it is worth, how many customers or deals it touches, the next deadline it could hurt (a renewal, a quarter end, an audit) and the name of the one person who answers for it. Then move up any finding whose deadline comes before its place in this plan. Answers for it: the RevOps leader. Due 2026-12-17 (day 7).
- Take a baseline before changing anything: the first proof of each fix (the share named in its step below) and these metrics: Close-date push rate, Days since buyer evidence, Stage exit criteria met, Stage field completeness, Commit evidence coverage, Time to provision, Won without provisioning, Average discount by band, Non-standard deal share, Booking accuracy, Renewal opportunity lead time, MQL acceptance rate, SLA compliance rate, Opportunity win rate, Sourced pipeline share, Metric definition coverage. Answers for it: the RevOps leader. Due 2026-12-17 (day 7). No agreed figure yet: Commit slip rate (needs one written rule for commit, #4, 2027-02-08 (day 60)); Opportunity stage conversion (needs stages with written entry and exit rules, #2, 2027-02-08 (day 60)); Forecast category conversion (needs one written rule for commit, #4, 2027-02-08 (day 60)); Health score churn lift (needs a stored score for each account, #10, 2027-02-08 (day 60)); PQA conversion to opportunity (needs a written rule for which online accounts go to sales, #13, 2027-03-10 (day 90)); Forecast accuracy (needs one written rule for commit, #4, 2027-02-08 (day 60)).
- **#1 Stale pipeline left open.** Block past close dates on new or changed records.[sfval: vendor][trailheadval: vendor] Answers for it: the RevOps leader (the wiki's split: RevOps and sales managers). Due 2027-01-09 (day 30). Proof: the share with a close date in the past, measured on open deals, against the baseline, on 2027-02-08 (day 60). It should fall. Outcome, read the same day: Close-date push rate measured on open opportunities. It can rise at first, while old dates are being corrected. (`references/wiki/failure-modes/stale-pipeline.md`)
- **#8 Discounting before value is agreed.** Lock discount fields and approval requests until the negotiation stage.[ebsta24: vendor] Answers for it: the head of sales (the wiki's split: sales leadership with the Deal desk; RevOps sets the field rules). Due 2027-01-09 (day 30). Proof: the share where a discount was offered before the negotiation stage, measured on open deals at proposal stage or later, against the baseline, on 2027-02-08 (day 60). It should fall. Outcome, read the same day: Opportunity win rate measured on opportunities closed in the period. (`references/wiki/failure-modes/early-discounting.md`)

### Days 31-60

Why #3, #10, #11, #12 start before #13 (high): #13 takes longer (effort L). If the first step shows that a high one can't wait, swap them.

- **#2 Stages describe seller activity, not buyer progress.** Redefine each stage by what the buyer has done or confirmed.[kdemo: practitioner] Answers for it: the RevOps leader (the wiki's split: RevOps with sales leadership). Due 2027-02-08 (day 60). Proof: the share whose stage rests on something the buyer did or confirmed, noted on the record, measured on a sample of 50 open deals, against the baseline, on 2027-03-10 (day 90). It should rise. There is no agreed figure for Opportunity stage conversion yet: it needs stages with written entry and exit rules (this fix, step 2). Until then treat any number for it, heard or counted, as an estimate. Take its first agreed value on 2027-02-08 (day 60), when that is due, and follow it from there. (`references/wiki/failure-modes/seller-activity-stages.md`)
- **#3 Stage requirements that aren't enforced.** Enforce the few fields that prove each stage's exit criteria: stage-required properties or pipeline rules in HubSpot, validation rules in Salesforce.[hsdeal: vendor][hsrules: vendor][sfval: vendor] After: #2 Stages describe seller activity, not buyer progress (deferred from Days 1-30). Answers for it: the RevOps leader (the wiki's split: RevOps, with the CRM administrator). Due 2027-02-08 (day 60). Proof: the share with every field their stage requires filled in, measured on open deals, against the baseline, on 2027-03-10 (day 90). It should rise. Outcome, read the same day: Stage field completeness measured on opportunities in each stage. (`references/wiki/failure-modes/unenforced-stage-requirements.md`)
- **#4 Forecast by gut, with no category rules.** Write evidence rules for each category. A vendor's commit checklist: a buyer with authority, a confirmed start date, a mutual action plan, an understood purchase process and a reason to buy now.[sloftfc: vendor] One operator added: pricing agreed, signing started, no known blockers, manager sign-off.[operator: operator] Answers for it: the RevOps leader (the wiki's split: RevOps with sales leadership). Due 2027-02-08 (day 60). Proof: the share with a confirmed date, a named signer and no open blocker on the record, measured on deals in commit today, against the baseline, on 2027-03-10 (day 90). It should rise. There is no agreed figure for Forecast accuracy yet: it needs one written rule for commit (this fix). Until then treat any number for it, heard or counted, as an estimate. Take its first agreed value on 2027-02-08 (day 60), when that is due, and follow it from there. (`references/wiki/failure-modes/forecast-without-category-rules.md`)
- **#5 Manual provisioning after close.** Capture what set-up needs on the quote, not after close: product and plan, quantity or committed amount, start date, administrator contact and any special set-up. Answers for it: the RevOps leader (the wiki's split: RevOps for the data and integration; the product or delivery team for the set-up). Due 2027-02-08 (day 60). Proof: the share set up without anyone retyping details from a contract or an email, measured on deals won in the last 30 days, against the baseline, on 2027-03-10 (day 90). It should rise. Outcome, read the same day: Time to provision measured on won deals provisioned in the period; Won without provisioning measured on won deals whose set-up time limit has passed. (`references/wiki/failure-modes/manual-provisioning-after-close.md`)
- **#6 Unclear discount authority.** Write the matrix. Set discount bands per approver, by segment, using the discount approval matrix (references/wiki/templates/discount-approval-matrix.md). A practitioner's order: bright-line rules first, then enforce them in CPQ, with reps deciding nothing outside a small range.[saastrdisc: practitioner] A published example from 2013: reps up to 20% off list; three management levels up to 30%, 40% and 60%; above that, the chief executive.[larkinwp: research] A vendor training example: above 25% to the sales manager, above 50% to a senior vice president, legal in parallel.[sfappr: vendor] One operator ran rep, then sales manager, then sales VP, with different bands for mid-market and enterprise.[operator: operator] These are examples, not benchmarks. Answers for it: the deal desk lead (the wiki's split: the deal desk or sales operations writes and maintains the matrix, often starting as part of one RevOps person's job; in one operator's chain the sales VP held the final say). Due 2027-02-08 (day 60). Proof: the share with the approver recorded on the quote, measured on discounted quotes sent in the last 30 days, against the baseline, on 2027-03-10 (day 90). It should rise. Outcome, read the same day: Average discount by band measured on won deals in the quarter, by size band. (`references/wiki/failure-modes/unclear-discount-authority.md`)
- **#7 Booked deal differs from the contract.** One source for the deal: the approved quote syncs to the opportunity; reps can't edit products or amounts on the opportunity directly.[operator: operator] After: #5 Manual provisioning after close. Answers for it: the RevOps leader (the wiki's split: RevOps for the sync and rules; finance or order management for the check). Due 2027-02-08 (day 60). Proof: the share where amount, products and dates match the signed paper, measured on deals won in the last 30 days, against the baseline, on 2027-03-10 (day 90). It should rise. Outcome, read the same day: Booking accuracy measured on won deals in the period, each checked against the signed paper. (`references/wiki/failure-modes/booked-deal-differs-from-contract.md`)
- **#10 Health score never tested against churn.** Use the Customer health score spec (references/wiki/templates/customer-health-score-spec.md). Answers for it: the CS operations lead (the wiki's split: CS operations or RevOps, with the CS leader signing off weight changes). Due 2027-02-08 (day 60). Proof: the share with a score stored before the renewal date, measured on customers whose renewal fell due in the last 90 days, against the baseline, on 2027-03-10 (day 90). It should rise. There is no agreed figure for Health score churn lift yet: it needs a stored score for each account (this fix, step 2). Until then treat any number for it, heard or counted, as an estimate. Take its first agreed value on 2027-02-08 (day 60), when that is due, and follow it from there. (`references/wiki/failure-modes/health-score-not-validated.md`)
- **#9 Renewals worked late, through new-business stages.** Create the renewal opportunity automatically when the deal is won, linked to it, with term and auto-renewal fields.[sfben: practitioner][revrenew: practitioner] After: #10 Health score never tested against churn. Answers for it: the RevOps leader (the wiki's split: RevOps with customer success). Due 2027-02-08 (day 60). Proof: the share where renewal work has started, measured on contracts that end in the next 120 days, against the baseline, on 2027-03-10 (day 90). It should rise. Outcome, read the same day: Renewal opportunity lead time measured on renewal opportunities, against each contract's end date. (`references/wiki/failure-modes/renewals-worked-late.md`)
- **#11 Marketing measured on lead volume.** Move marketing's primary target from MQLs to pipeline it sourced, with a quality floor: an acceptance rate that, if missed, triggers a scoring review (one template audits scoring when more than 30% of MQLs are rejected for two months).[rework: vendor] Answers for it: the head of marketing (the wiki's split: the head of marketing and the CRO, with RevOps defining the measures). Due 2027-02-08 (day 60). Proof: the share that count pipeline or revenue rather than leads, measured on marketing's written targets and bonus measures, against the baseline, on 2027-03-10 (day 90). It should rise. Outcome, read the same day: Sourced pipeline share measured on opportunities created in the period, renewals left out. (`references/wiki/failure-modes/marketing-measured-on-lead-volume.md`)
- **#12 RevOps run as a ticket queue.** Write the mandate first. Define RevOps as a capability before designing structure or roles.[forr23: research] Name what RevOps owns, supports and doesn't touch. Answers for it: the RevOps leader (the wiki's split: the RevOps leader, with the executive they report to). Due 2027-02-08 (day 60). Proof: the share spent on planned projects rather than incoming requests, measured on the RevOps team's hours in the last four weeks, against the baseline, on 2027-03-10 (day 90). It should rise. Outcome, read the same day: Metric definition coverage measured on every metric shown in the latest leadership dashboards and decks. There is no agreed figure for Forecast accuracy yet: it needs one written rule for commit (#4). Until then treat any number for it, heard or counted, as an estimate. Take its first agreed value on 2027-02-08 (day 60), when that is due, and follow it from there. (`references/wiki/failure-modes/revops-as-ticket-queue.md`)

### Days 61-90

- **#13 Self-serve and sales run as separate funnels.** Join product users to CRM accounts. Anthropic converts personal emails to work emails so signups can be matched to a company (vendor case study).[clay: vendor] Answers for it: the RevOps leader (the wiki's split: RevOps, with product and data teams). Due 2027-03-10 (day 90). Proof: the share matched to an account in the CRM, measured on people who enquired, ordered or signed up online in the last 30 days, against the baseline, on 2027-04-09 (day 120). It should rise. There is no agreed figure for PQA conversion to opportunity yet: it needs a written rule for which online accounts go to sales (this fix, step 2). Until then treat any number for it, heard or counted, as an estimate. Take its first agreed value on 2027-03-10 (day 90), when that is due, and follow it from there. (`references/wiki/failure-modes/self-serve-and-sales-split.md`)
- Re-score maturity with the same rubric, and read the first proof of each fix from the first 60 days and these metrics against the baseline from the first week, or against their first agreed value where they could only start later: Close-date push rate, Opportunity stage conversion, Stage field completeness, Forecast accuracy, Time to provision, Won without provisioning, Average discount by band, Booking accuracy, Opportunity win rate, Renewal opportunity lead time, Health score churn lift, Sourced pipeline share, Metric definition coverage. #13 is due at the end of this window, so its proof is read on 2027-04-09 (day 120).

## Planned but not answered

277 questions were not answered. What they cover is not assessed, which is not the same as healthy.

| Topic | Questions open |
|---|---|
| Marketing | 13 |
| Business development (SDR/BDR) | 12 |
| ICP, segmentation and territories | 11 |
| Lead lifecycle | 18 |
| CPQ and quoting | 10 |
| Deal desk | 10 |
| Procurement, security and compliance review | 11 |
| Sales | 7 |
| Pipeline: stages, hygiene, coverage and win/loss | 17 |
| Revenue forecasting | 11 |
| Billing and collections | 8 |
| Closed-won handoff | 6 |
| Finance and revenue recognition | 8 |
| Customer success | 11 |
| Customer support | 9 |
| Product delivery, onboarding and implementation | 12 |
| Renewals and expansion | 11 |
| Data model | 11 |
| Enablement: playbooks, SOPs and battlecards | 9 |
| Go-to-market planning, quotas and compensation | 17 |
| Handoffs | 12 |
| Operating cadences | 11 |
| Reporting and dashboards | 12 |
| RevOps team design and hiring | 7 |
| Systems | 13 |
