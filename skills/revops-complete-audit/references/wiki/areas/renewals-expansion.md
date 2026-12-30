---
type: Funnel Area
title: "Renewals and expansion"
description: "Renewing contracts on time and growing accounts through upsell and cross-sell."
status: stable
tags: [funnel-area, renewals, expansion, retention, customer-success]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: gneiting-raftery-proper-scores, resource: /sources/gneiting-raftery-proper-scores.md }
  - { id: gitlab-renewal, resource: /sources/gitlab-csm-renewals.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: awsamend, resource: /sources/aws-marketplace-amending-agreements.md }
  - { id: glrenew, resource: /sources/gitlab-csm-renewals.md }
  - { id: glcadence, resource: /sources/gitlab-csm-cadence-ebr.md }
  - { id: glcommercial, resource: /sources/gitlab-commercial-enablement.md }
  - { id: gljobs, resource: /sources/gitlab-sales-job-families.md }
  - { id: tsia, resource: /sources/tsia-renewal-ownership-2020.md }
  - { id: cz23, resource: /sources/churnzero-cs-leadership-2023.md }
  - { id: cz25, resource: /sources/churnzero-revenue-leadership-2025.md }
  - { id: gsindex, resource: /sources/gainsight-cs-index-2023.md }
  - { id: lemkin, resource: /sources/saastr-sales-renewals.md }
  - { id: coop, resource: /sources/revopscoop-who-owns-renewals-2025.md }
  - { id: berner, resource: /sources/firstround-berner-cs-2024.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
  - { id: dietrich, resource: /sources/lenny-dietrich-atlassian-2023.md }
  - { id: degnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: kellogg, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: kellogg2, resource: /sources/saastr-kellogg-churn-is-dead.md }
  - { id: ascarza, resource: /sources/ascarza-retention-futility-2018.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: czforecast, resource: /sources/churnzero-renewal-forecast.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: hspipes, resource: /sources/hubspot-object-pipelines.md }
  - { id: forrester, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: meddiccnrr, resource: /sources/meddicc-nrr-use-case.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: sanchez, resource: /sources/sanchez-ramirez-churn-2026.md }
  - { id: murphy, resource: /sources/murphy-handoff-2026.md }
  - { id: tunguzcs, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: benchmarkit, resource: /sources/benchmarkit-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snowcall, resource: /sources/snowflake-q1-fy2026-call.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: a16zpod, resource: /sources/a16z-usage-predictable-revenue.md }
  - { id: a16zcomp, resource: /sources/a16z-usage-based-comp-2024.md }
  - { id: poyar, resource: /sources/poyar-usage-comp-2021.md }
  - { id: phcontracts, resource: /sources/posthog-managing-contracts.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: phsales, resource: /sources/posthog-sales-handbook.md }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: zoom, resource: /sources/zoom-s1-2019.md }
  - { id: tunguzcomp, resource: /sources/tunguz-renewal-comp-2016.md }
  - { id: captivate, resource: /sources/captivateiq-clawbacks-2025.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: iconiqgtm, resource: /sources/iconiq-gtm-2026.md }
  - { id: snow10q, resource: /sources/snowflake-10q-q3-fy27.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: mongo10q, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: cfltcall, resource: /sources/cflt-q3-2025-call.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: zoom10k, resource: /sources/zm-10k-fy2026.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: atlassian, resource: /sources/atlassian-10k-fy2026.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: a16zret, resource: /sources/a16z-ai-retention-2025.md }
x-revops-relations:
  - { rel: part_of, to: /stages/renewal-expansion.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "renewal process, fields and churn codes; the renewal itself is run by CSMs, a renewals team or account managers" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "ownership lanes, retention definitions and reporting, especially where no CS operations role exists" }
  - { rel: owned_by, to: /roles/compensation-analyst.md, note: "renewal and expansion pay rules" }
  - { rel: governed_by, to: /connective/gtm-planning-quotas.md }
  - { rel: reviewed_in, to: /connective/revenue-forecasting.md }
  - { rel: hands_off_to, to: /areas/cpq-quoting.md, note: "REN-H01: renewal and expansion quotes: prior price, quantities or commitment, uplift" }
  - { rel: hands_off_to, to: /areas/billing-collections.md, note: "REN-H02: renewed terms, new commitments or credit grants, uplifts and cancellations" }
  - { rel: governed_by, to: /connective/pipeline-management.md }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
---

# Renewals and expansion

## Summary

How a company keeps and grows revenue from customers it already has: when renewal work starts, who owns renewals and expansion, how the renewal record is created and closed, how churn is classified, and how usage contracts renew. This page is the home of the rule on **renewal ownership**; other pages link here.

What good looks like:

- **A renewal record exists from day one.** Closing a new-business deal creates the renewal opportunity at once, by automation; an upsell updates it the same day.[^operator][^sfben] The record keeps the original due date and the renewable amount apart from the close date and new amount.[^gainsight]
- **Work starts at a written point.** In the operator's teams that was 120 days before renewal, earlier for at-risk accounts, after regular contact every two to three weeks through the term.[^operator] One public company prompts planning four months out and contacts the customer ten weeks out.[^glrenew]
- **Owners are written down.** Who owns renewal, upsell, cross-sell and net-new is a rule, by segment. Surveys disagree on the usual owner, and practitioners disagree on simple renewals: one gives them to finance or operations to automate,[^lemkin] another to customer success.[^coop] Both say sales should not own simple renewals.
- **Every loss is classified.** Churn is closed lost with an outcome, an avoidable or unavoidable flag, a reason and a written explanation (operator practice).[^operator]
- **Retention is read as a set.** Gross revenue retention (GRR), net revenue retention (NRR) and logo churn are reported together, by contract size. The 2025 SaaS Capital survey medians were 91% GRR and 101% NRR.[^saascap]

Top failure modes: [Renewal not created when the deal closes](../failure-modes/renewal-not-created-at-close.md), [Renewals worked late](../failure-modes/renewals-worked-late.md), [Churn not classified](../failure-modes/churn-not-classified.md), [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md), [Contact only at renewal](../failure-modes/contact-only-at-renewal.md).

