---
type: Connective Topic
title: "Handoffs"
description: "Every point where work, data or a customer passes from one area to another, with its trigger, owner and required data."
status: stable
tags: [connective]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glsdr, resource: /sources/gitlab-sales-development-sla.md }
  - { id: gldd, resource: /sources/gitlab-deal-desk.md }
  - { id: glkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: glhours, resource: /sources/gitlab-deal-desk.md }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: glattn, resource: /sources/gitlab-support-attention-requests.md }
  - { id: gltransition, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: glorder, resource: /sources/gitlab-order-processing.md }
  - { id: glrenew, resource: /sources/gitlab-csm-renewals.md }
  - { id: phsupport, resource: /sources/posthog-customer-support.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: sgops, resource: /sources/sourcegraph-handbook-ops.md }
  - { id: murphy, resource: /sources/murphy-handoff-2026.md }
  - { id: ipass, resource: /sources/starmer-ipass-nejm-2014.md }
  - { id: jc, resource: /sources/joint-commission-sea58-handoffs-2017.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
  - { id: echai, resource: /sources/echai-hybrid-comp.md }
  - { id: sharecrm, resource: /sources/sharecrm-pool-reclaim.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: glrhythm, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: a16zfde, resource: /sources/a16z-services-led-growth.md }
  - { id: biopenai, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: openaifde, resource: /sources/openai-what-fde-means-2026.md }
  - { id: tnwfde, resource: /sources/tnw-openai-jarvis-fde-2026.md }
  - { id: latent, resource: /sources/latent-space-fde-best-practices.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: mongodb, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: ddog, resource: /sources/datadog-10q-q3-2026.md }
  - { id: elastic, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: openaient, resource: /sources/openai-next-phase-enterprise-2026.md }
  - { id: sfagent1, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: sfagentsup, resource: /sources/salesforce-agentforce-support-lessons-2025.md }
  - { id: hubq3, resource: /sources/hubspot-q3-2025-earnings-call.md }
  - { id: iconiqgtm, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
x-revops-relations:
  - { rel: part_of, to: /stages/revops-operating-system.md }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "owns the handoff map, rules of engagement and service levels" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "builds routing, timers and breach dashboards for pre-sale handoffs" }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "owns post-sale handoffs: kickoff, onboarding exit, support and renewal" }
  - { rel: runs_on, to: /connective/data-model.md, note: "handoff data travels in fields, not free text" }
  - { rel: runs_on, to: /connective/systems.md, note: "routing, timers and alerts run in the systems" }
  - { rel: governed_by, to: /connective/icp-segmentation-territories.md, note: "lanes rest on segment and ownership rules" }
---

# Handoffs

## Summary

This page covers every point where work, data or a customer passes between teams, and it is the
home of service levels between teams and of breach tracking. Lead SLAs live on
[Lead lifecycle](lead-lifecycle.md); renewal ownership on
[Renewals and expansion](../areas/renewals-expansion.md).

What good looks like:

- **Each handoff is written down once,** on the page of the area it leaves, with trigger, sender,
  receiver, required data, service level and failure signal. A structured handoff programme in
  nine hospitals cut medical errors 23% without making handoffs longer, an analogy from another
  field.[^ipass]
- **The rules live where every team can find them,** kept current by RevOps and enablement, and
  every request arrives as a case on the record, not a direct message.[^operator][^glhours]
- **Targets are tiered and state their clock.** One public company's deal desk answers within 6
  business hours, resolves in 8 to 48 hours by request type and escalates at 24 hours.[^gldd]
- **Breaches are measured, alerted and escalated.** Breaches showed on CRM and BI dashboards, with
  alerts to managers.[^operator] One company aims for 95% achievement, not 100%, on support first
  response.[^glattn]
- **Agent-to-person handoffs get the same treatment.** Salesforce's support agent hands about 4%
  of conversations to a person and reviews them for knowledge gaps.[^sfagentsup]

Top failure modes: [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md),
[Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md),
[Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md),
[Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md) and
[Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).

Usually owned by the [RevOps leader](../roles/revops-leader.md), with
[sales operations](../roles/sales-operations.md) for pre-sale handoffs and
[customer success operations](../roles/customer-success-operations.md) for post-sale ones. Part of
[The RevOps operating system](../stages/revops-operating-system.md).

## Scope

What every handoff between teams has in common:

- **What a handoff is** and what must travel with it.
- **An index** of every handoff defined on the area pages. Each is defined once, on the page of the
  area it leaves; this page only links to them.
- **Rules of engagement and lanes:** which team owns which account, lead or deal type, so a handoff
  has one receiver.
- **Service levels between teams** and **tracking and escalating breaches.** This page is their
  home.
- **Handoffs between AI agents and people.**

