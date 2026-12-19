---
type: Metric
title: "Product adoption depth"
description: "How much of what a customer bought, or could use, they actually use: share of licences active, products or modules in use, use cases live, or integrations connected."
status: stable
tags: [customer-success, adoption, health-score]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.product_adoption_depth
x-revops-synonyms: ["licence utilisation", "seat utilisation"]
x-revops-hint: "Units in active use over a rolling 30 or 90 days / units bought or available (seats, products, use cases, integrations), with a fixed activity minimum; leave out accounts still onboarding and test or sandbox keys."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: stated, cohort: active_at_date, grain: account, excludes: [in_onboarding, test_accounts], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
  - { id: glonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: glcomm, resource: /sources/gitlab-commercial-enablement.md }
  - { id: phhealth, resource: /sources/posthog-health-tracking.md }
  - { id: thesis, resource: /sources/sanchez-ramirez-churn-2026.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: ddog10k, resource: /sources/datadog-10k-2025.md }
x-revops-relations:
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: measures, to: /areas/onboarding-implementation.md }
  - { rel: leading_indicator_of, to: /metrics/net-revenue-retention.md, note: "Datadog ties retention to usage and multi-product growth at existing customers; no controlled study" }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "with product analytics or an analytics engineer for the event data" }
---

# Product adoption depth

## Definition

Usage says how much a customer uses the product. Adoption depth says how widely: how many of the
licences, products, use cases or integrations open to them are in use; the operator's companies scored depth separately from usage.[^operator] Failing to get a
customer properly onboarded and using the product is one of the two most common causes of churn in
one investor's view.[^skok]

The unit depends on the business model:

| Model | Typical depth measure |
|---|---|
| Seat subscription | Active users ÷ licensed seats; one company counts first value at 10% of licences in use.[^glonb] |
| Multi-product platform | Products or modules in active use ÷ products bought or available.[^operator] |
| API or developer product | API keys in use, products called, use cases in production.[^operator] |
| Workflow product that customers run their own clients on | Share of the customer's own client base moved into the product, and share connected through partner integrations.[^operator] |

## Formula

This is the wiki's working definition:[^unsourced]

- **Numerator:** units in active use in the period: licences with a qualifying action, products with
  usage above a minimum, use cases live in production, or integrations connected.
- **Denominator:** units bought or available: licensed seats, products on the contract, use cases
  agreed at kickoff, or the customer's addressable base.
- **Window:** a rolling 30 or 90 days, with a stable minimum activity that counts as "active".
- **Exclude:** accounts still in onboarding (judge them against onboarding targets), and test or sandbox keys.

## When and how it is measured

- From product data joined to the account record. It is reviewed in renewal prep: one company's
  renewal call covers licence use, product use and other products of interest.[^glcomm]
- It is one input to the health score; one company weights product use (licence activation,
  engagement and use cases) at half its score.[^glhealth] The operator's companies used products
  used and API keys as depth inputs.[^operator]

## Benchmarks

No cross-company benchmark for depth was found.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Datadog customers | 86% use two or more products, 61% four or more, 41% six or more | Quarter to 2026-09-30, all customers | Datadog 10-Q[^ddog10q] | filing |
| Datadog revenue growth | About 70% of the revenue increase came from existing customers | Same quarter | Datadog 10-Q[^ddog10q] | filing |
| Datadog net retention | Rose to about 120%, attributed to more usage by existing customers | December 2025 | Datadog 10-K[^ddog10k] | filing |
| One seat-based software company | First value at 10% of licences in use, target within 30 days | Undated handbook | GitLab[^glonb] | company |
| Same company | Product use carries 50% of the health score | Undated handbook | GitLab[^glhealth] | company |

## What good looks like

- Depth sits on the account record next to the renewal date, and a fall in depth starts a check-in, as falling usage did in the operator's teams.[^operator]
- Adoption goals set at kickoff are tracked against the same measure later.[^operator]
- Multi-product share is reported in bands (two or more, four or more, six or more), as Datadog does.[^ddog10q]

## Pitfalls

- **Counting logins.** Logging in is not adoption; count actions tied to the use case.[^unsourced]
- **Assuming it predicts churn.** In one study, usage data added little to churn prediction. Test depth against renewals before weighting it heavily; see [Health score churn lift](health-score-churn-lift.md).[^thesis]
- **Wrong denominator.** Counting every product sold punishes customers who never needed the others; use what was agreed at kickoff where possible.[^unsourced]
- **Scoring too early.** New accounts look shallow; one company holds back the health score until a customer has paid for four months.[^phhealth]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glhealth]: GitLab Handbook, "Customer health scoring", undated, read 2026-12-11.
[^glonb]: GitLab Handbook, "CSM onboarding", undated, read 2026-12-11.
[^glcomm]: GitLab Handbook, "Commercial sales enablement" (customer journey), undated.
[^phhealth]: PostHog Handbook, "Customer health tracking", undated, read 2026-12-11.
[^thesis]: Sanchez Ramirez, doctoral thesis, University of Lille, chapter on churn prediction, 2026-01-30.
[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^ddog10q]: Datadog, 10-Q for the quarter ended 2026-09-30, filed 2026-11-04.
[^ddog10k]: Datadog, 10-K for 2025, filed 2026.
