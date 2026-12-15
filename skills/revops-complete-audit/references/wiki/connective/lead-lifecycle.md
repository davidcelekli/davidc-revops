---
type: Connective Topic
title: "Lead lifecycle"
description: "How a person or account moves from first contact to a sales opportunity and back: stages, scoring, routing, SLAs, nurture and recycling."
status: stable
tags: [connective, marketing, sdr, sales]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
stale_after: "2027-12-11"
sources:
  - { id: posthog-crm, resource: /sources/posthog-crm-handbook.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: sfassign, resource: /sources/salesforce-assignment-rules.md }
  - { id: hsrotate, resource: /sources/hubspot-rotate-owners.md }
  - { id: atlassian, resource: /sources/atlassian-f1-2015.md }
  - { id: zoom, resource: /sources/zoom-s1-2019.md }
  - { id: slack, resource: /sources/slack-s1-2019.md }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: calendly, resource: /sources/techcrunch-calendly-plg-2022.md }
  - { id: tc2023, resource: /sources/techcrunch-product-led-sales-2023.md }
  - { id: poyar, resource: /sources/pocus-poyar-pls-2023.md }
  - { id: pocus, resource: /sources/pocus-pql-guide-2021.md }
  - { id: echai, resource: /sources/echai-hybrid-comp.md }
  - { id: hbr, resource: /sources/hbr-2011-short-life-online-leads.md }
  - { id: insidesales, resource: /sources/insidesales-mit-lead-response-2007.md }
  - { id: hubspot, resource: /sources/hubspot-lifecycle-stages.md }
  - { id: fw2018, resource: /sources/forrester-demand-waterfall-2018.md }
  - { id: fw2021, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: mal, resource: /sources/demandspring-mal.md }
  - { id: pql, resource: /sources/productled-pql.md }
  - { id: sfadmin, resource: /sources/salesforce-admin-funnel-velocity-2024.md }
  - { id: pedguide, resource: /sources/pedowitz-sla-guide.md }
  - { id: ped2026, resource: /sources/pedowitz-sla-blog-2026.md }
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
  - { id: rework, resource: /sources/rework-sla-template.md }
  - { id: vis, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: mql13, resource: /sources/marketscale-13pct-mql-sql-2026.md }
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitsla, resource: /sources/gitlab-sales-development-sla.md }
  - { id: gitsdr, resource: /sources/gitlab-sales-development-handbook.md }
  - { id: gitmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: workato, resource: /sources/workato-lead-response.md }
  - { id: f2p, resource: /sources/growth-unhinged-free-to-paid-2026.md }
  - { id: datadog25, resource: /sources/datadog-10k-2025.md }
  - { id: hubspot25, resource: /sources/hubs-10k-2025.md }
  - { id: mongodb, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
  - { id: piper, resource: /sources/salesforce-piper-2026.md }
  - { id: vercel, resource: /sources/saastr-vercel-coo.md }
  - { id: tunguz, resource: /sources/tunguz-vercel-lead-agent-2025.md }
  - { id: gu, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: decibel, resource: /sources/decibel-technical-bdrs.md }
  - { id: sixsense, resource: /sources/6sense-buyer-experience-2025.md }
x-revops-relations:
  - { rel: part_of, to: /stages/marketing-demand.md }
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "stage definitions, scoring and the MQL threshold, with RevOps" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "routing, rules of engagement and SLA reporting" }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "builds the assignment rules, fields and validation" }
  - { rel: governed_by, to: /connective/icp-segmentation-territories.md }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: runs_on, to: /connective/systems.md }
  - { rel: governed_by, to: /connective/handoffs.md }
---

# Lead lifecycle

## Summary

How a person or account moves from first contact to a sales-accepted opportunity and back: stages,
statuses, scoring, routing, SLAs, recycling and lead source. This page is the single home of lead
stage definitions and lead SLAs; other pages link here.

What good looks like:

- **Written stages that both teams sign.** Marketing and sales share one definition of each stage
  (for example MQL and SAL).[^fw2018] A marketing accepted lead (MAL) needs fit alone; an MQL needs
  fit, engagement and a lead and account score over the threshold, or a hand-raise.[^operator] The
  stage only moves forward; a separate status field holds what the rep is doing now.[^hubspot]
- **Response tiered by intent.** A hand-raiser is routed and alerted within 5 minutes and touched
  within 1 business hour in one published template;[^shoutex] one public company answers new MQLs
  within 2 working hours.[^gitsla] Trying within an hour made qualifying nearly 7 times as likely as
  an hour later (2011 research).[^hbr]
- **Every lead gets a decision and an outcome.** Sales accepts or rejects each MQL within 24 hours
  with a reason (a consultancy template),[^pedguide] accepts roughly 70% or more,[^operator] and
  every accepted lead is an SQL, disqualified or recycled by day 10.[^shoutex]