Detail lives elsewhere. Lead stages, routing, the marketing–sales service level agreement (SLA)
and the evidence on lead response speed are on [Lead lifecycle](lead-lifecycle.md). The order
check, provisioning and kickoff are on [Closed-won handoff](../areas/closed-won-handoff.md), with
the fill-in form in [Closed-won handoff package](../templates/closed-won-handoff-package.md).
Routing rules are written up in [Lead and account routing spec](../templates/lead-account-routing-spec.md).
Renewal ownership is on [Renewals and expansion](../areas/renewals-expansion.md). Account ownership
and territories are on [ICP, segmentation and territories](icp-segmentation-territories.md).

## Operator view

From the maintainer's interviews, generalised:[^operator]

- **Breaches were tracked, not guessed.** SLA breaches showed on CRM and BI dashboards. Alerts went
  to managers by team chat and email.[^operator]
- **The rules were written down.** Rules of engagement, lanes, standard operating procedures (SOPs), SLAs, and each team's
  commitments and expectations lived in a wiki or ticketing tool. RevOps and enablement kept them
  current.[^operator]
- **Handoffs had their own dashboards.** The sales development (SDR) team tracked total handoffs to sales, how many sales
  accepted and credited, and closed won by SDR. Marketing tracked marketing qualified lead (MQL) to sales-accepted conversion.
  Customer success had an onboarding dashboard.[^operator]
- **Data products need delivery parameters.** For a data product, the closed-won record carried
  the data slice, fields, frequency and delivery method (see CWH-H02).[^operator]

The ownership lanes the maintainer used for leads at existing accounts are on
[Lead lifecycle](lead-lifecycle.md), in its operator view.[^operator]

## How it works

### What a handoff is and what must travel

A handoff is any point where work, data or a customer moves from one team to another: a lead to a
rep, a deal to the deal desk, a signed contract to order management, a new customer to onboarding,
a renewal to its owner. Each one needs five things written down:

- **Trigger:** the event that starts it, ideally a field change in the CRM, not a message.
- **Sender and receiver:** one named team on each side, and who on the receiving side must accept.
- **Data that must travel:** in structured fields, so the receiver doesn't ask the customer again.
- **Service level:** how fast the receiver acts, in business or calendar hours.
- **Failure signal:** what you would see if the handoff broke.

The strongest evidence that a standard shape helps comes from hospitals, an analogy. A structured
handoff programme across nine hospitals and 10,740 admissions cut medical errors 23% and
preventable adverse events 30%, raised the share of handoffs that included every key item, and did
not make handoffs longer.[^ipass] The US hospital accreditor asks for standardised content plus a
chance for the receiver to ask questions, face to face where possible.[^jc]

**What must travel to customer-facing teams.** The customer should arrive knowing what was promised
and what the first 30 days look like.[^murphy] One public company's pre-sales to post-sales handoff
covers the customer's objectives and success measures, stakeholders, risks, services scope and open
support issues, and it introduces the customer success manager (CSM) during technical evaluation or
proposal, before close.[^gltransition] The full list of fields is in
[Closed-won handoff package](../templates/closed-won-handoff-package.md).

**What must travel to internal teams.** Requests to the deal desk carry the reason for a discount,
the previous discount and what the company gets in return.[^glorder] One company's deal desk
targets assume the request is complete when it arrives.[^gldd]

**Implementation is part of the sale.** A YC partner calls treating implementation as the
customer's job the biggest mistake founders make in enterprise sales; at Optimizely, six-figure
customers reached renewal a year later without having run a single test.[^koomen] Forward-deployed
engineers (FDEs), engineers placed with the customer to get the product into production, now sit
at this handoff at AI labs and AI-native companies.[^a16zfde][^openaifde]

#### Examples and benchmarks

| Company or cohort | What they do or the number | Source |
|---|---|---|
| GitLab (public, sales-led) | Quarterly account reviews with AE, solutions architect, CSM and SDR, from joint success plans and one view of health, usage, billing and open opportunities. | [^glrhythm] |
| OpenAI FDE team | 39 engineers, planning 52 by end of 2025. At Morgan Stanley, 6–8 weeks of set-up plus about 4 months of pilots led to about 98% advisor adoption. | [^biopenai] |
| OpenAI, one semiconductor customer | About 15 FDEs across 10+ use cases reached production in 3–6 months. | [^openaifde] |
| OpenAI FDE incentives | No pay tied to usage; judged on reaching production and moving a business metric. | [^tnwfde] |
| AI-native apps, a16z view | Align FDE teams closely with AEs; sell services at cost; implementation leads rarely want quota. | [^a16zfde] |
| Gamma (AI-native, self-serve) | Forward-deployed staff support enterprise customers after inbound. | [^gamma] |

