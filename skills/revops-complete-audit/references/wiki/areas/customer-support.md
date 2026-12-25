---
type: Funnel Area
title: "Customer support"
description: "Resolving customer issues and feeding what they reveal back into the business."
status: stable
tags: [funnel-area, customer-success, support]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: phsupport, resource: /sources/posthog-customer-support.md }
  - { id: freshworks, resource: /sources/freshworks-cx-benchmark-2026.md }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
  - { id: phhealth, resource: /sources/posthog-health-tracking.md }
  - { id: gltransition, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: czrev, resource: /sources/churnzero-revenue-leadership-2025.md }
  - { id: hsrotate, resource: /sources/hubspot-rotate-owners.md }
  - { id: hspipes, resource: /sources/hubspot-object-pipelines.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: tcpls, resource: /sources/techcrunch-product-led-sales-2023.md }
  - { id: glcadence, resource: /sources/gitlab-csm-cadence-ebr.md }
  - { id: csmratio, resource: /sources/gainsight-csm-ratio-2022.md }
  - { id: tunguz, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: naase, resource: /sources/naase-se-signals-2025.md }
  - { id: glassure, resource: /sources/gitlab-customer-assurance.md }
  - { id: gdpr, resource: /sources/gdpr-art-28.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: decibel, resource: /sources/decibel-technical-bdrs.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: sanchez, resource: /sources/sanchez-ramirez-churn-2026.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: glkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: murphy, resource: /sources/murphy-handoff-2026.md }
  - { id: klarna, resource: /sources/klarna-ai-2024.md }
  - { id: fin, resource: /sources/fin-ai-home.md }
  - { id: finmetrics, resource: /sources/intercom-fin-metrics-2026.md }
  - { id: finprice, resource: /sources/intercom-pricing-fin.md }
  - { id: agentforce, resource: /sources/salesforce-agentforce-support-lessons-2025.md }
  - { id: gartner, resource: /sources/cxtoday-gartner-self-service-2024.md }
  - { id: intercomcs, resource: /sources/intercom-cs-transformation-2026.md }
  - { id: hackernoon, resource: /sources/hackernoon-health-score.md }
  - { id: dixon, resource: /sources/dixon-freeman-toman-hbr-2010-effort.md }
  - { id: brynjolfsson, resource: /sources/brynjolfsson-li-raymond-genai-at-work-2023.md }
  - { id: sierra, resource: /sources/lenny-taylor-sierra-2025.md }
  - { id: lemkin13, resource: /sources/saastr-csm-hire-early-2013.md }