Owners: the renewal is run by CSMs, a renewals team or account managers; the process, fields and codes usually sit with [customer success operations](../roles/customer-success-operations.md) or the [RevOps leader](../roles/revops-leader.md). One public company has a separate renewals operations analyst job family.[^gljobs] Stage: [Renewal and expansion](../stages/renewal-expansion.md). Ready-to-adapt timeline and churn codes: [Renewal playbook and churn reason codes](../templates/renewal-playbook-and-churn-codes.md).

## Scope

- **Renewals:** when renewal work starts, who owns it, how the renewal opportunity is created, and how its outcome is recorded.
- **Churn:** how lost customers and downgrades are recorded and classified.
- **Expansion:** upsell (more of the same product, such as seats or a bigger commitment) and cross-sell (other products), and who runs them.
- **Usage-based renewals:** how consumption, overage and the burn-down of prepaid credits or dollar commitments change renewal timing and size.
- **Reading retention:** how GRR, NRR and logo churn are used here. Their definitions and benchmarks live on the metric pages.

It starts once the customer is live. The renewal opportunity is created at close (CWH-H06 on [Closed-won handoff](closed-won-handoff.md)). Day-to-day account health is on [Customer success](customer-success.md), renewal stage design on [Pipeline management](../connective/pipeline-management.md), and the usage forecast on [Revenue forecasting](../connective/revenue-forecasting.md).

## Operator view

From the maintainer's interviews about three B2B software companies, called Company A, Company B and Company C here.[^operator]

- **Renewal timeline:** renewal work started 120 days before the renewal date. The more at risk the account, the earlier the outreach began.[^operator]
- **Ownership:** the customer success manager (CSM) owned the renewal. In larger companies, a dedicated renewals team sitting next to RevOps owned it instead.[^operator]
- **Regular contact:** the maintainer's view is that the secret to renewals is regular contact all year, not waiting for the renewal date. CSMs held conversations every two to three weeks.[^operator]
- **Renewal opportunity at close:** when a new-business or upsell opportunity closed won, the matching renewal opportunity was created at once.[^operator]
- **Outcomes:** early renewal, automatic renewal and negotiated renewal were all marked closed won. Churn was marked closed lost with a churn outcome.[^operator]
- **Churn classification:** churn was grouped as avoidable or unavoidable, with a churn reason and a written explanation filled in by the CSM.[^operator]
- **Expansion ownership:** CSMs owned all upsell, expansion and renewal; sales owned only net-new customers. The lanes were clear. The regular CSM conversations surfaced new needs and use cases, which started upsell and expansion conversations.[^operator]
- **Usage pricing:** higher consumption, overage and faster burn-down of credits made an early renewal with a higher credit limit or a bigger commitment more likely.[^operator]
- **API products:** at Company B, account health counted the number of integrations and products in use, and the usage trend and credit burn sat on the renewal record.[^operator]
- **Platforms:** module adoption was tracked, and cross-sell followed a use case the customer had already proven.[^operator]
- **Metrics watched:** GRR, NRR and logo churn, alongside time to value, adoption, CSAT or NPS, and ticket volume.[^operator]

## What good looks like by segment