**Sources disagree** on how much custom work remains (about 90% removed, says OpenAI;[^openaifde]
down from about 90% to 50%, says a trade-press interview[^tnwfde]) and on whether FDEs report to
product[^latent] or align closely with AEs.[^a16zfde]

**What good looks like**

- Every handoff in the index has its five parts written down, in a standard shape.[^ipass][^jc]
- The required data is in CRM fields the receiver can see, not in call notes or chat.[^murphy]
- The receiver can question or send back an incomplete handoff,[^jc] and the clock starts only when it is complete.[^gldd]
- For customer-facing handoffs, the CSM meets the account before close.[^gltransition][^murphy]
- The implementation owner is named at close and judged on reaching production, not on activity.[^tnwfde][^koomen]

**Common issues, root causes and fixes**

- **The customer repeats themselves:** context stayed with the seller. Fix: required fields and a CSM before close. See [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md).[^murphy][^gltransition]
- **Handoffs made in chat:** no start time or acceptance. Fix: a case on the record, as one deal desk requires.[^glhours]
- **Terms agreed outside the process:** promises reach billing or CS after signature. Fix: non-standard terms in structured fields. See [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).[^glorder]
- **Sold but never implemented:** nobody owns go-live, and it shows only at renewal. Fix: an implementation owner named at close, judged on production.[^koomen][^tnwfde]

**Metrics teams usually watch**

- [SLA compliance rate](../metrics/sla-compliance-rate.md), per handoff.
- [Booking accuracy](../metrics/booking-accuracy.md): whether closed-won data passes the order check first time.[^glkpi]
- [Time to value](../metrics/time-to-value.md): whether the kickoff gets the customer to first value.[^glonb]

### Index of handoffs defined on area pages

Each handoff is defined on the page of the area it leaves. Follow the link for its trigger, owner,
data, service level and failure signal.