- **Routing is explicit.** Rules sit in one tool, the first matching rule wins, and unmatched leads
  go to a watched fallback, not a default owner.[^sfassign] Leads at owned accounts go to the
  account executive for new business and to the CSM for expansion on the existing
  agreement.[^operator]
- **Scoring is maintained.** RevOps owns the model and recalibrates it against closed-won deals each
  quarter.[^operator] Product-led companies qualify on product usage instead (see Variants).[^operator]

Top failure modes: [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md),
[Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md),
[Stale scoring model](../failure-modes/stale-scoring-model.md),
[Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md),
[Leads stuck unassigned](../failure-modes/unassigned-leads.md).

Usually owned by [marketing operations](../roles/marketing-operations.md) (definitions and scoring,
with RevOps), [sales operations](../roles/sales-operations.md) (routing and SLAs) and the
[CRM administrator](../roles/crm-administrator.md) (rules and fields). Stage:
[Marketing and demand](../stages/marketing-demand.md).

## Scope

From a new name entering the systems to an opportunity sales has accepted, and back through nurture
and recycling. [Marketing](../areas/marketing.md), [Business development](../areas/sdr-bdr.md) and
[Sales](../areas/sales.md) link here; opportunity stages after acceptance belong to Sales.

## Operator view

The maintainer's experience across B2B software companies, generalised:[^operator]

- **The fit gate comes first.** A lead becomes a marketing accepted lead (MAL) on fit alone: the
  company decides it is someone it wants to sell to. A lead becomes a marketing qualified lead (MQL)
  on fit plus engagement plus a lead score and account score over a threshold.
- **RevOps owns the scoring model.** RevOps, sometimes with data scientists or engineers, tests the
  scores and the MQL threshold and recalibrates them.
- **Hand-raisers skip the queue.** A demo or contact-sales request goes straight to a BDR or an
  account executive, depending on the account.
- **Scores decay.** With time and no responses or touches, a warm lead turns cold. Bad timing, or a
  specific disqualify reason, moves the lead to nurture. After a cooling period it goes back to the
  start of the pipeline.
- **Some leads leave for good.** A lead can be disqualified despite a high score and rich enriched
  data, because the person isn't a fit or isn't a buyer.
- **Owned accounts follow the deal, not the lead.** If the lead comes from an existing account:
  - another team, a net-new opportunity or a product unrelated to the current agreement → the
    account executive;
  - the same team asking for an upsell, an early renewal, more products or a new use case on the
    existing agreement → the customer success manager (CSM).
- **Who opens the opportunity depends on who sourced it.** A BDR-sourced lead: the BDR creates the
  opportunity, and it becomes a sales qualified opportunity when it is handed to an account
  executive. An account executive can also create one directly.
- **Account fit decides who, intent decides when, lead score decides which person and how.** Fit is
  the gate. A fit-by-intent grid drives routing:

  | | High intent | Low intent |
  |---|---|---|
  | **High fit** | sales acts now | nurture or account-based marketing |
  | **Low fit** | self-serve, or ignore | self-serve, or ignore |

  Person scores roll up to the account. Several engaged people across roles beat one very active
  person. In product-led companies, product usage is the strongest intent signal.
- **Rules of thumb for a healthy handoff.** Sales should accept roughly 70% or more of MQLs. If too
  few accepted leads become qualified (well under half), look at scoring and definitions before rep
  effort.
- **It all scales with the company.** Early on: simple ICP tiers (A/B/C) and a few high-value
  actions in the CRM. Later: enrichment, an intent or ABM platform and product analytics feeding the
  CRM, often with a predictive model trained on closed-won deals. Don't build predictive scoring
  before there are enough closed deals. Treat third-party intent as a tiebreaker, not a trigger.
  Recalibrate against actual wins every quarter.

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### One account pool for inbound and outbound

**Situation.** A data supplier’s inbound and outbound teams could encounter the same account while working different entry points, including product signups.[^operator]

**Operating change.** The teams shared an unowned-account pool. Routing checked existing account ownership first and used round robin for eligible unowned accounts. Active work by either channel generated a notification. Time-bound engagement rules returned inactive accounts to the pool. A sales, success and implementation pod owned the account after assignment.[^operator]

**Check to apply.** Replay an inbound lead against an outbound-active account, a duplicate company record and an expired assignment. Verify one accountable sender, a preserved source, a visible conflict alert and an auditable return to the pool.

## How it works

### Stages

