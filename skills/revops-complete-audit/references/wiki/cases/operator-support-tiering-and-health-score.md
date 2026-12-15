---
type: Case Study
title: "Operator case: tiering support by customer value, with a health score checked against churn"
description: "How a B2B software company found its smallest customers filed most tickets, moved them to self-serve, and spent the freed time on its largest customers."
status: stable
tags: [case, operator, customer-support, customer-success]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: illustrates, to: /areas/customer-support.md }
  - { rel: illustrates, to: /areas/customer-success.md }
  - { rel: illustrates, to: /areas/onboarding-implementation.md }
  - { rel: illustrates, to: /failure-modes/untiered-support-load.md }
  - { rel: illustrates, to: /failure-modes/health-score-not-validated.md }
  - { rel: illustrates, to: /metrics/tickets-per-account-by-tier.md }
  - { rel: illustrates, to: /metrics/health-score-churn-lift.md }
---

# Operator case: tiering support by customer value, with a health score checked against churn

This is an operator case. It is generalised from the maintainer's interviews. The company is described only by segment, and figures are the rounded ones given in the notes. It rests on operator evidence only.[^operator]

## Situation

A B2B software company sold to business customers. It ran a high-touch customer success model, with check-ins almost every week. Onboarding took about a week.[^operator]

## What was wrong

Support load did not follow revenue:[^operator]

| Customer tier | Share of customers | Share of revenue | Share of tickets |
|---|---|---|---|
| Top tier (enterprise) | about 20% | about 70% | about 25% |
| Lowest tier | about 50% | not stated | about 55% |

The smallest customers filed more than half the tickets. Time spent on them was time not spent on the accounts that carried most of the revenue.[^operator]

## What changed

- **Self-serve for the lower tiers:** the team built an FAQ and a self-serve knowledge base, and improved onboarding, so lower-tier customers could answer their own questions.[^operator]
- **White-glove service for the top tier:** the freed time went to a higher level of service for enterprise customers.[^operator]
- **A health score built for this product:** it combined usage, the share of the customer's own client base moved into the product, the share of that base connected through partner integrations, and engagement.[^operator]
- **Calibration:** the scores and weights were checked against actual churn and adjusted.[^operator]
- **Triggers:** falling usage or falling health prompted extra check-ins outside the normal cadence.[^operator]

## Results

- Lower-tier customers could self-serve, and support time was redirected to white-glove service for enterprise customers.[^operator]
- The notes record no before-and-after ticket figures and no measured change in churn.

## Lessons

- Ticket volume was cut by customer tier and compared with revenue, which showed the imbalance.[^operator] Track [Tickets per account by tier](../metrics/tickets-per-account-by-tier.md).
- The fix was self-serve content and better onboarding for the lower tiers.[^operator] The wiki's reading is that this comes before adding support staff; see [Untiered support load](../failure-modes/untiered-support-load.md).
- The health inputs reflected how much of the customer's own business ran through the product, not just logins.[^operator]
- The score was checked against actual churn.[^operator] Use the method in the [Customer health score spec](../templates/customer-health-score-spec.md) and track [Health score churn lift](../metrics/health-score-churn-lift.md).

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Support demand by customer tier and issue

**Situation.** A channel SaaS business had little visibility into which segments consumed Support time and why.[^operator]

**Operating change.** The operator joined Support tickets, CRM subscription tiers and Finance records on a shared customer ID. The team separated common user education topics from complex accounts and feature needs. It added recurring questions to onboarding and self-service guidance and dedicated more attention to complex customers.[^operator]

**Observed result.** The operator observed shorter waits and improved customer satisfaction. The review did not establish the independent contribution of each change.[^operator]

**Check to apply.** Compare handle time, repeat contact, wait time and satisfaction by tier and issue on comparable cohorts. Report unmatched tickets and confirm common issues were resolved rather than merely shifted into a different queue.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