| Area page (where each handoff is defined) | Codes: sender (where not the area) to receiver |
|---|---|
| [CPQ and quoting](../areas/cpq-quoting.md#handoffs) | CPQ-H01 sales to CPQ (configure, price, quote); CPQ-H02 to deal desk; CPQ-H03 product to CPQ; CPQ-H04 to closed-won handoff; CPQ-H05 to billing and finance |
| [Deal desk](../areas/deal-desk.md#handoffs) | DDK-H01 sales to deal desk; DDK-H02 to custom-product desk and engineering; DDK-H03 to CPQ; DDK-H04 to procurement, security and legal; DDK-H05 to closed-won, finance and billing |
| [Procurement and security review](../areas/procurement-security-review.md#handoffs) | PSC-H01 sales to security or trust team; PSC-H02 sales or deal desk to legal; PSC-H03 legal or privacy to buyer; PSC-H04 finance or RevOps to buyer; PSC-H05 to closed-won handoff; PSC-H06 product to legal, privacy and security |
| [Closed-won handoff](../areas/closed-won-handoff.md#handoffs) | CWH-H01 to order management; CWH-H02 to delivery; CWH-H03 to billing; CWH-H04 to finance; CWH-H05 to onboarding and CS; CWH-H06 to renewals |
| [Onboarding and implementation](../areas/onboarding-implementation.md#handoffs) | ONB-H01 to ongoing CS; ONB-H02 to support; ONB-H03 to product or engineering |
| [Customer success](../areas/customer-success.md#handoffs) | CSM-H01 to renewals; CSM-H02 to expansion owner; CSM-H03 to renewals and RevOps |
| [Renewals and expansion](../areas/renewals-expansion.md#handoffs) | REN-H01 to CPQ; REN-H02 to billing; REN-H03 to forecasting; REN-H04 CS to sales |
| [Customer support](../areas/customer-support.md#handoffs) | SUP-H01 to CS; SUP-H02 to health score; SUP-H03 to product; SUP-H04 closed won and onboarding to support |
| [Marketing](../areas/marketing.md#handoffs) | MKT-H01 to business development (SDR/BDR); MKT-H02 to sales; MKT-H03 to customer success |
| [SDR and BDR](../areas/sdr-bdr.md#handoffs) | SDR-H01 to sales; SDR-H02 to marketing |
| [Sales](../areas/sales.md#handoffs) | SAL-H01 to CPQ and quoting; SAL-H02 to deal desk; SAL-H03 to procurement and security review; SAL-H04 to closed-won handoff; SAL-H05 to SDR and BDR or marketing nurture |
| [Finance and revenue recognition](../areas/finance-revenue-recognition.md#handoffs) | FIN-H01 to revenue forecasting and board reporting; FIN-H02 to planning, quotas and compensation; FIN-H03 to billing and collections; FIN-H04 to deal desk |
| [Billing and collections](../areas/billing-collections.md#handoffs) | BIL-H01 to finance and revenue recognition; BIL-H02 to customer success; BIL-H03 to renewals and expansion |

The detailed marketing → SDR → sales rules are on [Lead lifecycle](lead-lifecycle.md). Two handoff
types appear in published cases but have no area code yet: AI agent → person (see
[below](#handoffs-between-ai-agents-and-people)) and sales → forward-deployed engineering, as at
OpenAI.[^biopenai][^openaifde]

**What good looks like**

- Every handoff an auditor can name has a code on one area page, and the company can show where its own version is written down.[^unsourced]
- The chain from close has no gap: order, provisioning, billing, kickoff, support set-up and the renewal opportunity (CWH-H01 to CWH-H06).
- Every customer-facing AI agent has a written handoff to a named team.[^sfagentsup]

**Common issues, root causes and fixes**

- **No renewal opportunity at close:** the chain stops at billing. See [Renewal not created when the deal closes](../failure-modes/renewal-not-created-at-close.md).
- **Won deals never provisioned:** the delivery handoff is manual. See [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md).
- **Agent handoffs left off the map:** an agent passes customers to people with no written receiver or target. Fix: add each one with all five parts.[^unsourced]

**Metrics teams usually watch**

- [Won without provisioning](../metrics/won-without-provisioning.md): closed-won deals with no delivery record.
- [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md): how early the renewal handoff happens; one company prompts at four months.[^glrenew]

### Rules of engagement and lanes

Rules of engagement say which team owns which account, lead or deal, and what happens when two
teams both claim it. Lanes are the result: each type of work has one owner, so each handoff has one
receiver. The routing side is written up in
[Lead and account routing spec](../templates/lead-account-routing-spec.md). The main lanes:

- **New business vs existing customers.** The maintainer's lanes (another team or product to the
  account executive (AE); more of the same agreement to the CSM) are on
  [Lead lifecycle](lead-lifecycle.md).[^operator]
- **SDR vs AE.** For example, BDRs prospect only accounts no AE owns. See
  [ICP, segmentation and territories](icp-segmentation-territories.md).[^operator]
- **Renewal ownership** lives on [Renewals and expansion](../areas/renewals-expansion.md#who-owns-renewals-and-expansion),
  where the surveys on who owns renewals are compared.
- **Self-serve vs sales.** One product-led guide routes an account to sales when its daily
  product-qualified score passes a threshold (80 of 100 in its example), to CS when a buyer is
  present but the score is low, and to account-based marketing when no buyer is present.[^verna]
  If self-serve revenue lands in a rep's account, one recommendation is to credit the rep if they
  played any part, size quota to include it, and audit a sample of self-serve closures each
  quarter; it is a recommendation, not evidence of practice.[^echai]
- **Deal size lanes.** At one product-led company, contract redlines are considered only above $20k
  a year, and the customer's own paper usually only above about $200k.[^phrules]
- **Claim, hold and reclaim.** Shared-pool tools reclaim accounts with no follow-up after a set
  period, cap how many a rep holds, and warn the owner first, per one CRM vendor's
  documentation.[^sharecrm] A routing vendor documents moving records owned by people who have left
  on a schedule.[^leandata]
- **Partner lanes.** A registered partner deal follows the partner programme. In our reasoning, the
  rules must also say what happens when it collides with an inbound lead; no source read covers
  collision rules.[^unsourced]

In the maintainer's experience the rules sat in a wiki or ticketing tool, kept by RevOps and
enablement.[^operator] Where the written lanes and the CRM routing disagree, the routing is what
actually happens, so a reasonable default is to check one against the other each quarter.[^unsourced]

#### Examples and benchmarks

| Company or cohort | Lane rule or number | Source |
|---|---|---|
| AEs, Bridge Group 2026 (survey) | Below about $25,000 average deal size, the AE and CS roles tend to merge. | [^bridgeae] |
| B2B companies, Ebsta and Pavilion 2025 (vendor-run) | 45–46% moved to full-cycle sellers who prospect, close and grow. | [^ebstagtm] |
| Rippling | At about 15 products, added product AEs who co-sell with new-logo reps. A product gets its own team only with a different buyer, economics that justify it and a later purchase moment. | [^rippling] |
| Snowflake; MongoDB | Developers self-serve, executives buy through direct sales; self-serve pays monthly on usage, sales-sold customers sign annual contracts. | [^snowflake][^mongodb] |
| Datadog; Elastic; Confluent | Customers expand self-service (Datadog: about 70% of revenue growth from existing customers), sign up through cloud marketplaces (Elastic) or draw down cloud commits there (Confluent). | [^ddog][^elastic][^cflt] |
| OpenAI | Consultancies and cloud and data platforms form a partner lane. | [^openaient] |
| Gamma | Sales began as clean-up of unanswered inbound from teams, so the sales lane is what self-serve leaves behind. | [^gamma] |

**What good looks like**

- A written rule of engagement covers new business, expansion, renewal, partner and self-serve deals, with one owner each.[^operator]
- Every ownership rule has a cap and an expiry, and records of leavers are moved on a schedule.[^sharecrm][^leandata]
- Self-serve and sales lanes split by buyer and contract type, with a credit rule.[^snowflake][^mongodb][^echai]
- Product overlays are added only when a product passes Rippling's three tests.[^rippling]

**Common issues, root causes and fixes**

- **Expansion fought over or missed:** nobody decided whether sales or CS owns upsell. See [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md).
- **Customer leads in the new-business queue:** leads weren't matched to their account first. See [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md).
- **Accounts held but not worked:** ownership has no cap or expiry. Fix: reclaim after a set period with a warning. See [Accounts held but not worked](../failure-modes/idle-owned-accounts.md).[^sharecrm]
- **Self-serve and sales collide in one account:** a developer team self-serves while an AE works the executive. Fix: lanes by buyer and contract, with a credit rule.[^snowflake][^echai]

**Metrics teams usually watch**

- [Lead reassignment rate](../metrics/lead-reassignment-rate.md): leads moved because the first owner was wrong.
- [Idle owned account rate](../metrics/idle-owned-account-rate.md): accounts with an owner but no recent activity.

### Service levels between teams

This page is the home of service levels between teams. A service level is a written target for how
fast the receiving team acts. The figures below are each one company's own targets, not benchmarks.

| Handoff | Target | Source |
|---|---|---|
| Lead first touch and MQL accept or dispute | one public company targets 2 working hours for a new MQL; other lead targets and templates are on [Lead lifecycle](lead-lifecycle.md) | [^glsdr] |
| SDR tasks past due | no more than 10% | same company[^glsdr] |
| Deal desk, first response | 6 business hours; escalated if unresolved at 24 hours | same company[^gldd] |
| Deal desk, resolution | 8 hours for a basic quote, up to 48 hours for complex requests | same company[^gldd] |
| Deal desk, any request | one business day | one software company, archived page[^sgops] |
| Order approval of a closing opportunity | approve or reject within 12 business hours | the large public company[^gldd] |
| Sales to CS kickoff | engage within 14 days of the start date; first value within 30 days; onboarding done in 45 | same company[^glonb] |
| Support first response | 72 hours (pay-as-you-go), 48 and 24 hours (two paid tiers), 8 hours (enterprise), weekdays | one product-led, usage-priced company[^phsupport] |
| Support escalation inside the company | first-response target missed by an hour or more | the large public company[^glattn] |

**Targets assume working hours.** One deal desk picks up complex requests submitted after about 4pm
local time the next business day, except at month and quarter end.[^glhours] So each target should
say whether it counts business or calendar hours, and in which time zone.[^glhours][^phsupport]

**What good looks like**

- Each handoff in the index has a written first-response target and, where it matters, a resolution target.[^gldd]
- The receiver can accept or dispute, not just accept; one company gives SDRs the same day to accept or dispute a qualified account.[^glsdr]
- Unresolved requests escalate at a set point, for example 24 hours on the deal desk.[^gldd]
- Targets are tiered by priority, request type or customer plan.[^glsdr][^gldd][^phsupport]

**Common issues, root causes and fixes**

- **Targets nobody can measure:** requests come by chat, so there is no start time. Fix: one request channel with a timestamp, such as a case on the opportunity.[^glhours]
- **One target for every request:** simple requests wait or complex ones always breach. Fix: separate targets by request type.[^gldd]
- **Clocks that start too early:** the request is incomplete and the receiver is blamed. Fix: targets that assume a complete request.[^gldd]

**Metrics teams usually watch**

- [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md): response and resolution on deal desk requests.[^gldd]
- [First response time](../metrics/first-response-time.md): support response by tier.[^phsupport]
- [Onboarding duration](../metrics/onboarding-duration.md): kickoff to onboarding complete.[^glonb]
- [Time to first touch](../metrics/time-to-first-touch.md): the lead handoff, defined on Lead lifecycle.

### Tracking and escalating breaches

A target nobody measures is a wish. In the maintainer's experience, breaches showed on CRM and BI
dashboards, and alerts went to managers by team chat and email.[^operator]

**Expect some breaches.** One public company aims for 95% achievement on support first response,
so some breaches are expected.[^glattn] The same company's deal desk met its 6-hour resolution
target in one quarter and missed it in another; the figures are on
[SLA compliance rate](../metrics/sla-compliance-rate.md).[^gldd][^glkpi]

**A breach needs a next step, not only a red cell:**

- **Alert** the receiving team's manager when a target is close to or past breach.[^operator]
- **Escalate** at a set point: one company escalates a support ticket an hour or more past the
  first-response target;[^glattn] its deal desk escalates requests unresolved at 24 hours.[^gldd]
- **Review** breaches by handoff in the team's regular meeting, reading a sample of breached cases,
  as Salesforce does with conversations its support agent hands to a person.[^sfagentsup]
- **Report** compliance by handoff and team on a dashboard each team can see.[^operator]

Accuracy goes with speed. The same company that targets deal-desk speed also targets 95% of
opportunities approved by finance without rejection.[^glkpi]

**What good looks like**

- Each service level has a compliance rate, reported by handoff and team on a shared dashboard.[^operator]
- Managers are alerted before or at breach, not at month end.[^operator]
- Escalation points are written down.[^glattn][^gldd]
- The compliance goal is below 100%, for example 95%.[^glattn]
- Speed targets have an accuracy partner, so the clock can't be hit by rubber-stamping.[^glkpi]

**Common issues, root causes and fixes**

- **Breaches nobody sees:** service levels are written but not measured. Fix: timestamps, a dashboard and alerts. See [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md).[^operator]
- **A 100% goal:** in our reasoning, teams then stop logging or restart the clock. Fix: a goal below 100%, as one company sets.[^glattn][^unsourced]
- **Fast but wrong:** speed improves while rejections rise downstream. Fix: track accuracy alongside speed.[^glkpi]

**Metrics teams usually watch**

- [SLA compliance rate](../metrics/sla-compliance-rate.md): share of handoffs within target.[^glattn]
- [Booking accuracy](../metrics/booking-accuracy.md): the accuracy partner for order and deal desk speed.[^glkpi]

### The evidence on lead response speed

Lead response targets and the research behind them (a 2011 study of web leads and a vendor study of
response times, both with real limits) live on [Lead lifecycle](lead-lifecycle.md), and the figures on
[Time to first touch](../metrics/time-to-first-touch.md). This page tracks the lead SLA only as one
more service level, through [SLA compliance rate](../metrics/sla-compliance-rate.md).

### Handoffs between AI agents and people

When an AI agent answers a support question, works a lead or covers a small account, the moment it
passes the customer to a person is a handoff like any other, with the same five parts. How agents
are built and governed is on [Systems](systems.md); this subsection covers only the handoff.

The trigger is that the agent can't answer, the customer asks for a person, or a rule fires.[^sfagentsup]

#### Examples and benchmarks

| Company or cohort | Handoff pattern or number | Source |
|---|---|---|
| Salesforce support agent (its own use) | Resolves more than 84%; about 4% handed to a person; handed-off conversations reviewed. | [^sfagentsup] |
| HubSpot Customer Agent | About 62% or more resolved across 6,200 customers; the rest go to people. Company-reported. | [^hubq3] |
| ICONIQ anonymised cases | A voice AI SDR handles over 90% of EMEA inbound before a person; one AI CSM covers the workload of about 20 human CSMs. | [^iconiqgtm] |
| Gamma | Inbound split between people and AI agents. | [^gamma] |
| Salesforce, staff moves | As agents took work, staff moved into professional services, forward-deployed engineering, CS and sales. | [^sfagent1] |

**What good looks like**

- Each agent has a written handoff: trigger, receiving team, data and a pick-up target for a person.[^sfagentsup]
- The human-handoff rate is tracked and kept above zero on purpose.[^sfagentsup]
- A sample of handed-off conversations is reviewed on a schedule, and each review changes the agent's knowledge or rules.[^sfagentsup]

**Common issues, root causes and fixes**

- **Handoff rate driven to zero:** handoffs are counted as failure. Fix: a target above zero and a review of handed-off cases.[^sfagentsup]
- **Agent answers from conflicting sources:** it invents an answer instead of handing off. Fix: consolidate sources and remove outdated content, as Salesforce did.[^sfagent1]
- **No owner for the handoff queue:** escalations land in a shared inbox. See [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md).

**Metrics teams usually watch**

- Human-handoff rate and resolution rate: shares passed to a person and completed by the agent alone.[^sfagentsup][^hubq3]
- Pick-up time for handed-off conversations, inside [SLA compliance rate](../metrics/sla-compliance-rate.md).

## What good looks like by segment

Only segments where handoffs really differ and a source or the operator says so.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | a YC partner says founders should own implementation[^koomen] | an implementation owner named at close[^koomen] | customers not live at renewal[^koomen] |
| [SMB](../segments/smb.md) | AE and CS roles merge below about $25,000 deal size[^bridgeae] | agent-first support with a staffed handoff[^hubq3] | agent handoff rate pushed to zero[^sfagentsup] |
| [Mid-market](../segments/mid-market.md) | separate SDR, sales and CS teams hand work to each other[^operator] | written SLAs with accept or dispute, and dashboards per team[^glsdr][^operator] | no accept-or-dispute step[^glsdr] |
| [Enterprise](../segments/enterprise.md) | long deals with many promises and stakeholders[^gltransition] | CSM introduced before close; quarterly account-team reviews[^gltransition][^glrhythm]; FDEs to production at AI labs[^biopenai] | customer repeats goals to CS[^murphy] |
| [Product-led](../segments/plg.md) | most customers never meet sales[^verna] | a product-qualified score hands accounts to sales; support tiered by plan[^verna][^phsupport] | sales contacts self-serve users with no buyer present[^verna] |
| [Services-heavy](../segments/services-heavy.md) | delivery receives scope and promises[^gltransition] | services scope in the handoff record; implementation staff aligned with AEs but not on quota[^gltransition][^a16zfde] | delivery starts without agreed scope[^gltransition] |
| [Data product](../segments/data-product.md) | delivery needs data parameters[^operator] | data slice, fields, frequency and method in the closed-won record[^operator] | the customer repeats themselves to delivery[^murphy] |

For a handoff that blocks an approval, record the sending role, the artifact and deadline, and the
receiving role's decision if it arrives late or incomplete. When the organization has no named
owner, the current decision maker assigns one before the deadline.[^unsourced]

At the review, separate preparing an input from approving the resulting decision. Give each
blocking input a responsible lead, an artifact and a deadline. Give the receiving decision maker
the authority to accept it or to hold and escalate. Apply the same check to the person who owns
the first baseline or recurring verification review.[^unsourced]

## Metrics

- [SLA compliance rate](../metrics/sla-compliance-rate.md): the share of handoffs acted on within target, across all teams; owned here.
- [Time to first touch](../metrics/time-to-first-touch.md): the lead handoff's speed.
- [MQL acceptance rate](../metrics/mql-acceptance-rate.md): whether the marketing-to-sales handoff is accepted.
- [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md): the sales-to-deal-desk handoff.
- [Booking accuracy](../metrics/booking-accuracy.md): whether the closed-won handoff passes the order check.
- [Time to value](../metrics/time-to-value.md) and [Onboarding duration](../metrics/onboarding-duration.md): whether the kickoff handoff works.
- [First response time](../metrics/first-response-time.md): the customer-to-support handoff.
- [Lead reassignment rate](../metrics/lead-reassignment-rate.md): whether lanes send work to the right owner first time.

## Failure modes

- [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md): targets exist on paper only.
- [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md): the most visible handoff failure to customers.
- [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md): a missing lane.
- [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md): lanes not built into routing.
- [Accounts held but not worked](../failure-modes/idle-owned-accounts.md): ownership with no expiry.
- [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md): the lead SLA missed.
- [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md): terms that skip the handoff.
- [Renewal not created when the deal closes](../failure-modes/renewal-not-created-at-close.md): the closed-won chain stops early.

## Auditor questions

- **HND-Q01** List the handoffs a new customer passes through from first lead to first renewal. For
  each, who sends, who receives, and where is it written down?
  - Listen for: [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md), [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- **HND-Q02** When sales hands a won deal to onboarding or CS, what information goes with it, and
  where does the receiver find it?
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- **HND-Q03** When does the CSM first meet a new customer: before or after signature?
  - Ask if: [Enterprise](../segments/enterprise.md), [Complex deals](../segments/complex-deal.md), [Services-heavy](../segments/services-heavy.md)
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- **HND-Q04** Who owns a new lead at an existing customer, an upsell, a renewal and a partner deal?
  Where are those rules written, and does the CRM routing follow them?
  - Listen for: [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md), [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md)
- **HND-Q05** How long can a rep hold an account without working it, and what happens then?
  - Listen for: [Accounts held but not worked](../failure-modes/idle-owned-accounts.md)
- **HND-Q06** How is self-serve revenue in a rep's account credited, and who decides?
  - Ask if: [Product-led growth](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md)
- **HND-Q07** What are the written response targets for leads, MQL acceptance, deal desk, order
  approval, kickoff and support? In business or calendar hours?
  - Listen for: [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md), [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md)
- **HND-Q08** What share of last month's handoffs met their target, by team? Show me the dashboard.
  - Listen for: [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md)
- **HND-Q09** What happens when a target is breached: who is alerted, when, and at what point does
  it escalate?
  - Listen for: [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md)
- **HND-Q10** How do requests reach the deal desk or order management: a case on the record, or
  chat? Are non-standard terms recorded in fields?
  - Ask if: [Complex deals](../segments/complex-deal.md), [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md)
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md)
- **HND-Q11** How fast do you actually answer a demo request today? How did you choose your lead
  response target?
  - Listen for: [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md)
- **HND-Q12** Does each speed target have an accuracy check, such as rejections downstream?
  - Listen for: [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md)
- **HND-Q13** Where does an AI agent hand customers or leads to a person? Who receives, what travels
  with it, how fast is it picked up, and what is the handoff rate?
  - Listen for: [SLA breaches not tracked](../failure-modes/sla-breaches-not-tracked.md), [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)
- **HND-Q14** Who owns getting a new customer live after signature, and how are they measured: on
  quota, on usage, or on reaching production?
  - Ask if: [Enterprise](../segments/enterprise.md), [Complex deals](../segments/complex-deal.md), [Services-heavy](../segments/services-heavy.md)
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md)

## Evidence gaps

- **Service levels:** the targets come from three companies' handbooks, one archived; no survey
  covers SLAs between internal teams, and no compliance benchmark exists for deal desk, order or
  kickoff targets in B2B.
- **Does a standard handoff help revenue teams?** The best evidence is clinical, an analogy. No B2B
  study measures handoff loss, and figures such as "50% lost per handoff" have no traceable source.
- **Lanes:** no source describes how companies split lanes in general; partner collision rules have
  no source.
- **Upstream and downstream handoffs** (marketing, SDR, sales, finance, billing) rest on research
  and reasoning, not an operator interview for those areas.
- **Agent and FDE handoffs:** the figures are company-reported (Salesforce, HubSpot, OpenAI) or
  anonymised survey cases; no source gives a pick-up target for agent-to-person handoffs.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glsdr]: GitLab Handbook, "Sales development", modified 2026-12-01.
[^gldd]: GitLab Handbook, "Deal desk" and order management service levels, modified 2026-10-12.
[^glkpi]: GitLab Handbook, "Deal desk and order management KPIs", modified 2024-08-16.
[^glhours]: GitLab Handbook, "Deal desk" support hours, modified 2026-10-12.
[^glonb]: GitLab Handbook, "CSM onboarding", undated (read 2026-12-11).
[^glattn]: GitLab Handbook, "Support ticket attention requests", modified 2026-11-05.
[^gltransition]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
[^glorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^glrenew]: GitLab Handbook, "CSM renewals", undated.
[^phsupport]: PostHog Handbook, "Customer support", undated (read 2026-12-11).
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^sgops]: Sourcegraph Handbook, deal desk and forecasting, 2024-07-02 (archived).
[^murphy]: Murphy, "The handoff is where CS goes to die", 2026-03-23.
[^ipass]: Starmer et al., "Changes in medical errors after implementation of a handoff program", New England Journal of Medicine, November 2014. Clinical research; an analogy here.
[^jc]: The Joint Commission, "Sentinel Event Alert 58: Inadequate hand-off communication", 2017-09-12. Healthcare standards body; an analogy here.
[^verna]: Elena Verna, "B2B product-led sales guide", 2023-04-14. Practitioner guide.
[^echai]: "How the best companies pay reps in a hybrid or product-led motion", undated. Recommendation.
[^sharecrm]: ShareCRM Help, "Account pool reclaim rules", undated.
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated.
[^glrhythm]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas only).
[^koomen]: Koomen, "Enterprise sales for founders", YC Library, 2024-07-08.
[^a16zfde]: Andreessen Horowitz, "Trading margin for moat" (forward-deployed engineers), 2025-06-04.
[^biopenai]: Business Insider, interview with OpenAI's head of forward-deployed engineering, 2025-11-28.
[^openaifde]: OpenAI, "What FDE means at OpenAI", 2026-10-22.
[^tnwfde]: The Next Web, interview with OpenAI's Colin Jarvis on enterprise deployment, 2026-09-23.
[^latent]: Latent Space, "The rise of the forward deployed engineer", undated.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22. Survey.
[^ebstagtm]: Ebsta and Pavilion, "GTM benchmarks 2025", 2025. Vendor-run study of CRM data plus a survey.
[^rippling]: SaaStr, Rippling's growth tactics at scale, undated.
[^snowflake]: Snowflake, Form 10-K for fiscal 2026, 2026-03-20.
[^mongodb]: MongoDB, Form 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^ddog]: Datadog, Form 10-Q for the quarter ended 2026-09-30, 2026-11-04.
[^elastic]: Elastic, Form 10-Q for the quarter ended 2026-10-31, 2026-11-20.
[^cflt]: Confluent, Form 10-K for 2025, 2026-02-11.
[^openaient]: OpenAI, "The next phase of enterprise AI", 2026-04-08.
[^sfagent1]: Salesforce, "From pilot to playbook" (first year using Agentforce), 2025-09-18. Company-reported.
[^sfagentsup]: Salesforce, "Agentforce customer support lessons learned", 2025-04-22. Company-reported.
[^hubq3]: HubSpot, Q3 2025 earnings call transcript, 2025-11-05. Company-reported product figures.
[^iconiqgtm]: ICONIQ, "Building the modern GTM org", 2026. Survey of 150+ B2B software GTM leaders.
[^gamma]: SaaStr, Gamma's CEO on reaching $100M ARR without a sales team, undated.