A stage records how far the relationship has come. Each stage has one owner and one entry rule.
These are the definitions other pages use (the maintainer's model).[^operator]

| Stage | Enters when | Owner | Leaves when |
|---|---|---|---|
| Inquiry (raw name) | any new person record, from any source | RevOps (data quality) | passes the fit gate → MAL; or rejected as junk, with a reason |
| Marketing accepted lead (MAL) | fit only: right account, plausible persona, valid data | Marketing | fit + engagement + score over threshold → MQL |
| Marketing qualified lead (MQL) | fit + engagement + lead and account score over threshold, or a hand-raise | Marketing | routed and accepted → SAL; or rejected with a reason |
| Sales accepted lead (SAL) | a rep accepts it and starts working it, within the SLA | BDR or account executive | qualified → SQL; or disqualified, nurtured or recycled |
| Sales qualified lead (SQL) | the rep has qualified it, and the opportunity is created | BDR | the account executive accepts → SQO |
| Sales qualified opportunity (SQO) | the account executive accepts the opportunity at handoff | Account executive | the opportunity stages on the Sales page |

The names are a convention, not a standard. SiriusDecisions' Demand Waterfall (2006, reworked 2012
and 2017) is the common reference;[^fw2018] Forrester replaced it in 2021 with a Revenue Waterfall
that tracks buying groups and counts renewal, cross-sell and upsell opportunities.[^fw2021] MAL is a
practitioner's addition, owned by marketing.[^mal] HubSpot's defaults run Subscriber, Lead, MQL, SQL,
Opportunity, Customer, Evangelist.[^hubspot] GitLab marks an opportunity sales-qualified when it
leaves discovery and stamps the date.[^gitstages] An audit checks that written definitions exist,
not the names. Published MQL-to-SQL rates differ five-fold because definitions differ, and the
famous "13%" was lead to opportunity;[^vis][^mql13] figures are on
[Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md).

**What good looks like**

- One written definition of each stage, signed by marketing and sales.[^fw2018]
- The stage only moves forward; nurture and recycling live in the status.[^hubspot]
- Opportunity creation and AE acceptance are two dated events, with an acceptance deadline (see SLAs).[^gitstages]
- **By company type:** buying-group sellers track opportunities with the group;[^fw2021] early-stage teams need only A/B/C fit tiers.[^operator]

**Common issues, root causes and fixes**

- **Teams define stages differently:** nothing written. Fix: signed definitions. See [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md).[^fw2018]
- **Customers outside the model.** Fix: renewal, cross-sell and upsell as opportunity types.[^fw2021]

**Metrics teams usually watch**

- [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md) and [MQL acceptance rate](../metrics/mql-acceptance-rate.md).

### Statuses

A status records what is happening now, separate from the stage. Working statuses: new, attempting
contact, connected, meeting booked. Exit statuses: nurture (with a reason and a cooling period),
recycled (back to the start after cooling), disqualified (with a reason).[^operator] HubSpot keeps
lead status beside a forward-only lifecycle stage;[^hubspot] GitLab allows "unqualified" only before
acceptance and reopens a new opportunity if a lost buyer returns.[^gitstages]

**What good looks like**

- Every lead that enters SAL leaves as an SQL or with an exit status by the SLA day; none sits unworked.[^operator]
- Past-due follow-up tasks stay under a ceiling; GitLab allows 10%.[^gitsla]

**Common issues, root causes and fixes**

- **Stage and status in one field:** recycling erases history. Fix: two fields. See [Stage and status mixed up](../failure-modes/stage-and-status-mixed.md).[^hubspot]
- **Nurture with no way back.** Fix: reason plus return date. See [No path back from nurture](../failure-modes/no-recycle-path.md).[^operator]

**Metrics teams usually watch**

- [Lead disposition coverage](../metrics/lead-disposition-coverage.md) and [Recycled lead reactivation rate](../metrics/recycled-lead-reactivation-rate.md).

### Variants: product-led and account-based

- **Product-led:** signup → activated user → PQL → PQA. Usage is the strongest signal and sales
  assists rather than qualifies from scratch.[^operator] A product qualified lead (PQL) passes three
  tests: fit, value (reached activation) and intent (for example viewing pricing).[^pql] A product
  qualified account (PQA) groups connected users; working only PQLs means chasing the easiest
  prospects.[^poyar] A signal from an existing customer goes to customer success.[^pocus] PostHog
  passes to sales only accounts with a realistic path to $20,000 a year.[^posthog]
- **Account-based:** engagement is summed across the buying group, and the account crosses the
  threshold.[^operator]

**What good looks like**

- PQL tests are written down and decide which signups reach a rep; reps work PQAs.[^pql][^poyar]
- **By company type:** developer products route signups to technical BDRs judged on production use, not calls.[^decibel]

**Common issues, root causes and fixes**

- **Every signup sent to a rep.** Fix: only leads that pass the three tests.[^pql]
- **Customer signals in the new-business queue.** Fix: route to customer success. See [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md).[^pocus]

