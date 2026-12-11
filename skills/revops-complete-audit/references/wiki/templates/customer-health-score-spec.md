---
type: Template
title: "Customer health score spec"
description: "A fill-in spec for a customer health score, with inputs, weights, bands, actions, and a method to calibrate it against churn using snapshots, a lift table and AUC."
status: stable
tags: [template, customer-success, health-score]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
  - { id: phhealth, resource: /sources/posthog-health-tracking.md }
  - { id: hackernoon, resource: /sources/hackernoon-health-score.md }
  - { id: sanchez, resource: /sources/sanchez-ramirez-churn-2026.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
x-revops-relations:
  - { rel: implements, to: /areas/customer-success.md }
  - { rel: implements, to: /areas/renewals-expansion.md }
  - { rel: implements, to: /failure-modes/health-score-not-validated.md }
  - { rel: implements, to: /metrics/health-score-churn-lift.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "a data scientist or RevOps analyst often runs the calibration" }
---

# Customer health score spec

## Purpose

A health score tells customer success which accounts need attention before the renewal. It is only useful if accounts scored red churn more often than accounts scored green. This spec defines the score and, more importantly, how to test it against real churn. The practice behind it is on [Customer success](../areas/customer-success.md), and the measure of success is [Health score churn lift](../metrics/health-score-churn-lift.md).

In the maintainer's experience, inputs differed by company and the scores and weights were calibrated and checked against actual churn.[^operator]

## Template

### 1. Definition

| Item | Value |
|---|---|
| Unit scored | account (or contract, or parent account; pick one) |
| Scale | 0–100 |
| Bands | green ___–100, yellow ___–___, red 0–___ |
| Refresh | daily or weekly; snapshot stored monthly |
| Not scored | accounts younger than ___ months |
| Owner of definition | CS operations |
| Owner of actions | the account's CSM |
| Outcome it predicts | churn or downgrade at the next renewal, within ___ days |

PostHog does not score accounts that have paid for less than 4 months.[^phhealth] Pick your own threshold from how long usage takes to settle.

### 2. Inputs and weights

| Input group | Example measures | Data source | Weight (start) | Direction |
|---|---|---|---|---|
| Product use | active users ÷ licences, key actions per week, trend over 90 days | product analytics | ___% | higher is healthier |
| Adoption depth | products or features used, integrations live, use cases live | product analytics | ___% | higher is healthier |
| Engagement | meetings held vs planned, business reviews done, executive contact | CRM | ___% | higher is healthier |
| Relationship | champion still in role, number of contacts engaged | CRM | ___% | higher is healthier |
| Support | open escalations, severity-1 tickets | support tool | ___% | test the direction |
| Sentiment | CSM's judgement, survey scores | CRM, survey tool | ___% | higher is healthier |
| Commercial | payment overdue, consumption vs commitment | billing | ___% | test the direction |

A published example: GitLab weights product use at 50%, risk (CSM sentiment and renewal risks) at 25%, outcomes 10%, engagement 10% and voice of the customer 5%, and a red CSM sentiment turns the whole score red.[^glhealth] PostHog combines engagement and stickiness, weighted about 0.615 and 0.385.[^phhealth] Use these as shapes to copy, not as proven weights.

Losing the champion and failing to onboard are, in one practitioner's view, the two top causes of churn, so make sure both are visible in the inputs.[^skok]

### 3. Actions by band

| Band | Trigger | Action | Owner | Within |
|---|---|---|---|---|
| Green | none | normal cadence; look for expansion | CSM | |
| Yellow | entered yellow, or fell ___ points in 30 days | extra check-in; review success plan | CSM | ___ days |
| Red | entered red | risk plan with manager; executive sponsor call | CSM and CS manager | ___ days |
| Any | renewal within ___ days and not green | add to renewal risk review | renewal owner | weekly |

### 4. Calibration method (run before launch, then at least yearly)

1. **Store snapshots.** Save each account's score and every input once a month. Without history you cannot test anything.
2. **Label outcomes.** For each renewal due in a past period, record whether it renewed, downgraded or churned. Use the renewal due date, not the close date, so early and late renewals land in the right period.[^gainsight] Drop unavoidable churn (for example acquired, closed down) from the test, using your churn reason codes.
3. **Take the score at a fixed point before the outcome.** Use the snapshot from, say, 90 or 120 days before the due date. Test point-in-time snapshots labelled by what happened next, not today's score against past churn.[^hackernoon]
4. **Build the lift table** below.
5. **Compute AUC** (area under the ROC curve: 0.5 is a coin toss, 1.0 is perfect). One practitioner treats about 0.7 or more as useful for churn.[^hackernoon]
6. **Compare with simple rules.** Score a one-line rule such as "usage fell more than ___% in 90 days" the same way. In a simulated example the composite score (AUC 0.556) did worse than usage trend alone (0.643) and a one-line usage-drop rule (0.589), and ticket count pointed the wrong way (0.434).[^hackernoon] If your score does not beat the simple rule, use the rule.
7. **Change weights on the same history** and keep the version that separates churned from renewed accounts best. Then check it on a later period you did not tune on.
8. **Record the result** with the date, sample size and the weights chosen.

Lift table (fill from your data):

| Band at T-___ days | Accounts | Churned | Churn rate | Lift (band rate ÷ overall rate) | Share of all churn |
|---|---|---|---|---|---|
| Green | | | | | |
| Yellow | | | | | |
| Red | | | | | |
| All | | | | 1.0 | 100% |

Read it this way: red lift well above 1 and green lift well below 1 means the score separates. A large share of churn coming from green accounts means the score is missing something.

Be modest. In one study of 3,959 annual subscriptions at one software vendor, adding product usage raised AUC only from 0.592 to 0.604, and churn was only weakly predictable from the data available.[^sanchez]

## How to adapt

- **Few renewals a year (early stage, enterprise):** too few churn events for AUC. Review each churned account against its score history instead, and keep the score simple.
- **Usage-based pricing:** add consumption against commitment and the burn-down rate, and test against falls in spend as well as contract churn.
- **Product-led, high volume:** the sample is large enough for a proper model; a data scientist can fit weights directly, then check them on a held-out period.
- **Heavy CSM sentiment weight:** test the score with and without it. A score can look predictive only because the CSM already knew.

## Pitfalls

- Weights chosen in a workshop and never tested. See [Health score never tested against churn](../failure-modes/health-score-not-validated.md).
- Only today's score is stored, so there is no history to test.
- Churn reasons not recorded, so unavoidable churn pollutes the test. See [Churn not classified](../failure-modes/churn-not-classified.md).
- Support tickets assumed to mean risk. Engaged customers often file more tickets; test the direction.
- Too many inputs. Each one needs data that is kept current; a stale input quietly breaks the score.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^glhealth]: GitLab Handbook, customer health scoring.
[^phhealth]: PostHog Handbook, customer health tracking.
[^hackernoon]: Hackernoon, your customer health score is probably astrology.
[^sanchez]: Sanchez Ramirez, AI in B2B companies (doctoral thesis), 2026, chapter on churn.
[^gainsight]: Gainsight, configure Renewal Center.
[^skok]: David Skok, top two reasons for churn.