Only segments where practice really differs. Retention benchmarks by segment are on [Gross revenue retention](../metrics/gross-revenue-retention.md) and [Net revenue retention](../metrics/net-revenue-retention.md).

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | CS owns renewals at 75% of companies under $5M revenue (vendor survey).[^cz23] | A named renewal owner; under about 50 customers, one account manager can hold them all.[^coop] | Pay rewards only new business, so renewals drift to operations.[^coop] |
| [SMB](../segments/smb.md), [Transactional](../segments/transactional.md), [Simple deal](../segments/simple-deal.md) | Many small, sticky renewals. | Finance or operations sends and automates renewals for high-renewal products; one founder did this past $20M ARR.[^lemkin] Only at-risk or expanding accounts get a worked opportunity.[^tunguzcs] | Sales reps handling renewals and selling less new business.[^lemkin] |
| [Mid-market](../segments/mid-market.md) | CSMs carry more accounts and meet less often.[^tunguzcs] | Work starts about 120 days out, after check-ins every few weeks.[^operator] | First renewal conversation in the final month.[^gainsight] |
| [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md) | Dedicated renewal teams or account management are more common.[^cz23] Each renewal is a deal of its own.[^meddiccnrr] | Planning four months out, customer contact ten weeks out;[^glrenew] champion and economic buyer re-confirmed.[^meddiccnrr] | The champion left months ago and nobody noticed.[^skok] |
| [Product-led](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md) | Self-serve accounts renew in billing.[^phsales] Atlassian's first sales team focused on renewals.[^dietrich] | Usage thresholds route growing accounts to a person; expansion ARR drives seller pay.[^phsales][^verna] | Self-serve and sales both claim one expansion. |
| [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [API product](../segments/api-product.md) | Customers control when they consume.[^snowflake] | Commitment burn is tracked; fast burn opens an early renewal.[^operator] | Rollover terms make renewal quotas unreachable, as at early Snowflake.[^degnan] |
| [Seat subscription](../segments/seat-subscription.md) | Renewal turns on seats and tier.[^glcommercial] | Licence use reviewed at day 270, before the quote.[^glcommercial] | Paid seats unused until cut at renewal.[^unsourced] |
| [Partner channel](../segments/partner-channel.md), [Marketplace](../segments/marketplace.md) | The partner or marketplace may hold the renewal: on AWS Marketplace, channel partners as well as the vendor can offer renewals, and an amended renewal offer doesn't auto-renew even if the original did.[^awsamend] Confluent customers draw down cloud-provider commitments through marketplaces.[^cflt] | These renewals appear in the CRM with the same outcomes as direct ones.[^unsourced] | Marketplace churn missing from retention reports.[^unsourced] |

### Public comparison: GitLab’s renewal planning prompts

GitLab documents a planning prompt before renewal and a separate customer contact milestone for renewals managers where involved.[^gitlab-renewal]

**Check to apply.** Anchor reminders to the earliest material contract or customer deadline. Review actions completed by each deadline, including missing decisions, and verify who owns the handoff.

### Proper scoring rules and the Brier score

Proper scores evaluate probability predictions against outcomes. The Brier loss for a binary event is the squared difference between predicted probability and the outcome indicator.[^gneiting-raftery-proper-scores] Predictive quality does not establish which intervention caused an outcome. A heuristic tier is not a numeric probability.[^gneiting-raftery-proper-scores]

**How to apply it.** Score probabilities captured before the intervention on later, mature cohorts. Compare Brier loss with a base-rate forecast, report coverage and show observed renewal frequency per probability band. Test targeted outreach separately.

## Practices

### Renewal timeline and regular contact

Renewal work should start at a set point before the renewal date, and earlier for accounts at risk.[^operator]

| Point before renewal | What happens | Source |
|---|---|---|
| About 120 days | Renewal work starts; earlier for at-risk accounts | operator[^operator] |
| About four months | A prompt asks the CSM to plan the renewal with the account team | one public company[^glrenew] |
| Day 270 of an annual term (about 95 days) | A call reviews licence use, sentiment, product use, other products and the proposed seats and tier | the same company's smaller-account team[^glcommercial] |
| About ten weeks | A renewals manager, where involved, contacts the customer | one public company[^glrenew] |

The four-month and ten-week points at the same company are different events: internal planning, then first customer contact.[^glrenew] They aren't competing start dates. The [renewal playbook](../templates/renewal-playbook-and-churn-codes.md) lays out a fuller timeline.

The maintainer's view is that regular contact through the year matters more than the start date.[^operator] One public company holds cadence calls weekly during onboarding and at least every two weeks after.[^glcadence] One investor suggests business reviews quarterly for high-touch accounts and twice a year for mid-market.[^tunguzcs] A customer-success consultant warns that renewals can be at risk from the first weeks, when context is lost at the sales handoff.[^murphy]

Contract length sets how often renewals happen: ServiceNow's run three years, with a 98% renewal rate in 2023–2025.[^servicenow] Multi-year terms retained better in one survey (see [Gross revenue retention](../metrics/gross-revenue-retention.md)).[^saascap]

**What good looks like**

- A written start point for renewal work exists (for example 120 days), and at-risk accounts, by health score or falling usage, start earlier.[^operator]
- Planning (internal) and first customer contact are separate dated steps.[^glrenew]
- Accounts have had contact at a written cadence through the term before renewal work starts.[^operator][^glcadence]
- **By company type:** enterprise renewals need the longest lead, such as a four-month planning point;[^glrenew] seat-based smaller accounts start around day 270;[^glcommercial] usage-priced accounts may start much earlier when consumption runs ahead of the commitment.[^operator][^snowflake]

**Common issues, root causes and fixes**

- **Renewal starts in the last month:** no written start point, and the opportunity was made by hand late. Fix: a start point by segment, with the opportunity created at close. See [Renewals worked late](../failure-modes/renewals-worked-late.md).[^gainsight][^operator]
- **Same start date for every account:** risk isn't used to set timing. Fix: start at-risk accounts earlier, driven by the health score.[^operator]
- **The customer hears from the vendor only at renewal:** no contact cadence during the term. Fix: a written cadence, more often when usage or health falls. See [Contact only at renewal](../failure-modes/contact-only-at-renewal.md).[^operator][^glcadence]

**Metrics teams usually watch**

- [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md): whether renewals start on time.[^gainsight]

### Who owns renewals and expansion

Three common owners: the CSM, a dedicated renewals team, or account executives. The surveys disagree on the shares, and none is a random sample:[^tsia][^gsindex][^cz23]

| Survey | CSM or CS | Renewal specialists | Account management | Sales | Notes |
|---|---|---|---|---|---|
| TSIA quick poll, 2020 | 28% | 52% | — | 18% | no sample size; members skew large[^tsia] |
| Gainsight index, 2023 (vendor) | 42% | — | 33% | 15% | North America; nearly 400 companies[^gsindex] |
| ChurnZero, 2023 (vendor) | 48% | rising, +5 points | — | — | CS leaders only[^cz23] |

Size changes the answer. In the 2023 ChurnZero survey, CS owned renewals at 75% of companies under $5 million revenue and 59% at $5–49 million; larger companies more often used dedicated teams or account management.[^cz23] That matches the operator's experience.[^operator]

**What practitioners recommend, side by side:**

| Question | One view | Another view |
|---|---|---|
| Who runs simple, sticky renewals? | Finance or operations sends and automates them; sales should not, because reps then sell less new business[^lemkin] | Customer success owns them; sales takes complex, high-value upsells that need sales engineers[^coop] |
| High-churn businesses | CS or a dedicated renewals team; pursue upsell outside renewal time[^lemkin] | Split ownership works only with clear roles and pay[^coop] |
| How CS is paid | KPIs such as renewal rate, expansion rate and adoption, not a renewal quota, unless CS runs renewals or there is a renewals team[^berner] | Pay CS for any sales work it takes on[^coop] |
| Product-led expansion | Expansion ARR, not the first deal, should drive seller pay[^verna] | — |

**Expansion ownership is contested.** At the operator's companies, CSMs owned all upsell, expansion and renewal, and sales owned only net-new.[^operator] Datadog described the same split at its IPO: customer success for renewals, upsell and cross-sell.[^datadog] But in vendor surveys, 43% of CS teams own expansion,[^cz23] and most respondents say CS owns renewals while sales or account management focus on expansion.[^cz25] Neither model is shown to be better. One vendor survey links a dedicated renewals function with lower NRR; its authors think renewals get formalised where risk is already high, so this is correlation only (figures on [Net revenue retention](../metrics/net-revenue-retention.md)).[^cz25] See [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md).

**Pay follows ownership.** In a 2016 survey read by an investor, about 60% of companies paid commission on renewals, at about 3% of contract value against 7–8% for new business and upsell.[^tunguzcomp] One public company paid no commission on renewals.[^zoom] Commission on expansion can be taken back if the customer churns within a set window; one commission vendor suggests 6–12 months for subscriptions.[^captivate] Snowflake's filing says pay must reward consumption growth as well as new contracts.[^snowflake] Named splits: Atlassian lands through self-serve and points sales and partners at large expanding customers;[^atlassian] HubSpot expands through low-touch in-product purchases;[^hubspot] about 70% of Datadog's Q3 2026 revenue increase came from existing customers.[^ddog10q]

**What good looks like**

- A written rule says who owns renewals, upsell, cross-sell and net-new, by segment, and the CRM's opportunity owner matches it.[^operator][^coop]
- When a renewals team exists, the CSM keeps the relationship and the health score, and the handoff between them is dated, as in the four-month and ten-week example.[^glrenew]
- Expansion found by the CSM has a clear path: the CSM runs it, or it passes to a named seller with credit rules written down.[^operator][^coop]
- The pay plan pays the owner for the outcome they control: renewal, expansion or both; one growth investor reports account executive pay now includes net dollar retention.[^berner][^a16zcomp][^iconiqgtm]
- **By company type:** small companies usually give renewals to CS; larger ones add renewal specialists or account managers.[^cz23] Usage-priced companies may pay mostly on expansion, because customers start small and grow.[^a16zcomp] PLG-first companies let self-serve carry small upgrades and point sellers at large accounts.[^atlassian][^hubspot]

**Common issues, root causes and fixes**

- **Two teams chase the same expansion:** lanes were never written down. Fix: one owner per opportunity type and segment, enforced in routing. See [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md).[^operator]
- **Renewals drift to whoever is free:** early-stage pay rewards new business only. Fix: assign renewals by name.[^coop]
- **CSMs avoid commercial conversations:** they aren't measured or paid on renewal or expansion. Fix: give them the target, or give the commercial part to a renewals team.[^berner][^cz23]
- **Renewals team works from scratch:** it starts without the CSM's context. Fix: a dated internal planning step before customer contact.[^glrenew]
- **Sellers oversell commitments ahead of usage:** paid on bookings only. Fix: pay on new commitment plus consumption above it for a set period.[^poyar] See [Comp pays the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md).

**Metrics teams usually watch**

- [Net revenue retention](../metrics/net-revenue-retention.md) and [gross revenue retention](../metrics/gross-revenue-retention.md), by owner team.[^cz25]
- Expansion as a share of new recurring revenue: 40% at the median in one 2025 survey.[^benchmarkit]

### Creating the renewal opportunity at close

When a new-business deal closes won, the matching renewal opportunity should be created at once, by automation, not by someone remembering. The operator's teams did this for new-business and upsell deals.[^operator] One practitioner design uses a flow at closed won that copies the deal into a renewal in the first stage, with a close date a year later.[^sfben] Another uses a renewal record type linked to the parent deal, with term and auto-renewal fields.[^revrenew]

When an add-on closes mid-term, either the open renewal's amount and products are updated (co-terming), or a separate renewal is created for the add-on's own term. One design uses three types (new business, co-term or add-on, renewal) and tracks expansion at product level, because add-ons can also be downgrades.[^revrenew]

Two fields only renewals need: the original due date, kept apart from the close date, so early and late renewals show; and the renewable amount, the base for renewal rates.[^gainsight] One practitioner measures CSMs against ARR available to renew at its value entering the period, including upsell signed along the way.[^kellogg] Renewal, upsell and cross-sell as opportunity types put existing customers into the demand plan.[^forrester] Create a separate renewal pipeline only when its stages differ.[^hspipes]

Filings show what the record must carry: Snowflake customers can roll over unused capacity when they buy more at renewal, so the unused balance matters;[^snowflake] MongoDB's self-serve customers pay monthly in arrears and need no worked renewal;[^mongo10q] ServiceNow signs far more agreements in its fourth quarter, so renewal dates cluster, and its attrition uses the contract value up for renewal.[^servicenow]

**What good looks like**

- Every won new-business deal has a linked renewal opportunity created the same day by automation.[^operator][^sfben]
- Every won upsell or add-on updates the renewal amount, or creates its own renewal, the same day.[^operator][^revrenew]
- Renewals carry a due date, renewable amount, term and auto-renewal flag.[^gainsight][^revrenew]
- **By company type:** seat subscriptions update seats and tier on each add-on;[^glcommercial] usage contracts carry the commitment and credit balance, including any rollover;[^snowflake] self-serve monthly plans renew in billing with no opportunity.[^mongo10q]

**Common issues, root causes and fixes**

- **No renewal until someone remembers:** no trigger at close. Fix: automatic creation at closed won. See [Renewal not created when the deal closes](../failure-modes/renewal-not-created-at-close.md).[^sfben]
- **Renewal amount ignores add-ons:** upsells don't update the open renewal. Fix: co-term add-ons onto the renewal, or give them their own.[^revrenew]
- **Early and late renewals can't be told apart:** the close date overwrote the due date. Fix: a separate due-date field.[^gainsight]

**Metrics teams usually watch**

- [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md).[^sfben]
- Share of won deals with a linked renewal created within a day; the target is all of them.[^unsourced]

### Renewal outcomes and churn classification

Every renewal ends in one of a few outcomes, and the CRM should show which. At the operator's companies, early, automatic and negotiated renewals were all closed won; churn was closed lost with a churn outcome.[^operator] A downgrade is a won renewal that still reduces gross retention, so the forecast tracks it separately.[^czforecast]

| Outcome | CRM result | Counts against GRR |
|---|---|---|
| Early renewal | closed won, due date kept[^operator][^gainsight] | no |
| Automatic renewal | closed won[^operator] | no |
| Negotiated renewal, same or higher | closed won[^operator] | no |
| Downgrade | closed won, with the lost amount recorded[^czforecast] | yes, by the amount lost |
| Churn | closed lost, with a churn outcome[^operator] | yes, in full |

**When churn counts.** One practitioner's rules: don't remove ARR on a churn notice, count it when the contract ends without renewal; a late renewal counts as renewed if the customer still uses the product and signals intent; non-payment churns when the receivable is written off, for example at 90 days.[^kellogg]

**Classifying churn.** The operator's teams grouped churn as avoidable or unavoidable, with a churn reason and a written explanation by the CSM.[^operator] This split rests on operator experience only. One practitioner names failed onboarding and losing the champion as the two most common causes, which belong on the reason list.[^skok] The code list is in the [renewal playbook](../templates/renewal-playbook-and-churn-codes.md). The rules that make loss reasons useful apply here too; see [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md).

**Using churn data.** Be modest about prediction: across nearly 4,000 annual software subscriptions, usage data raised churn prediction only slightly.[^sanchez] In field experiments on consumer subscriptions, targeting save offers by predicted response beat targeting by churn risk.[^ascarza] Most lost revenue is whole customers leaving (see [Gross revenue retention](../metrics/gross-revenue-retention.md)).[^keybanc]

**What good looks like**

- Every renewal ends closed won or closed lost; none sits open past its due date.[^operator][^kellogg]
- Every closed-lost renewal has a churn outcome, an avoidable or unavoidable flag, a reason from a list, and a written explanation by the account owner.[^operator]
- Downgrades are recorded with the amount lost.[^czforecast]
- Save plays are judged against a holdout, not only aimed at the highest-risk accounts (consumer-data evidence).[^ascarza]
- **By company type:** self-serve churn is tracked monthly, as Zoom does for its Online customers.[^zoom10k] Usage-priced customers often shrink rather than leave; Confluent names moves to in-house open-source builds among its causes of non-renewal.[^cflt] In multi-product companies, each product leader owns that product's churn.[^kellogg]

**Common issues, root causes and fixes**

- **Churn with no reason:** no required fields on lost renewals. Fix: require outcome, flag, reason and explanation. See [Churn not classified](../failure-modes/churn-not-classified.md).[^operator]
- **Reasons name outcomes, not causes** ("budget", "went with a competitor"). Fix: cause-level reasons. See [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md).[^skok]
- **Champion loss found at renewal:** nobody re-tested the relationship. Fix: re-confirm the champion and economic buyer during the term.[^meddiccnrr][^skok]
- **Churn booked on notice:** ARR removed before the contract ends. Fix: count churn at contract end.[^kellogg]

**Metrics teams usually watch**

- [Logo churn rate](../metrics/logo-churn-rate.md), split avoidable and unavoidable.[^operator]
- [Loss reason quality](../metrics/loss-reason-quality.md), on lost renewals.
- [Health score churn lift](../metrics/health-score-churn-lift.md), to check the score against real churn.[^sanchez]

### Expansion and upsell motions

Expansion is more revenue from an existing customer: upsell (more seats, a higher tier, a bigger commitment) or cross-sell (another product). How it starts, by motion:

- **CSM-led:** regular check-ins surface new needs and use cases. This was the operator's model.[^operator]
- **Usage-led:** usage and billing thresholds flag accounts for a person, as at one product-led company where the test is a realistic path to a set yearly spend.[^phsales]
- **Renewal-led:** the renewal call reviews other products of interest and the proposed seats and tier.[^glcommercial]
- **Deal-led:** each expansion is a deal of its own, with its own decision criteria and paper.[^meddiccnrr]

Expansion's share of new ARR grows with scale: 15% under $1M ARR, 34% at $5–20M and 60% above $50M in one VC-published, self-reported survey; the firm's own blog calls the middle-band figures (23%, 34%, 40%) a share of total revenue, so the base is unconfirmed (see [Expansion rate](../metrics/expansion-rate.md)).[^highalpha] Larger commitments often earn deeper discounts. One product-led company's published ladder runs from 20% at $25,000–59,000 a year to 40% at $500,000–999,000, plus 2.5% for each extra year paid upfront.[^phrules] Expansion pricing follows the same rules as new business; see [CPQ and quoting](cpq-quoting.md).

Scaled companies count customers above a spend line: 906 above $1M at Snowflake (October 2026);[^snow10q] about 4,860 above $100k ARR holding 91% of ARR at Datadog, where 41% of customers used six or more products;[^ddog10q] 1,405 above $100k at Figma, which also added AI credits to all seats in 2025.[^figma]

**What good looks like**

- Every expansion opportunity has a type (upsell or cross-sell), an owner from the written rule, and the prior amount, so only the change counts.[^revrenew]
- Expansion ideas from CSM check-ins are logged as opportunities, not left in call notes.[^operator][^unsourced]
- Usage or seat thresholds trigger a review by a person.[^phsales][^glcommercial]
- A count of customers above a spend line ($100k, $1M) is tracked each quarter.[^snow10q][^ddog10q][^figma]
- **By company type:** seat subscriptions expand through seats and tier;[^glcommercial] usage-priced companies through consumption and bigger commitments;[^snowflake] platform companies through cross-sell of more products.[^datadog][^ddog10q]

**Common issues, root causes and fixes**

- **Expansion found but not logged:** CSMs hear new needs and nothing is recorded. Fix: a step after each check-in to create an expansion opportunity.[^operator][^unsourced]
- **Expansion netted against downgrades:** one amount for the whole renewal. Fix: track add-ons and downgrades at product level.[^revrenew]
- **Expansion discounts deeper than new business:** existing customers sit outside approval rules. Fix: the same ladder and approvals.[^phrules]
- **First contract oversold:** it leaves no room to expand. Fix: pay sellers on expansion as well as the land.[^verna]

**Metrics teams usually watch**

- [Net revenue retention](../metrics/net-revenue-retention.md).[^operator]
- [Product adoption depth](../metrics/product-adoption-depth.md), as an input to cross-sell.[^operator]
- Expansion share of new recurring revenue.[^benchmarkit]

### Usage-based renewals: consumption, overage and burn-down

Under usage pricing, customers commit to an amount of consumption (prepaid credits or a dollar commitment), control when they use it, and may use more than they committed.[^snowflake]

**Fast burn means early renewal.** In the operator's experience, higher consumption, overage and faster credit burn-down made an early renewal with a bigger commitment more likely.[^operator] This rests on operator evidence. One public consumption-priced company's CFO noted that large customers buying capacity as they consumed it affected the timing of bookings.[^snowcall] Track [commitment burn rate](../metrics/commitment-burn-rate.md).

**Slow burn means risk, and rollover terms bite.** Paying sellers only on bookings can push commitments above real use, which shows up later as low burn; one investor's design pays mainly on new commitment, plus commission for 4–12 months on use above it.[^poyar] At early Snowflake, customers could roll unused consumption over by renewing for a dollar, which made renewal quotas unreachable after big lands; the renewal number was dropped.[^degnan]

**Credit rules shape the renewal.** One product-led company grants multi-year credit for the full term only if paid upfront; otherwise 12 months at a time, so the top-up conversation happens each year.[^phcontracts]

**Forecasting.** Split revenue into committed, expected consumption from customers with history, and variable consumption, and forecast expansion from usage trends rather than pipeline.[^revengine] Visibility into consumption timing is limited,[^mongodb] and investors treat usage forecasting as unsolved.[^a16zpod] One large customer can move the number, as Datadog and Confluent disclosed.[^ddog10q][^cfltcall] See [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md).

**What good looks like**

- Each usage contract's commitment, term and credit grants can be joined to metered usage.[^revengine]
- Fast burn opens an early-renewal conversation before the customer runs out; slow burn opens an adoption plan.[^operator][^unsourced]
- Overage revenue is reported apart from committed revenue.[^revengine]
- The usage window used to annualise ARR (for example 30 or 90 days, as MongoDB states) is written down and kept stable.[^mongodb]
- **By company type:** capacity and prepaid-credit contracts need burn tracking; pay-as-you-go products have no commitment to burn and are watched on consumption trend.[^phcontracts] API and data products show burn in calls or data pulled.[^operator][^unsourced]

**Common issues, root causes and fixes**

- **Customer runs out mid-term and pays overage, unhappy:** nobody watched burn. Fix: alerts on projected run-out date.[^operator][^unsourced]
- **Renewal sized on the old contract:** consumption ignored. Fix: size the renewal on trailing consumption and trend.[^revengine]
- **Rollover breaks the renewal quota:** contract terms and pay plan designed apart. Fix: model rollover in the comp plan before it ships.[^degnan]

**Metrics teams usually watch**

- [Commitment burn rate](../metrics/commitment-burn-rate.md).[^operator]
- [Net revenue retention](../metrics/net-revenue-retention.md), on a stated usage window.[^mongodb]

## Metrics

Read GRR, NRR and logo churn together: NRR can hide churn behind expansion, while GRR keeps it visible.[^czforecast] Headline: 91% median GRR and 101% median NRR in a 2025 survey of over 1,000 private companies; compare with your contract-size band, not the overall median.[^saascap] Churn computed on ARR or on the amount available to renew gives very different results, so write the definition down.[^kellogg2] AI-native cohorts are judged from month 3, not month 0.[^a16zret] All benchmarks are on the metric pages.

- [Gross revenue retention](../metrics/gross-revenue-retention.md): revenue kept from existing customers, before expansion.
- [Net revenue retention](../metrics/net-revenue-retention.md): revenue kept including expansion; shows whether existing customers grow.
- [Logo churn rate](../metrics/logo-churn-rate.md): how many customers leave, whatever their size.
- [Commitment burn rate](../metrics/commitment-burn-rate.md): whether a usage customer will run out early or end with commitment unused.
- [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md): whether renewals start early enough.
- [Loss reason quality](../metrics/loss-reason-quality.md): whether churn reasons can be learned from.
- [Health score churn lift](../metrics/health-score-churn-lift.md): whether the health score that sets renewal timing predicts churn.
- [Product adoption depth](../metrics/product-adoption-depth.md): breadth of use, an input to expansion.
- [Gross renewal rate](../metrics/gross-renewal-rate.md): renewed value against the amount up for renewal, the number the renewal forecast is judged on.
- [Expansion rate](../metrics/expansion-rate.md): upsell, cross-sell and price from the starting cohort, the part NRR adds to GRR.

## Failure modes

- [Renewal not created when the deal closes](../failure-modes/renewal-not-created-at-close.md): no trigger at close, so renewals depend on memory.
- [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md): risk found in the last month.
- [Churn not classified](../failure-modes/churn-not-classified.md): nobody can say why customers leave.
- [Contact only at renewal](../failure-modes/contact-only-at-renewal.md): the customer hears from the vendor only when money is due.
- [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md): CS and sales chase the same expansion, or neither does.
- [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md): churn reasons that name outcomes, not causes.
- [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md): consumption and early renewals surprise the forecast.
- [Comp pays the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md): renewal or commitment pay that rewards the wrong thing.

## Auditor questions

- **REN-Q01** How many days before the renewal date does renewal work start, and does it start earlier for at-risk accounts?
  - Listen for: [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md), [Contact only at renewal](../failure-modes/contact-only-at-renewal.md), [Commitments and notice dates untracked after signing](../failure-modes/commitments-and-notice-dates-untracked.md)
  - Follow-up: if "it depends on the CSM", ask for the median lead time last quarter.
- **REN-Q02** How often does someone talk to a customer between onboarding and the renewal conversation, and what makes that more frequent?
  - Listen for: [Contact only at renewal](../failure-modes/contact-only-at-renewal.md)
- **REN-Q03** Who owns renewals, upsell, cross-sell and net-new, and where is that written down?
  - Listen for: [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md)
  - Follow-up: if a renewals team exists, ask REN-Q04.
- **REN-Q04** When a renewals team and a CSM share an account, when does the renewals team get involved, and what does the CSM hand over?
  - Ask if: [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md)
  - Skip if: REN-Q03 found no separate renewals team.
  - Listen for: [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md), [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md)
- **REN-Q05** What happens in the CRM when a new-business deal closes won? And when an upsell or add-on closes?
  - Listen for: [Renewal not created when the deal closes](../failure-modes/renewal-not-created-at-close.md)
  - Follow-up: if "the CSM creates the renewal later", ask how many won deals last year have no renewal.
- **REN-Q06** How is an early, automatic, negotiated or downgraded renewal recorded, and how is churn recorded?
  - Listen for: [Churn not classified](../failure-modes/churn-not-classified.md), [Renewal not created when the deal closes](../failure-modes/renewal-not-created-at-close.md)
- **REN-Q07** For the last ten customers who left, what was the reason, could you have prevented it, and where is that written?
  - Listen for: [Churn not classified](../failure-modes/churn-not-classified.md), [Loss reasons nobody can learn from](../failure-modes/unreliable-loss-reasons.md)
- **REN-Q08** How do new needs found by the CSM become expansion opportunities, and who prices them?
  - Listen for: [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md)
- **REN-Q09** For usage contracts, how do you know a customer will run out of credits or commitment early, or end with some unused, and what happens then?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [API product](../segments/api-product.md), [Data product](../segments/data-product.md)
  - Listen for: [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md), [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md)
- **REN-Q10** What were GRR, NRR and logo churn last year, how are they defined, and how do they compare with companies of your contract size?
  - Listen for: [Churn not classified](../failure-modes/churn-not-classified.md)
  - Follow-up: if only NRR is known, ask for GRR.
- **REN-Q11** How is renewal and expansion revenue forecast: by opportunity, by probability, or from usage trends?
  - Listen for: [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md), [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md)
- **REN-Q12** How are renewal owners paid on renewals and expansion, and is commission taken back if the customer leaves soon after?
  - Ask if: [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md), [Usage-based](../segments/usage-based.md)
  - Listen for: [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md), [Comp pays the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md)

## Maturity rubric

| Level | What an auditor can observe |
|---|---|
| 0 | Renewals are found when the invoice is due or the customer cancels. No renewal opportunities; churn counted from billing, if at all.[^unsourced] |
| 1 | Renewal opportunities are created by hand, often in the last months. Ownership is informal. Lost renewals have no reason.[^unsourced] |
| 2 | Renewal opportunities are created at close for new business. A written start point exists. Lost renewals carry a churn reason. GRR and NRR are reported overall.[^operator][^sfben] |
| 3 | Upsells update the renewal; due date and renewable amount are separate fields. Owners for renewal, expansion and net-new are written down. At-risk accounts start early. Churn is classified avoidable or unavoidable with an explanation. GRR, NRR and logo churn are reported by contract size and pricing model.[^operator][^gainsight][^saascap] |
| 4 | Health and usage drive renewal timing and expansion alerts. Commitment burn is tracked on usage contracts and opens early renewals. Churn reasons are reviewed quarterly with named actions, and health scores and save plays are checked against actual churn.[^operator][^revengine][^ascarza] |

## Handoffs

The inbound handoff (closed won → renewal opportunity) is CWH-H06 on [Closed-won handoff](closed-won-handoff.md). Service levels for all handoffs are set on [Handoffs](../connective/handoffs.md); the items below say what this area sends.

- **REN-H01** Renewals and expansion to CPQ: the renewal or expansion quote.
  - Direction: renewal or expansion owner → [CPQ and quoting](cpq-quoting.md).
  - Trigger: the renewal reaches its pricing step, or an expansion is agreed.[^unsourced]
  - Owner: the renewal or expansion owner; deal desk for non-standard terms.[^unsourced]
  - Data that must travel: prior price and discount, current seats or commitment, actual usage, proposed changes, uplift, term, and the original due date.[^glcommercial][^gainsight]
  - Service level: quote ready before the customer contact point, for example ten weeks before renewal.[^glrenew]
  - Failure signal: renewal quotes built from scratch at list price, or discounts that differ from the prior contract with no approval.[^phrules]
- **REN-H02** Renewals and expansion to billing: renewed terms.
  - Direction: renewal or expansion owner → [Billing and collections](billing-collections.md).
  - Trigger: renewal or expansion closed won; renewal closed lost.[^operator]
  - Owner: billing, from the booked renewal.[^unsourced]
  - Data that must travel: new term and dates, price and uplift, seats or commitment, credit grants (annual or full term), overage rates, and for churn the end date so billing stops.[^phcontracts]
  - Service level: before the first invoice of the new term.[^unsourced]
  - Failure signal: invoices at the old price, credits not topped up after an early renewal, or invoices sent to churned customers.[^unsourced]
- **REN-H03** Renewals and expansion to forecasting: renewal, expansion and churn forecast.
  - Direction: renewal and CS owners → [Revenue forecasting](../connective/revenue-forecasting.md).
  - Trigger: each forecast call; the rhythm is set on [Operating cadences](../connective/operating-cadences.md).
  - Owner: renewals or CS leadership, with RevOps.[^unsourced]
  - Data that must travel: renewals due, each as in-or-out or with a probability; upsell, downsell and churn separately; for usage accounts, burn and trailing consumption.[^czforecast][^revengine]
  - Service level: every forecast cycle.
  - Failure signal: churn or early renewals that surprise the forecast.[^revengine]
- **REN-H04** Customer success to sales: net-new leads found in existing accounts.
  - Direction: CSM → sales.
  - Trigger: the CSM finds a buyer outside the current customer, such as a separate company in the same group, where the lanes give net-new to sales.[^operator][^unsourced]
  - Owner: the CSM raises it; sales accepts or returns it.[^unsourced]
  - Data that must travel: contact, relationship to the existing customer, use case, and the current customer's health.[^unsourced]
  - Service level: accepted or returned within a few business days.[^unsourced]
  - Failure signal: CSMs stop passing leads because they never hear back, or both teams claim the same deal.[^unsourced]

## Evidence gaps

- Avoidable against unavoidable churn, and the 120-day start with earlier starts for at-risk accounts, rest on operator experience only.[^operator]
- That fast credit burn predicts early, larger renewals rests on operator experience, with one public company's remark on timing; no study was found.[^operator][^snowcall]
- Ownership shares come from vendor surveys and a quick poll that disagree, and none is a random sample.[^tsia][^gsindex][^cz23][^cz25] Practitioners disagree on who runs simple renewals (finance and operations, or CS).[^lemkin][^coop]
- Who should own expansion is contested: the operator and one public company give it to CS, while vendor surveys show sales or account management owning it at many companies.[^operator][^datadog][^cz25]
- No source covers how partner- or marketplace-held renewals are run.
- The research on churn prediction and save-play targeting comes from consumer and annual-subscription data, not B2B renewals run by CSMs.[^sanchez][^ascarza]
- Most handoff triggers, owners and service levels on this page are working defaults, not sourced norms.
- The [renewal playbook](../templates/renewal-playbook-and-churn-codes.md) starts its timeline at 180 days, the operator at 120; the two should be reconciled.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glrenew]: GitLab Handbook, "CSM renewals", undated.
[^glcadence]: GitLab Handbook, "Cadence calls and executive business reviews", undated.
[^glcommercial]: GitLab Handbook, "Commercial sales enablement", modified 2026-10-30.
[^gljobs]: GitLab Handbook, sales job families, undated.
[^tsia]: Johnson, "Who should own renewals inside your org?", TSIA, updated 2020-09-15.
[^cz23]: ChurnZero, "2023 customer success leadership study", 2023-10 (vendor survey).
[^cz25]: ChurnZero, "2025 customer revenue leadership study", 2025-10 (vendor survey).
[^gsindex]: Gainsight, "Highlights from the Customer Success Index 2023", 2023-10-19 (vendor survey).
[^lemkin]: SaaStr, "Should I have my sales team handle renewals?", undated.
[^coop]: RevOps Co-op, "Who should own renewals?", 2025-05-13.
[^berner]: First Round Review, "A customer success masterclass" (Stephanie Berner), 2024-02-01.
[^verna]: Verna, "B2B product-led sales guide", 2023-04-14.
[^dietrich]: Lenny's Podcast, Carilu Dietrich on Atlassian, 2023-04-30.
[^degnan]: First Round Review, Chris Degnan on scaling Snowflake's sales, 2026-02-26.
[^kellogg]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^kellogg2]: SaaStr, "Churn is dead, long live net dollar retention" (Kellogg), 2020.
[^ascarza]: Ascarza, "Retention futility: targeting high-risk customers might be ineffective", Journal of Marketing Research, 2018-02.
[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30.
[^czforecast]: Lu, "Customer renewal forecast", ChurnZero, 2023-05-25, updated 2025-12-17.
[^sfben]: Cook, "Launch renewal opportunities with Salesforce Flow", Salesforce Ben, 2023-02-13.
[^revrenew]: Ignacio, "How to manage renewals in Salesforce?", RevOps Impact, 2023-04-03.
[^hspipes]: HubSpot Knowledge Base, "Set up and manage object pipelines", updated 2026-10-22.
[^forrester]: Forrester, "Forrester debuts next-generation B2B Revenue Waterfall", 2021-05-04.
[^meddiccnrr]: MEDDICC, "Increase net revenue retention", undated.
[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^sanchez]: Sanchez Ramirez, doctoral thesis, University of Lille, chapter on churn prediction, 2026-01-30.
[^murphy]: Murphy, "The handoff is where CS goes to die", 2026-03-23.
[^tunguzcs]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09.
[^benchmarkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^snowcall]: Snowflake, first-quarter fiscal 2026 earnings call, 2025-05-21.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^a16zpod]: Andreessen Horowitz podcast, "Predictable revenue and usage-based pricing", 2024-06-10.
[^a16zcomp]: Regan and Morrissey, "Usage-based sales compensation", Andreessen Horowitz, 2024-02-08.
[^poyar]: Poyar, "How to overcome the challenges of switching to usage-based pricing", TechCrunch, 2021-02-23.
[^phcontracts]: PostHog Handbook, "Managing contracts", undated.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^phsales]: PostHog Handbook, "Product-led lead qualification and new sales", undated.
[^datadog]: Datadog, S-1, August 2019.
[^zoom]: Zoom Video Communications, S-1, 2019-03-22.
[^tunguzcomp]: Tunguz, "How much to compensate SaaS sales teams for new sales, renewals and expansions", 2016-11-28.
[^captivate]: CaptivateIQ, "Sales commission clawbacks", 2025-05-07 (vendor).
[^highalpha]: High Alpha, "2025 SaaS Benchmarks Report", 2025 (VC-published survey).
[^iconiqgtm]: ICONIQ, "State of Go-to-Market 2026", undated.
[^snow10q]: Snowflake, 10-Q for the quarter ended 2026-10-31, filed 2026-12-04.
[^ddog10q]: Datadog, 10-Q for the quarter ended 2026-09-30, filed 2026-11-04.
[^mongo10q]: MongoDB, 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^cfltcall]: Confluent, Q3 2025 earnings call transcript, 2025-10-27.
[^hubspot]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^zoom10k]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^atlassian]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^figma]: Figma, 10-K for 2025, filed 2026-02-18.
[^keybanc]: SaaStr, "KeyBanc's 2026 AI x Software Survey", 2026-11-19 (secondary summary).
[^a16zret]: Andreessen Horowitz, "AI retention benchmarks", 2025-09-10.

[^gitlab-renewal]: GitLab Handbook, CSM renewals.

[^gneiting-raftery-proper-scores]: Gneiting and Raftery’s Journal of the American Statistical Association paper.
[^awsamend]: AWS, "Amending agreements in AWS Marketplace", seller guide, undated, read 2026-12-29 (vendor).