**Metrics teams usually watch**

- [PQA conversion to opportunity](../metrics/pqa-to-opportunity-rate.md).

### Scoring

Three layers, kept apart: account fit (is the company worth selling to?), intent (are they in market
now?) and lead score (right person, engaged?). In the maintainer's experience engagement decays
without activity, fit changes only when the data does, third-party intent breaks ties but never
triggers outreach alone, and the model is recalibrated against closed-won deals every
quarter.[^operator] The signals most acted on in a 2026 survey were content engagement (52%), website
visits (42%) and product usage (40%).[^gu] Enrichment comes first: Anthropic enriches every inbound
lead (form, Bedrock, Vertex AI, API) and has Claude write the score fields, tripling enrichment
coverage (vendor case study).[^clayanth]

**What good looks like**

- RevOps can show when the model was last tested against wins: within the last quarter.[^operator]
- A sustained rejection rate starts a scoring review (one template: over 30% for two months).[^rework]
- **By company type:** early-stage teams use A/B/C fit tiers and no predictive model until there are enough closed deals; scaled companies feed enrichment, intent and product data into the CRM, often with a predictive model trained on wins.[^operator]

**Common issues, root causes and fixes**

- **Scores never recalibrated.** See [Stale scoring model](../failure-modes/stale-scoring-model.md).[^operator]
- **Third-party intent used as a trigger.** Fix: tiebreaker only.[^operator]

**Metrics teams usually watch**

- [MQL acceptance rate](../metrics/mql-acceptance-rate.md); [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md), where one agency saw 21.4% MQL-to-SQL with formal ICP scoring against 9.8% without (correlation).[^vis]

### Routing and rules of engagement

Hand-raisers go straight to a BDR or AE depending on the account; everything else is routed at MQL,
by territory or round robin; leads at owned accounts follow the ownership rules in the operator
view.[^operator] Rule engines take the first matching rule and send anything unmatched to a default
owner, such as whoever ran the import,[^sfassign] so the order is the design. A workable order,
inferred from that behaviour:[^unsourced] (1) dedupe and match to an account, unmatched to a review
queue; (2) existing opportunity, owner or contract; (3) partner registration; (4) fit and intent;
(5) segment team; (6) territory; (7) person, by capacity-weighted round robin; (8) a named fallback
owner and watched queue; (9) reassignment after the SLA, with a reason. Built-in round robin assigns
equally, and HubSpot's only to active, paid users;[^hsrotate] records owned by deactivated users can
be swept on a schedule.[^leandata] Territory design is on
[ICP, segmentation and territories](icp-segmentation-territories.md).

AI agents now sit in the path: Salesforce's Piper qualifies visitors and routes with the existing
rules (vendor);[^piper] Vercel's agent ran six weeks in shadow mode, then 10 inbound people became 1
reviewer with lead-to-opportunity conversion flat (self-reported).[^vercel][^tunguz]

**What good looks like**

- Rules live in one tool, in a written order, specific above general; no lead sits with a default owner or a deactivated user.[^sfassign][^leandata]
- Routing is automated: tooled teams replied in 3h32m against nearly 13 hours (2026 vendor audit).[^workato]

**Common issues, root causes and fixes**

- **A specific rule below a general one.** See [Routing rules nobody can explain](../failure-modes/opaque-routing-rules.md).[^sfassign]
- **Leads parked with a default owner.** See [Leads stuck unassigned](../failure-modes/unassigned-leads.md).[^sfassign]
- **Round robin ignores capacity.** See [Uneven lead distribution](../failure-modes/uneven-lead-distribution.md).[^hsrotate]

**Metrics teams usually watch**

- [Time to assignment](../metrics/time-to-assignment.md), [Unassigned lead rate](../metrics/unassigned-lead-rate.md), [Lead reassignment rate](../metrics/lead-reassignment-rate.md), [Lead distribution balance](../metrics/lead-distribution-balance.md).

### Hybrid: self-serve and sales together

Filings describe one base of accounts with several lanes, not two funnels. Zoom's free users feed
direct sales, and 55% of customers paying over $100,000 started with a free user;[^zoom] Slack's
self-serve users become sales leads;[^slack] Datadog runs self-service, inside and enterprise tiers
side by side,[^datadog] and its customers above $100K ARR hold 90% of ARR;[^datadog25]
HubSpot expands through
low-touch in-product purchases;[^hubspot25] MongoDB annualises 30 days of self-serve usage but 90 of
direct.[^mongodb] Gamma
began selling only to clean up unanswered team inbound.[^gamma] No source compares one funnel with
two.