x-revops-relations:
  - { rel: part_of, to: /stages/delivery-customer-success.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "support tiers, ticket reporting and the feed into health; the support lead runs the queue" }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "case object, account matching and routing rules" }
  - { rel: hands_off_to, to: /areas/customer-success.md, note: "SUP-H01, SUP-H02: escalations, ticket trends and satisfaction scores go to the CSM and the health score" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
---

# Customer support

## Summary

Customer support answers customers' questions and fixes their problems after they buy, and passes
what tickets reveal to customer success, the health score and product.

What good looks like:

- **Every ticket is tied to an account**, whether it lives in the CRM's case object or a separate
  help desk.[^operator] Without the link, nobody can count tickets per account or route by tier.[^glhealth]
- **Response targets by plan.** One product-led company publishes first-response targets of 72 hours
  on pay-as-you-go, 48 and 24 hours on paid tiers, and 8 hours for enterprise, on working
  days.[^phsupport]
- **Ticket share is read against revenue share.** At one B2B software company, the enterprise tier was
  about 20% of clients and 70% of revenue but raised 25% of tickets. The lowest tier, half the
  clients, raised about 55%. A knowledge base and better onboarding freed time for white-glove
  enterprise service.[^operator]
- **Effort and repeat contacts, not just satisfaction.** In a study of more than 75,000 service
  customers, satisfaction predicted loyalty poorly and customer effort predicted it best. 22% of
  repeat calls came from related downstream issues.[^dixon]
- **AI measured honestly.** An AI assistant for human agents raised issues resolved per hour by 15%
  on average, and about 30% for newer agents.[^brynjolfsson] For autonomous AI agents, report the
  share of all conversations resolved without a person, not the vendor's resolution rate.[^finmetrics]

Top failure modes:

- [Support load with no tiers](../failure-modes/untiered-support-load.md)
- [Health score not validated](../failure-modes/health-score-not-validated.md), when ticket counts feed it untested
- [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- [Contact only at renewal](../failure-modes/contact-only-at-renewal.md), when support is the only touchpoint

Ownership: the support lead runs the queue. [Customer success operations](../roles/customer-success-operations.md)
owns tiers, reporting and the feed into health. The [CRM administrator](../roles/crm-administrator.md)
owns the case object, account matching and routing.

Stage: [Delivery and customer success](../stages/delivery-customer-success.md).

## Scope

Ticket tooling and the account link, support tiers and response targets, ticket load by tier and
self-serve help, satisfaction and effort measures, support signals into health and product,
escalation to the customer success manager (CSM), and AI in support. A ticket (or case) is one
customer request, from first message to resolution. Onboarding is on
[Onboarding and implementation](onboarding-implementation.md); health scores and check-ins on
[Customer success](customer-success.md); access set-up on [Closed-won handoff](closed-won-handoff.md).

## Operator view

- Support ran either on the CRM's case object or on a dedicated help-desk tool. Either way, tickets were tied to the customer's account.[^operator]
- At one B2B software company, the enterprise tier was about the top 20% of clients and about 70% of revenue, and raised about 25% of tickets. The lowest tier, about half of all clients, raised about 55% of tickets.[^operator]
- That company's fix was to build an FAQ and a self-serve knowledge base, and to improve onboarding so lower-tier clients could answer their own questions. The support time this freed went into a white-glove service for enterprise clients.[^operator]
- The customer metrics the operator watched included CSAT or NPS and ticket volume, next to retention, logo churn, time to value and adoption.[^operator]
- At a B2B software company, willingness to recommend was one input to the health score.[^operator]
- The CSM held regular check-ins with each account, and extra check-ins were triggered when usage or health fell. Support signals are one way that fall shows up.[^operator]

These are one operator's experience, not research.[^operator]

## What good looks like by segment

Only segments where practice really differs are listed. Response-time benchmarks by company size are
on [First response time](../metrics/first-response-time.md).

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [SMB](../segments/smb.md), [Transactional](../segments/transactional.md) | Many small accounts; CS coverage pooled.[^tunguz] Klarna's AI assistant handled about two-thirds of service chats in its first month.[^klarna] | Self-serve help first, with a published target per plan.[^phsupport][^operator] | Small accounts raise most tickets and take the time enterprise accounts need.[^operator] |
| [Enterprise](../segments/enterprise.md) | Few accounts carry most revenue; at one public company about 590 customers were about 72% of run-rate revenue.[^datadog] | The fastest target, a named contact, open issues visible to the CSM.[^phsupport][^gltransition] | The CSM learns of an outage from the customer.[^operator] |
| [PLG](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md) | Self-serve handles smaller accounts and sales large deals.[^tcpls] | Targets rise with the paid plan; free users lean on docs and community.[^phsupport] | Free users share a queue with paying enterprise customers.[^phsupport] |
| [Usage-based](../segments/usage-based.md) | Customers control when they consume, and usage swings.[^snowflake] | Billing and usage questions are tagged and passed to the CSM.[^unsourced] | Bill-shock tickets handled one by one.[^unsourced] |
| [API product](../segments/api-product.md) | Developers adopt through self-service and don't want sales calls.[^twilio][^decibel] | Docs and code samples answer most questions; technical escalations can go to sales engineers.[^twilio][^naase] | Integration tickets bounce between support and engineering.[^unsourced] |
| [Complex deal](../segments/complex-deal.md) | Contracts can promise custom response times or named contacts.[^gltransition] | Contracted support terms are in the handoff and on the account.[^gltransition] | Support learns of a custom service level when the customer quotes it.[^unsourced] |
| [Sensitive data](../segments/sensitive-data.md) | Support staff may see customer data, and security questions continue after the sale.[^gdpr][^glassure] | Support works only on documented instructions; security questions go first to self-service trust material.[^gdpr][^glassure] | Customer data pasted into tickets with no access rule.[^gdpr] |

### Decide whether a support pilot is ready to expand

Assign an accountable Support Operations lead to verify ticket eligibility, routing and
follow-up coverage, and a Finance or Operations lead to sign off on the break-even calculation
if cost is part of the decision. The Support lead owns the decision and the rollback. Measure
repeat contacts and actual resolution over the same follow-up window and preserve human SLA
coverage, including unanswered tickets whose deadline passed. Set an outcome, a comparable
control or baseline, a minimum evidence threshold based on decision risk or desired precision,
and a review date before expansion. Hold the current scope when the cohort is immature, the
comparison is inconclusive, or a blocking owner has yet to sign off.[^unsourced]

## Practices

### Support tooling and the account link

Support work sits either in the CRM's own case object, next to accounts and opportunities, or in a
separate help-desk tool that syncs with the CRM. Either works if every ticket is tied to the right
account.[^operator]

The link matters most. Without it, nobody can count tickets per account, put ticket data into the
health score, or route an enterprise ticket ahead of a free user's.[^glhealth] Routing tools can
assign cases as they do leads, and ticket workflows have their own distribution options.[^leandata][^hsrotate]
A separate ticket pipeline only makes sense when the ticket process has different stages.[^hspipes]
AI agents need help content in one place: Salesforce's own support agent ingested nearly 740,000
pieces, and the company calls data quality the biggest success factor.[^agentforce]

**What good looks like**

- Every ticket has an account; the share with none is reported and near zero.[^operator]
- The account's plan, tier and CSM are visible on the ticket, and ticket counts show on the
  account.[^glhealth]
- Tickets are assigned by rule, and only to active staff.[^hsrotate][^leandata]
- Help content is one maintained source read by people and AI agents.[^agentforce]

**Common issues, root causes and fixes**

- **Tickets with no account:** the help desk matches by sender email and new contacts aren't in the
  CRM. Fix: match on email domain as a fallback and review unmatched tickets daily.[^unsourced]
- **Two sources of truth.** Fix: the CRM account is the master; the help desk reads plan and tier
  from it.[^operator]
- **Tickets assigned to people who have left.** Fix: assign by rule to active users and reassign on
  a schedule.[^hsrotate][^leandata]
- **Support can't see the tier.** Fix: write plan and tier to the account at close, in the
  [closed-won handoff](closed-won-handoff.md).[^gltransition]

**Metrics teams usually watch**

- Share of tickets linked to an account, monthly.[^operator]
- [Tickets per account by tier](../metrics/tickets-per-account-by-tier.md), which needs the link.

### Support tiers and response targets by plan

A support tier sets how fast and how deeply a customer is helped; most firms tie it to the plan.[^phsupport]
PostHog's published targets run from 72 hours on pay-as-you-go to 8 hours for enterprise, on working
days.[^phsupport] A first response is the first human reply, not an automatic acknowledgement.[^phsupport]
Fast medians on a help-desk platform and slower contractual targets are different things; the
Freshworks figures by company size and channel are on [First response time](../metrics/first-response-time.md).[^freshworks]

| Tier | Typical promise | Who gives it |
|---|---|---|
| Self-serve or free | Docs, community, slow or no target.[^phsupport] | Help centre and community.[^phsupport] |
| Paid standard | A published target in working hours.[^phsupport] | Pooled support queue.[^phsupport] |
| Enterprise | The fastest target, a named contact, escalation to the CSM.[^phsupport][^operator] | Senior support, often with the CSM.[^operator] |

**What good looks like**

- Each plan has a written first-response target, and the queue sorts by it.[^phsupport]
- Response time and share within target are reported per tier, not as one average.[^freshworks]
- Custom contract terms are recorded on the account and drive its target.[^gltransition]

**Common issues, root causes and fixes**

- **One queue, first in, first out.** Fix: sort by tier and target; see
  [Support load with no tiers](../failure-modes/untiered-support-load.md).[^operator]
- **Targets met on paper:** an automatic reply stops the clock. Fix: count only the first human
  reply.[^unsourced]
- **Missed targets never reviewed.** Fix: a weekly report of breaches by tier, with an owner. GitLab
  reports its deal-desk case target this way, misses included.[^glkpi]

**Metrics teams usually watch**

- [First response time](../metrics/first-response-time.md), by tier, against target.[^phsupport]
- Share within target and resolution time, by tier and ticket type.[^freshworks]

### Ticket concentration by customer tier and the self-serve fix

Ticket load rarely matches revenue. In one company the operator worked at:[^operator]

| Tier | Share of clients | Share of revenue | Share of tickets |
|---|---|---|---|
| Enterprise | about 20% | about 70% | about 25% |
| Lowest tier | about 50% | under 30% | about 55% |

Per unit of revenue, the lowest tier raised several times more tickets.[^operator] The fix had three
parts:[^operator]

1. **An FAQ and self-serve knowledge base** built from the most common ticket topics.
2. **Better onboarding**, so new low-tier customers learned the product before they got stuck.
   Failed onboarding is one of the top two causes of churn in one practitioner's view.[^skok]
3. **White-glove service for enterprise**, paid for by the support time the first two freed.

This mirrors CSM coverage: high-touch for large contracts, pooled for small ones.[^csmratio][^tunguz]

Self-serve must be judged on full resolution. In a 2024 Gartner survey reported by CX Today, only 14%
of service issues were fully resolved in self-service, and 43% of customers could not find relevant
content.[^gartner] In an older study, 57% of inbound calls came from customers who had tried the
website first.[^dixon] Vendor "deflection" rates above 80% use the vendor's own definition, so they
are not comparable with full resolution.[^freshworks][^finmetrics]

**What good looks like**

- Ticket share and revenue share are reported side by side per tier, each quarter.[^operator]
- Onboarding content changes when a topic keeps coming up from new customers.[^operator]
- Time freed by self-serve is assigned to a named enterprise service.[^operator]
- Self-serve is judged on full resolution and repeat contacts, not tickets avoided.[^gartner][^dixon]

**Common issues, root causes and fixes**

- **Low tiers consume the queue:** nobody compares tickets with revenue. Fix: the side-by-side report;
  see [Support load with no tiers](../failure-modes/untiered-support-load.md).[^operator]
- **Articles nobody finds.** Fix: write them from top ticket topics and link them in replies.[^gartner]
- **Onboarding gaps reach support.** Fix: success criteria at kickoff; see
  [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md).[^operator]

**Metrics teams usually watch**

- [Tickets per account by tier](../metrics/tickets-per-account-by-tier.md), with ticket share against revenue share.[^operator]
- Tickets per new account in its first 90 days, as an onboarding signal.[^unsourced]

### Satisfaction and effort measures

CSAT (customer satisfaction score) asks about one interaction, usually after a ticket closes; one
company surveys once a ticket has been resolved for at least a day.[^phsupport] NPS (net promoter
score) asks whether the customer would recommend the company, so it measures the
relationship.[^dixon] The operator watched CSAT or NPS, and one company used willingness to recommend
as a health input.[^operator]

The strongest evidence on what to measure comes from a study of more than 75,000 people who
contacted service by phone or self-service:[^dixon]

- Satisfaction and loyalty barely related: 20% of satisfied customers intended to leave, and 28% of
  dissatisfied customers intended to stay.
- CSAT predicted loyalty poorly, NPS better, and a Customer Effort Score (how hard it was to get the
  issue handled, rated 1–5) best.
- 81% of high-effort customers intended to spread negative word of mouth.
- 22% of repeat calls came from downstream issues linked to the first one, even when it was
  "resolved" first time.

The study is vendor-adjacent (its authors' firm sold the effort method), and mixes consumer and
business service.[^dixon] Satisfaction benchmarks are on
[Customer satisfaction score](../metrics/customer-satisfaction-score.md). One investor holds that
NPS is of little use as a CS measure.[^lemkin13]

**What good looks like**

- A survey goes out on every resolved ticket, after a set delay, with the response rate reported.[^phsupport]
- An effort question or a repeat-contact rate sits next to CSAT.[^dixon]
- AI-handled and human-handled conversations get the same survey; Klarna reported parity.[^klarna]
- Low scores and repeat contacts on one account go to the CSM.[^operator]

**Common issues, root causes and fixes**

- **Low response rates:** surveys go out too soon or too often. Fix: one survey per resolved ticket,
  after a delay.[^phsupport]
- **"Resolved" tickets that come back.** Fix: track repeat contacts within a set window and fix the
  downstream issue, not just the ticket.[^dixon]
- **NPS treated as a support score.** Fix: send it to CS with the account's ticket history.[^dixon][^operator]

**Metrics teams usually watch**

- [Customer satisfaction score](../metrics/customer-satisfaction-score.md), by tier and ticket type.[^phsupport]
- Repeat-contact rate and an effort score.[^dixon]

### Support signals in health scores and product feedback

Tickets show where customers struggle, so the health score and the product team both need them.[^glhealth]
GitLab counts support tickets in its score: 1–5 a month green, 5–15 yellow, more than 15
red.[^glhealth] The operator's companies built scores from usage, adoption, engagement and, in one
case, willingness to recommend, and checked weights against churn.[^operator]

Ticket count is ambiguous. A rise can mean trouble or deeper use, and silence can mean the customer
stopped using the product. In a practitioner's simulation, ticket count scored an AUC of 0.434
(worse than a coin toss), so test its direction before weighting it.[^hackernoon] Churn was only
weakly predictable in one study even with usage data, and published scores give no proof they work.[^sanchez][^glhealth][^phhealth]
Method is in the [Customer health score spec](../templates/customer-health-score-spec.md).

**What good looks like**

- Ticket counts per account flow into the health score with written thresholds.[^glhealth]
- The ticket input's weight and direction have been tested against churn.[^operator][^hackernoon]
- Bugs and feature requests carry a tag and an account, so product can rank them by revenue.[^unsourced]

**Common issues, root causes and fixes**

- **Tickets left out of health.** Fix: sync counts and open escalations to the account.[^glhealth]
- **Raw counts over-weighted:** big accounts have more users. Fix: normalise by users or revenue, and
  test against churn.[^operator][^hackernoon]
- **Feature requests lost in ticket text.** Fix: a required tag on close.[^unsourced]

**Metrics teams usually watch**

- [Tickets per account by tier](../metrics/tickets-per-account-by-tier.md), as a health input.[^glhealth]
- [Health score churn lift](../metrics/health-score-churn-lift.md), to test whether the ticket input helps.[^hackernoon]

### Escalation to the CSM

Support fixes tickets; the CSM owns the account. An escalation is where a ticket becomes an account
problem. At the operator's companies the CSM held regular check-ins and added more when usage or
health fell.[^operator] The handoff into CS lists open support issues as account context.[^gltransition]
Many sales engineers also help with post-sale support, so technical escalations may go to them.[^naase]

Typical triggers: a ticket past its target on an enterprise account; several tickets in a short
time or one severe outage; a low score;[^unsourced] and a question that is really commercial (more
seats, a renewal, a cancellation), which went to the CSM because CSMs owned expansion and renewal in
the operator's model.[^operator]

Salesforce's own support agent hands about 4% of questions to a human and reviews those handoffs to
find gaps in help content.[^agentforce] Intercom does not charge for its AI agent when the customer
asks for a person.[^finprice]

**What good looks like**

- Escalation triggers are written down and fire as tasks to the CSM; each closes with an outcome.[^operator]
- The CSM sees open tickets before every check-in.[^operator]
- Commercial questions in tickets reach the account owner the same day.[^operator]

**Common issues, root causes and fixes**

- **CSM learns of problems from the customer.** Fix: automatic escalation rules on tier and ticket
  volume.[^operator]
- **Customers repeat their story.** Fix: show the account's history on every ticket; see
  [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md).[^murphy]
- **Support is the only touchpoint.** Fix: a regular CSM cadence; see
  [Contact only at renewal](../failure-modes/contact-only-at-renewal.md).[^operator][^glcadence]

**Metrics teams usually watch**

- Escalations per account and time from trigger to CSM contact.[^operator]
- [Gross revenue retention](../metrics/gross-revenue-retention.md) of escalated accounts against others.[^unsourced]

### AI in support: assisted agents and automated resolution

Two kinds of AI need different measures.

**Assistants for human agents.** The best independent evidence is a field study of 5,172 support
agents at one software firm, given a chat assistant that suggested replies.[^brynjolfsson]

- Issues resolved per hour rose 15% on average, and about 30% for less-skilled and newer agents.
  The most experienced agents gained little and saw small quality falls.
- Customer requests to speak to a manager fell almost 25%.
- Attrition among agents under six months' tenure fell about 40%.
- Agents followed suggestions about 35% of the time.

It is one firm's outsourced chat support, and it says nothing about AI that answers customers on its
own.[^brynjolfsson] So assistants pay off most for new hires and rare problems.

**Autonomous AI agents.** Vendors define "resolution" and "deflection" in ways that aren't
comparable.[^finmetrics][^gartner] Intercom's definitions show the trap:[^finmetrics]

- **Involvement rate** = conversations the AI took part in ÷ all conversations.
- **Resolution rate** = conversations it resolved ÷ conversations it took part in.
- **Automation rate** = involvement rate × resolution rate: the share of all conversations resolved
  without a person.

When Intercom removed "constrained" conversations from the involvement count, its example resolution
rate rose from 33% to 50% while the automation rate did not change.[^finmetrics] Compare tools on
automation rate.

| Company or cohort | Type/lens | Number | Source |
|---|---|---|---|
| Klarna | Fintech, company release | First month: 2.3M conversations, about two-thirds of service chats, work of about 700 agents; resolution time from 11 minutes to under 2; repeat inquiries down 25%; CSAT on par | Klarna[^klarna] |
| Salesforce (own help site) | Enterprise software, company blog | More than 84% resolved by its agent; about 4% handed to a human | Salesforce[^agentforce] |
| Intercom Fin customers | Vendor-reported | Average resolution rate 76% (Intercom's definition); $0.99 per outcome | Intercom[^fin][^finprice] |
| Sierra | AI agent vendor, CEO interview | Charges per issue resolved without a human; cites customers moving automated resolution from 65% to 75% | Lenny's Podcast[^sierra] |
| Service leaders | Vendor survey, 2026 | 82% invested in AI for service; 10% report mature deployment | Intercom[^intercomcs] |

**What good looks like**

- Autonomous AI is reported as automation rate over all conversations, with repeat contacts and
  CSAT beside it.[^finmetrics][^klarna]
- Assistant rollouts are judged on resolutions per hour and quality, split by agent tenure.[^brynjolfsson]
- A person is always reachable, and handoffs are reviewed for content gaps.[^agentforce][^finprice]
- The definition of "resolved" is written down and kept stable when the vendor changes its own.[^finmetrics]

**Common issues, root causes and fixes**

- **Inflated resolution rates:** the denominator excludes hard conversations. Fix: automation rate
  over all conversations.[^finmetrics]
- **Deflection counted as resolution:** a customer who gives up looks deflected. Fix: track repeat
  contacts; Gartner found only 14% of issues fully resolved in self-service.[^gartner][^dixon]
- **Outcome pricing grows the bill unseen.** Fix: forecast outcomes per month and watch minimum
  commitments.[^finprice][^sierra]

**Metrics teams usually watch**

- Automation rate, repeat-contact rate, and CSAT split by AI and human handling.[^finmetrics][^klarna]
- [First response time](../metrics/first-response-time.md) and resolutions per agent-hour, before and after rollout.[^klarna][^brynjolfsson]

## Metrics

- [First response time](../metrics/first-response-time.md): whether each tier gets the service its plan promises.
- [Tickets per account by tier](../metrics/tickets-per-account-by-tier.md): where support time goes against where revenue comes from.
- [Customer satisfaction score](../metrics/customer-satisfaction-score.md): the customer's view of each ticket; read with effort and repeat contacts.
- [Health score churn lift](../metrics/health-score-churn-lift.md): whether ticket data helps predict churn.
- [Time to value](../metrics/time-to-value.md): slow onboarding shows up as early tickets.
- [Gross revenue retention](../metrics/gross-revenue-retention.md) and [logo churn rate](../metrics/logo-churn-rate.md): the outcomes support protects.

## Failure modes

- [Support load with no tiers](../failure-modes/untiered-support-load.md): low-value accounts take most support time and enterprise accounts wait.
- [Health score not validated](../failure-modes/health-score-not-validated.md): ticket counts are weighted in a score nobody has tested.
- [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md): customers repeat to support what they told sales.
- [Contact only at renewal](../failure-modes/contact-only-at-renewal.md): support is the only regular touchpoint.
- [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md): new customers fill the queue with questions onboarding should have answered.
- [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md): "where is my access?" tickets after the deal closes.

## Auditor questions

- **SUP-Q01** Where do support tickets live, and how is each ticket linked to the customer's account?
  - Listen for: [Support load with no tiers](../failure-modes/untiered-support-load.md)
  - Follow-up: if "by email address", ask what share of tickets have no account.
- **SUP-Q02** What response target does each plan or tier get, and how do you know whether it is met?
  - Listen for: [Support load with no tiers](../failure-modes/untiered-support-load.md)
  - Follow-up: if there is one target for everyone, ask SUP-Q03.
- **SUP-Q03** What share of tickets comes from each customer tier, compared with that tier's share of revenue?
  - Skip if: SUP-Q01 found tickets not linked to accounts.
  - Listen for: [Support load with no tiers](../failure-modes/untiered-support-load.md)
  - Follow-up: if low tiers raise most tickets, ask SUP-Q04.
- **SUP-Q04** What do lower-tier customers use to help themselves, and how do you decide what goes into it?
  - Ask if: [SMB](../segments/smb.md), [PLG](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md), [Transactional](../segments/transactional.md), [API product](../segments/api-product.md)
  - Listen for: [Support load with no tiers](../failure-modes/untiered-support-load.md), [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md)
- **SUP-Q05** How do you measure satisfaction with support, and what happens after a low score?
  - Listen for: [Contact only at renewal](../failure-modes/contact-only-at-renewal.md)
  - Follow-up: if scores are collected but not read, ask who owns follow-up.
- **SUP-Q06** Do ticket counts or escalations feed the health score, and has anyone checked that they predict churn?
  - Listen for: [Health score not validated](../failure-modes/health-score-not-validated.md)
- **SUP-Q07** What makes support pass an account to its CSM, and how fast does the CSM hear?
  - Listen for: [Contact only at renewal](../failure-modes/contact-only-at-renewal.md), [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
  - Follow-up: if "when the customer complains", ask for the last example.
- **SUP-Q08** How do contracted support terms, such as a custom response time or named contact, reach the support team?
  - Ask if: [Enterprise](../segments/enterprise.md), [Complex deals](../segments/complex-deal.md), [Professional services](../segments/professional-services.md)
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- **SUP-Q09** What share of tickets in a new customer's first months is about access or set-up?
  - Ask if: [Data product](../segments/data-product.md), [API product](../segments/api-product.md), [Software platform](../segments/software-platform.md)
  - Listen for: [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md), [Onboarding without success criteria](../failure-modes/onboarding-without-success-criteria.md)
- **SUP-Q10** If you use AI in support, what share of all conversations does it resolve without a person, and how many of those customers come back within a week?
  - Listen for: [Support load with no tiers](../failure-modes/untiered-support-load.md)
  - Follow-up: if only a vendor "resolution rate" is known, ask for its denominator.
- **SUP-Q11** How do feature requests from tickets, calls and lost deals reach product? Can you say how many accounts, and how much ARR, are behind the top five, and which are already on a higher plan or already shipped?
  - Listen for: [Feature requests ranked by mentions](../failure-modes/feature-requests-ranked-by-mentions.md), [Gated or shipped features logged as gaps](../failure-modes/gated-or-shipped-features-logged-as-gaps.md)
  - Follow-up: if requests are counted by tickets or votes, ask who the top request's accounts are.

## Maturity rubric

| Level | What an auditor can observe |
|---|---|
| 0 | Tickets arrive in personal email or chat. Nobody can count them by account.[^unsourced] |
| 1 | A shared inbox or help desk exists, but many tickets have no account, and there is one queue for everyone.[^unsourced] |
| 2 | Tickets are linked to accounts. Each plan has a response target, and first response time is reported by tier.[^phsupport] |
| 3 | Ticket share is compared with revenue share per tier. A knowledge base is built from top ticket topics, CSAT is collected on resolved tickets, and ticket counts feed the health score.[^operator][^glhealth][^phsupport] |
| 4 | Escalation rules alert the CSM automatically. The ticket input to the health score has been tested against churn. Repeat contacts or effort are measured beside CSAT, and AI is reported on automation rate. Freed support time funds a named enterprise service.[^operator][^dixon][^finmetrics] |

## Handoffs

- **SUP-H01** Support to customer success: the account escalation.
  - Direction: support → [Customer success](customer-success.md).
  - Trigger: an escalation rule fires (target breached on a high-tier account, repeated tickets, a severe incident, a low score), or a ticket is really commercial.[^operator]
  - Owner: the support lead raises it; the CSM owns the follow-up.[^operator]
  - Data that must travel: account, tier, ticket history, the issue and its business impact, satisfaction scores, and any commercial request.[^gltransition]
  - Service level: same business day for enterprise accounts.[^unsourced]
  - Failure signal: the CSM hears of an issue from the customer first; upgrade or cancel requests sit in the support queue.[^operator]
- **SUP-H02** Support to the health score: ticket and satisfaction data.
  - Direction: support → the health score kept by customer success.
  - Trigger: continuous sync, at least daily.[^unsourced]
  - Owner: RevOps owns the data feed; CS owns the score.[^unsourced]
  - Data that must travel: tickets per account per month, open escalations, CSAT and NPS responses.[^glhealth][^operator]
  - Service level: the score uses data no older than a day.[^unsourced]
  - Failure signal: accounts scored green while they have many open tickets.[^glhealth]
- **SUP-H03** Support to product: bugs and feature requests.
  - Direction: support → product and engineering.
  - Trigger: a ticket tagged as a bug or a feature request.[^unsourced]
  - Owner: the support lead; a named product owner on the receiving side.[^unsourced]
  - Data that must travel: description, account, account revenue and tier, number of accounts affected.[^unsourced]
  - Service level: bugs by severity; feature requests reviewed monthly.[^unsourced]
  - Failure signal: the same bug reported by many accounts with no product ticket.[^unsourced]
- **SUP-H04** Closed won and onboarding to support: the entitlement and tier record.
  - Direction: [Closed-won handoff](closed-won-handoff.md) and [Onboarding and implementation](onboarding-implementation.md) → support.
  - Trigger: closed won, and again at go-live.[^gltransition]
  - Owner: RevOps owns the data; support owns using it.[^unsourced]
  - Data that must travel: plan, support tier, any contracted support terms, named contacts, CSM, open issues from the sales and onboarding phase.[^gltransition]
  - Service level: in place before the customer's first ticket.[^unsourced]
  - Failure signal: tickets from new customers with no tier or no account.[^operator]

## Evidence gaps

- No sourced benchmark for how ticket volume splits by tier; the 20/70/25 and 50/55 split is one
  operator's example.[^operator]
- First-response and satisfaction benchmarks come from one support-software vendor whose sample
  includes consumer firms; there is no B2B benchmark by tier.[^freshworks]
- The effort research is from 2010, mixes consumer and business service, and comes from a firm that
  sold the method.[^dixon]
- The assisted-agent evidence is one firm; no independent study compares autonomous AI agents on
  automation rate.[^brynjolfsson][^klarna][^agentforce][^finmetrics]
- No source measures how much a knowledge base or better onboarding cuts ticket volume, or compares
  the CRM case object with a help-desk tool.[^operator]
- No source tests whether ticket counts improve a health score; one survey links a support function
  to higher net retention only as a correlation.[^sanchez][^czrev]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^phsupport]: PostHog Handbook, "Customer support", undated.
[^freshworks]: Freshworks, "Customer service benchmark report 2026", 2026 (vendor).
[^glhealth]: GitLab Handbook, "Customer health scoring", undated.
[^phhealth]: PostHog Handbook, "Customer health tracking", undated.
[^gltransition]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
[^czrev]: ChurnZero, "2025 customer revenue leadership study", 2025-10 (vendor).
[^hsrotate]: HubSpot Knowledge Base, "Assign and rotate record owners using workflows", undated (vendor).
[^hspipes]: HubSpot Knowledge Base, "Set up and manage object pipelines", updated 2026-10-22 (vendor).
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated (vendor).
[^datadog]: Datadog, Form S-1, 2019.
[^tcpls]: "The rise of product-led sales", TechCrunch, 2023-01-25.
[^glcadence]: GitLab Handbook, "Cadence calls and executive business reviews", undated.
[^csmratio]: Gainsight, "What is the right CSM to customer ratio?", 2022-07-29 (vendor).
[^tunguz]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^naase]: NAASE, "Sales Engineering Signals 2025", 2026-02-17.
[^glassure]: GitLab Handbook, "Customer assurance activities", 2026-11-04.
[^gdpr]: Regulation (EU) 2016/679 (GDPR), Article 28, 2016.
[^twilio]: Twilio, Form S-1, 2016-10-07.
[^decibel]: Decibel, "Selling to developers and the role of technical BDRs", undated.
[^snowflake]: Snowflake, Form 10-K for fiscal 2026, 2026-03-20.
[^sanchez]: Sanchez Ramirez, doctoral thesis, chapter on churn prediction, 2026-01-30.
[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^glkpi]: GitLab Handbook, "Deal desk and order management KPIs", fiscal 2023 data.
[^murphy]: Murphy, "The handoff is where CS goes to die", 2026-03-23.
[^klarna]: Klarna, "Klarna AI assistant handles two-thirds of customer service chats in its first month", 2024-02-27.
[^fin]: Intercom, Fin AI agent homepage, undated (vendor).
[^finmetrics]: Intercom, "Update to Fin performance metrics", 2026-08-31 (vendor).
[^finprice]: Intercom, pricing page (Fin AI agent), undated (vendor).
[^agentforce]: Salesforce, "Agentforce customer support lessons learned", 2025-04-22.
[^gartner]: CX Today, "Only 1 in 7 customer service queries resolved with self-service, Gartner study finds", 2024-08-19.
[^intercomcs]: Intercom, "Customer Service Transformation Report 2026", 2026-01-28 (vendor).
[^hackernoon]: Hackernoon, "Your customer health score is probably astrology", 2026-10-27.
[^dixon]: Dixon, Freeman and Toman, "Stop trying to delight your customers", Harvard Business Review, 2010 (more than 75,000 service customers; vendor-adjacent).
[^brynjolfsson]: Brynjolfsson, Li and Raymond, "Generative AI at work", 2023 (field study, 5,172 support agents at one firm).
[^sierra]: Lenny's Podcast, interview with Bret Taylor, CEO of Sierra, 2025-07-31 (vendor CEO on his own pricing).
[^lemkin13]: Lemkin, "Customer success managers: hire early and no squishy goals", SaaStr, c. 2013 (practitioner).