- **Unit:** route accounts (PQAs: teams where enough users took the key actions), not signups, and rank reps' account lists by in-product actions.[^poyar][^calendly] No evidence that merging PQL and MQL scores helps.[^pocus]
- **Stages:** sales working a paying self-serve account opens an expansion opportunity.[^fw2021]
- **Handoff:** agree product triggers such as usage limits, single sign-on or several teams adopting.[^slack][^tc2023]
- **Ownership:** a written threshold rule; without one, sales can see the product as a competitor.[^tc2023]
- **Pay:** credit reps who played a part, audit a sample quarterly, pay on retained expansion (advice, not observed practice).[^echai]

**One worked example.** One of the maintainer's companies, a usage-priced software business, set it up
like this:[^operator]

- **The line between lanes was a usage cap plus a deal-size floor.** Self-serve customers could buy
  up to a usage limit. To go past it they had to talk to sales, and sales deals started at about
  $20,000. So no account could grow past the floor without a rep, and the question of crediting a
  rep for self-serve growth never came up.
- **Self-serve accounts** got no dedicated rep or CSM, only general product support.
- **Reporting was separate, signals were not.** The product team kept self-serve revenue and metrics
  apart from sales. But signals reached the account's rep: usage trending up, news that the customer
  was raising money, or news of a likely need.
- **Ownership followed the account, not the lane.** An enterprise-size company spending a few
  thousand a year on self-serve was still owned in the CRM by the enterprise rep.
- **Credit and pay:**

  | Event | Who is credited | Paid on |
  |---|---|---|
  | New customer crossing into sales | the sales rep | a percentage of the full contract |
  | Upsell | the CSM | a percentage of the full amount |
  | Early renewal | the CSM | a percentage of the increase, plus a SPIFF or extra commission compared with a regular renewal |
  | Renewal with more spend or more products | the CSM | a percentage of the increase only (the net new recurring revenue) |
  | Automatic renewal, including one with a price step-up already built into the contract | nobody | nothing |

A hard gate like this needs a product that can enforce a usage cap; where customers can grow freely
on self-serve, credit rules are needed instead (the wiki's inference).[^unsourced]

**What good looks like**

- One base of accounts, several lanes, and a written rule for when a named rep takes over.[^zoom][^tc2023]
- **By company type:** at the pure self-serve end there may be no sales lane, as at Atlassian in 2015.[^atlassian]

**Common issues, root causes and fixes**

- **Two funnels that never meet.** See [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md).[^zoom][^slack]
- **Reps work against self-serve.** Fix: credit and audit.[^echai]

**Metrics teams usually watch**

- [PQA conversion to opportunity](../metrics/pqa-to-opportunity-rate.md) by lane; free-to-paid within six months (2026 median 8%).[^f2p]

### Lead source

Record **sourced by** (who created the demand: marketing, BDR, AE, partner, customer or CSM, product)
separately from **channel** (how it arrived). Mixing them is why "marketing-sourced pipeline" is so
often disputed; the split is the wiki's reasoning.[^unsourced] GitLab requires a lead source on
import through a validation rule.[^gitmops] Buyers first contact sellers about 61% of
the way through the journey (vendor survey), so sourced counts miss early influence.[^sixsense]

**What good looks like**

- Sourced-by is locked at creation and required on import.[^gitmops]
- Marketing sends source, activity and fit with every lead.[^shoutex]

**Common issues, root causes and fixes**

- **Original source overwritten.** See [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md).[^gitmops]

**Metrics teams usually watch**

- [Sourced pipeline share](../metrics/sourced-pipeline-share.md), by sourced-by and channel.

### SLAs

This is the home of lead SLAs. In 2011 research on 1.25 million web leads at 42 US companies, trying
within an hour made qualifying a lead nearly 7 times as likely as an hour later, and over 60 times
as likely as waiting a day; 23% of 2,241 audited companies never replied.[^hbr] An older vendor
summary of six companies found the odds of contact 100 times lower at 30 minutes than at 5 (odds
ratios, not probabilities).[^insidesales] The 2011 study's 42-hour figure is an old average among
responders, not a current median.[^hbr]

Templates agree on tiers, not numbers (consultancy and vendor advice, not measurements):

| Commitment | Examples of targets |
|---|---|
| Route and alert a hand-raiser | 5 minutes[^shoutex] |
| First touch, hand-raiser | 15 minutes;[^pedguide] 30 minutes;[^sfadmin] 1 business hour;[^shoutex] 4 hours[^ped2026] |
| First touch, other MQL | 60 minutes;[^sfadmin] 2 business hours;[^pedguide] 24 hours[^ped2026] |
| Accept or reject an MQL | 24 hours with a reason;[^pedguide] feedback within 48 hours[^ped2026] |
| Follow-up sequence | 5–8 touches over 7–10 days[^pedguide] |
| Outcome for every lead | meeting or recycle within 7 days;[^pedguide] SQL, disqualified or recycled by day 10 or 14[^shoutex] |
| AE accepts a handed-off opportunity | 8 working hours (GitLab)[^gitsdr] |

GitLab's own: new MQLs within 2 working hours, flagged accounts the same day.[^gitsla] Practice lags: of 114 companies sent demo requests in 2026, 1 emailed within
5 minutes and none called (vendor audit).[^workato]

Both sides commit. Marketing promises volume, quality and context; sales promises speed and
follow-up.[^rework][^shoutex] If sales misses the window, marketing isn't judged on those leads; if
marketing sends leads below the criteria, sales needn't work them.[^ped2026] Write it down at the
first SDR hire and review monthly,[^shoutex] or once past about 20 salespeople, reviewed
quarterly;[^ped2026] the numbers change with team size and motion.[^operator]

**What good looks like**

- Targets are tiered by intent and a test demo request gets a reply within the hand-raiser target.[^shoutex][^workato]
- Every MQL is accepted or rejected within an agreed window, with a reason.[^pedguide]
- The SLA binds both sides and has a dated review.[^rework][^ped2026]

**Common issues, root causes and fixes**

- **Slow first response.** See [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md).[^hbr][^workato]
- **An SLA that only binds marketing.** Fix: commitments on both sides.[^rework]

**Metrics teams usually watch**

- [Time to first touch](../metrics/time-to-first-touch.md) per tier; [MQL acceptance rate](../metrics/mql-acceptance-rate.md) (one template targets 70–90%).[^pedguide]

## What good looks like by segment

Only segments where practice really differs and a source or the maintainer says how.
[Product-led](../segments/plg.md) and [API product](../segments/api-product.md) practice is under
Variants above.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | founder-led selling leads at 44% of companies under $1M ARR[^gu] | A/B/C fit tiers, same-day follow-up[^operator] | predictive scoring with few closed deals[^operator] |
| [Mid-market](../segments/mid-market.md) | a BDR team and volume | signed definitions and SLA; new MQLs answered within 2 working hours at one public company[^gitsla] | MQL means different things to each team[^fw2018] |
| [Enterprise](../segments/enterprise.md) | deals over $50K led by outbound, inbound and ABM[^gu] | account-level scoring; buying groups tracked[^fw2021] | one junior contact counted as a qualified account[^operator] |
| [Partner and channel](../segments/partner-channel.md) | partner-involved customers drove about 49% of HubSpot's 2025 revenue[^hubspot25] | deal registration and a written collision rule[^unsourced] | channel conflict over a lead |
| [Field sales](../segments/field-sales.md) | few, large named accounts | leads at named accounts go to their owner, whatever the source[^operator] | round robin across named accounts |
| [Usage-based](../segments/usage-based.md) | consumption is the buying signal | usage thresholds trigger sales or CSM outreach;[^operator] customers expand self-serve first, as at Datadog[^datadog25] | usage spikes nobody sees |

### Public comparison: PostHog’s distinct product-led opportunity types

PostHog documents product signup creating CRM contacts and distinct opportunity paths for work such as renewals and credit top-ups.[^posthog-crm]

**Check to apply.** Test routing with a new signup, a credit top-up and a renewal. Verify the account and opportunity type, trigger, owner and evidence before treating these events as comparable pipeline.

## Metrics

- [Time to first touch](../metrics/time-to-first-touch.md): rep speed per intent tier.
- [MQL acceptance rate](../metrics/mql-acceptance-rate.md): sales agrees with the definition.
- [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md): flow by cohort.
- [Lead disposition coverage](../metrics/lead-disposition-coverage.md): every lead gets an outcome.
- [Recycled lead reactivation rate](../metrics/recycled-lead-reactivation-rate.md): nurture brings leads back.
- [Lead reassignment rate](../metrics/lead-reassignment-rate.md): right owner first time.
- [Time to assignment](../metrics/time-to-assignment.md): routing delay.
- [Unassigned lead rate](../metrics/unassigned-lead-rate.md): leads with no real owner.
- [Lead distribution balance](../metrics/lead-distribution-balance.md): fair spread across reps.
- [PQA conversion to opportunity](../metrics/pqa-to-opportunity-rate.md): product signals become opportunities.
- [Sourced pipeline share](../metrics/sourced-pipeline-share.md): who created the pipeline.
- [SDR meeting conversion rate](../metrics/sdr-meeting-conversion-rate.md): SQLs become accepted opportunities.

## Failure modes

- [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md): teams count leads differently.
- [Stage and status mixed up](../failure-modes/stage-and-status-mixed.md): recycling erases history.
- [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md): hand-raisers wait hours.
- [Stale scoring model](../failure-modes/stale-scoring-model.md): the threshold no longer predicts wins.
- [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md): customer leads reach new business.
- [No path back from nurture](../failure-modes/no-recycle-path.md): "not now" becomes "never".
- [Leads stuck unassigned](../failure-modes/unassigned-leads.md): default owners nobody watches.
- [Routing rules nobody can explain](../failure-modes/opaque-routing-rules.md): rules fire in the wrong order.
- [Uneven lead distribution](../failure-modes/uneven-lead-distribution.md): round robin ignores capacity.
- [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md): no shared account view.
- [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md): MQLs rise, pipeline doesn't.
- [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md): sourced-by and channel mixed.

## Auditor questions

- **LLC-Q01** Show me your written definitions of each lead stage. Who signed off on them?
  - Listen for: [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md)
- **LLC-Q02** What has to be true for a lead to become an MQL? What decides fit, and what decides
  engagement?
  - Listen for: [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md),
    [Stale scoring model](../failure-modes/stale-scoring-model.md)
- **LLC-Q03** When was the scoring model or MQL threshold last tested against closed-won deals?
  What changed?
  - Skip if: LLC-Q02 found no scoring at all.
  - Listen for: [Stale scoring model](../failure-modes/stale-scoring-model.md)
- **LLC-Q04** How do you tell what stage a lead is at from what a rep is doing with it? Show me both
  fields.
  - Listen for: [Stage and status mixed up](../failure-modes/stage-and-status-mixed.md)
- **LLC-Q05** What happens in the first hour after someone requests a demo? And after an ebook
  download?
  - Listen for: [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md)
- **LLC-Q06** A lead arrives from a company that's already a customer. Walk me through who gets it.
  - Listen for: [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md)
- **LLC-Q07** What happens to a lead that says "not now"? When, and how, does it come back?
  - Listen for: [No path back from nurture](../failure-modes/no-recycle-path.md)
- **LLC-Q08** What share of MQLs did sales reject last quarter, and for what reasons?
  - Listen for: [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md),
    [Stale scoring model](../failure-modes/stale-scoring-model.md)
- **LLC-Q09** Which signups or product accounts reach sales, and on what usage signal?
  - Ask if: [Product-led growth](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Stale scoring model](../failure-modes/stale-scoring-model.md)
- **LLC-Q10** How do you record who sourced an opportunity, separately from the channel it came
  through?
  - Listen for: [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md),
    [Pipeline credit disputed between teams](../failure-modes/pipeline-credit-disputed.md)

- **LLC-Q11** Walk me through the order in which your routing rules are checked. Where do they
  live, and who can change them?
  - Listen for: [Routing rules nobody can explain](../failure-modes/opaque-routing-rules.md)
- **LLC-Q12** How is a new lead matched to an existing account? What happens to one with a personal
  email address?
  - Listen for: [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md)
- **LLC-Q13** Where does a lead go if it matches no rule, or arrives at 11pm on a Friday?
  - Listen for: [Leads stuck unassigned](../failure-modes/unassigned-leads.md)
- **LLC-Q14** How does your round robin handle time off, rep capacity and new hires?
  - Skip if: LLC-Q11 found one owner for all leads.
  - Listen for: [Uneven lead distribution](../failure-modes/uneven-lead-distribution.md)
- **LLC-Q15** If the assigned rep hasn't acted within the SLA, what happens to the lead?
  - Listen for: [Leads stuck unassigned](../failure-modes/unassigned-leads.md),
    [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md)
- **LLC-Q16** A partner has registered a deal, and an inbound lead arrives from the same company. Who
  gets it?
  - Ask if: [Partner and channel](../segments/partner-channel.md)
  - Listen for: [Routing rules nobody can explain](../failure-modes/opaque-routing-rules.md)
- **LLC-Q17** When territories or teams change, what happens to the leads that are already open?
  - Skip if: LLC-Q11 found one owner for all leads.
  - Listen for: [Routing rules nobody can explain](../failure-modes/opaque-routing-rules.md)

- **LLC-Q18** Where does a product signup sit in your lifecycle, and how does it reach a person in
  sales?
  - Ask if: [Product-led growth](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md)
- **LLC-Q19** What product events tell sales an account is ready, and is that scored per person or
  per account?
  - Ask if: [Product-led growth](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md)
- **LLC-Q20** Who owns an account that already pays self-serve, and how is a rep credited when it
  grows?
  - Ask if: [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md)

## Evidence gaps

- Stage, scoring and routing practice rests on the maintainer's experience, CRM documentation and
  vendor or agency sources; no independent study of scoring decay or routing order was found. The
  routing order and the sourced-by / channel split are the wiki's reasoning.
- SLA targets come only from consultancies, vendors and one public company's handbook. Response-time
  research dates from 2011 (the 5-minute study is a 2007 vendor summary); nothing recent ties
  response time to closed revenue.
- No independent benchmark for MQL acceptance, SAL-to-SQL conversion or recycle reactivation.
- No primary source describes account ownership or rep pay for self-serve revenue in hybrids.
- Segments dropped for lack of evidence: marketplace, professional services, physical
  product, simple and complex deals, data sensitivity.
- Rejected source: a 2026 vendor article (Aloware) presents the 2011 HBR average as a 2026 median.
- AI agents in qualification and routing are described only by the companies and vendors running them.

[^operator]: Operator interview, 2026-12-10, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hbr]: Oldroyd, McElheran and Elkington, "The Short Life of Online Sales Leads", Harvard Business Review, March 2011.
[^insidesales]: Elkington (InsideSales.com) with Oldroyd (MIT), "Lead Response Management Study", October 2007 (vendor summary).
[^hubspot]: HubSpot Knowledge Base, "Use contact and company lifecycle stages", updated 2026-10-20.
[^fw2018]: Forrester blog, "The Demand Waterfall: What Sales Operations Needs to Know", 2018-05-17.
[^fw2021]: Forrester press release, B2B Revenue Waterfall, 2021-05-04.
[^mal]: Demand Spring glossary, "Marketing Accepted Lead", undated.
[^pql]: ProductLed, "How to Define PQLs", 2021, updated 2024.
[^sfadmin]: Salesforce Admins blog, "Improve Sales Funnel Velocity Using Flow", 2024-10-24.
[^pedguide]: The Pedowitz Group, "What SLAs should exist between sales and marketing", undated.
[^ped2026]: The Pedowitz Group, "How to write a sales and marketing SLA", 2026-04-23.
[^shoutex]: ShoutEx, "Marketing and sales SLA", data checked 2026-09-26.
[^rework]: Rework, "Marketing–sales SLA template", updated 2026-05-04.
[^sfassign]: Salesforce Help, "Set up assignment rules", undated.
[^hsrotate]: HubSpot Knowledge Base, "Assign and rotate record owners using workflows", undated.
[^atlassian]: Atlassian, F-1 registration statement, 2015.
[^zoom]: Zoom Video Communications, S-1, 2019-03-22.
[^slack]: Slack Technologies, S-1, 2019.
[^datadog]: Datadog, S-1, 2019.
[^calendly]: Ahlering, "How to combine PLG and enterprise sales to improve your funnel", TechCrunch, 2022-10-18.
[^tc2023]: Heim, "The rise of product-led sales", TechCrunch, 2023-01-25.
[^poyar]: Pocus, "Product-led sales AMA with Kyle Poyar", 2023-02-20.
[^pocus]: Pocus, "Definitive PQL guide, part 3", 2021-11-04.
[^echai]: eChai, "How the best companies pay reps in a hybrid or product-led motion", undated.
[^vis]: Visionary Marketing, "Demand gen funnel benchmarks 2026", April 2026 (agency client data).
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated.
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^mql13]: MarketScale, "The oldest source for the 13% MQL to SQL benchmark never mentions MQLs", 2026-11-24.
[^gitstages]: GitLab Handbook, go-to-market resources (opportunity types and stages), modified 2026-12-01.
[^gitsla]: GitLab Handbook, sales development response targets, modified 2026-12-01.
[^gitsdr]: GitLab Handbook, "Sales development", modified 2026-12-01.
[^gitmops]: GitLab Handbook, "Marketing operations", modified 2026-11-04.
[^workato]: Workato, "B2B lead response times across 114 companies", 2026-03-19 (vendor).
[^f2p]: Growth Unhinged with ChartMogul and ProductLed, "A new look at free-to-paid conversion", 2026-02-04 (200 products).
[^datadog25]: Datadog, Form 10-K for the year ended 2025-12-31.
[^hubspot25]: HubSpot, Form 10-K for fiscal 2025, filed 2026-02-11.
[^mongodb]: MongoDB, Form 10-Q for the quarter ended 2026-10-31.
[^gamma]: SaaStr, "Gamma's CEO: why getting to $100M ARR without a sales team worked", undated.
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", undated (vendor case study).
[^piper]: Salesforce, "Agentic presales with Qualified's Piper", 2026-07-29 (vendor).
[^vercel]: SaaStr, "Top 5 learnings from Vercel's COO", 2026 (self-reported).
[^tunguz]: Tunguz, "Vercel's AI sales agents", 2025-11-30 (self-reported).
[^gu]: Growth Unhinged, "2026 State of B2B GTM", 2026-10-14 (survey of 300 GTM leaders).
[^decibel]: Decibel, "Selling to developers and the role of technical BDRs", undated.
[^sixsense]: 6sense, "2025 B2B Buyer Experience Report" (vendor; nearly 4,000 buyers).

[^posthog-crm]: PostHog Handbook, Managing our CRM.
