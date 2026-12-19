---
type: Metric
title: "Health score churn lift"
description: "How much more often accounts the health score marked at risk actually churned, compared with all accounts: the check that the score predicts anything."
status: stable
tags: [customer-success, health-score, retention]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.health_score_churn_lift
x-revops-synonyms: ["churn lift"]
x-revops-hint: "Churn rate of accounts at risk at a snapshot a fixed time (e.g. 120 days) before renewal / churn rate of all accounts with renewals due in the quarter or half; place renewals by due date, not close date."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: formula, window: stated, cohort: due_in_period, grain: account, excludes: [accounts_too_new, unavoidable_churn], inputs: [], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: thesis, resource: /sources/sanchez-ramirez-churn-2026.md }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
  - { id: phhealth, resource: /sources/posthog-health-tracking.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: hackernoon, resource: /sources/hackernoon-health-score.md }
  - { id: ddog10k, resource: /sources/datadog-10k-2025.md }
  - { id: neslin, resource: /sources/neslin-et-al-defection-detection-2006.md }
  - { id: ascarza, resource: /sources/ascarza-retention-futility-2018.md }
x-revops-relations:
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "a RevOps analyst or data scientist often runs the test" }
---

# Health score churn lift

## Definition

A health score is a number or colour band that says how likely a customer is to stay. Churn lift
tests whether it works: take the band each account held some months before its renewal date, then
compare how often "at risk" accounts churned with how often all accounts churned. A lift of 1 means
the score tells you nothing.[^unsourced]

A related check is how well the score ranks accounts, measured as AUC (area under the curve: 0.5 is
a coin toss, 1.0 is perfect).[^thesis][^hackernoon] Churn-model research shows the check is worth
money: in a churn-modelling tournament on wireless-carrier data, differences in predictive accuracy
between methods changed a retention campaign's profit by hundreds of thousands of dollars (a B2C
analogy).[^neslin]

The spec to fill in, with the snapshot and lift-table method, is the
[Customer health score spec](../templates/customer-health-score-spec.md).

## Formula

This is the wiki's working definition:[^unsourced]

- **Numerator:** churn rate of accounts that were red (or below the at-risk threshold) at the
  snapshot date. Churned means the renewal closed lost, or the account ended or downgraded below a
  set share of its value.
- **Denominator:** churn rate of all accounts with a renewal date in the same window.
- **Window:** renewals due in one quarter or half-year, with the snapshot a fixed time before each
  renewal date, for example 120 days, the lead time the operator's teams used for renewal work.[^operator]
- **Exclude:** accounts too new to have a score (one company scores only after four months of
  paying)[^phhealth] and unavoidable churn such as an acquisition, reported separately.[^operator]
- **Also report:** missed churn (churned accounts that were green) and false alarms (red accounts that renewed).

## When and how it is measured

- Quarterly, or each time weights change, from stored monthly snapshots. A score shown only live
  can't be tested later.[^hackernoon]
- Place each renewal by its due date, not its close date, so early and late renewals land in the
  right period.[^gainsight]
- Tuning changes the inputs or weights using development data. Evaluate discrimination with lift or
  AUC on later, undisturbed snapshots. Include cohort size, churn prevalence and the prediction
  horizon. The wireless tournament assessed how performance carried forward to later data.[^operator][^neslin]
- Assess probability calibration only if the model emits probabilities. In each fixed risk band and
  at the same renewal horizon, compare the mean predicted probability with observed churn. For a
  red/amber/green score, report observed rates by band and show counts and unknown scores.[^unsourced]

## Benchmarks

No published benchmark for lift was found.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One European B2B software vendor, annual subscriptions | Adding product usage raised a churn model's AUC only from 0.592 to 0.604 | 2026, 3,959 subscriptions | Sanchez Ramirez[^thesis] | research |
| Simulated B2B accounts | Composite health score AUC 0.556; usage trend 0.643; one-line usage-drop rule 0.589; ticket count 0.434 | 2026, simulation only | Hackernoon[^hackernoon] | practitioner |
| Wireless-carrier churn tournament | Accuracy differences changed campaign profit by hundreds of thousands of dollars; little accuracy lost three months after calibration | 2006, B2C, academic and practitioner entries | Neslin et al.[^neslin] | research |
| Two public company scores | Weights published (product use 50% at one; engagement about 0.6 and stickiness about 0.4 at another), no evidence of prediction | Undated handbooks | GitLab, PostHog[^glhealth][^phhealth] | company |

## What good looks like

- Snapshots are stored, and lift is reported at least yearly with missed churn and false alarms.[^operator]
- Compare the score to a simple rule on the same point-in-time snapshots. Set an action threshold
  using the number of accounts the team can handle, the cost of false alarms and the harm of missed
  churn. A single AUC value cannot fix that trade-off.[^hackernoon][^ascarza]
- Weights change only after a test against churn shows a better set.[^operator]
- Playbooks are judged separately from the score, by a holdout: the riskiest accounts are not necessarily the ones a save play helps most, and targeting by predicted response beat targeting by risk in field experiments.[^ascarza]
- Where revenue follows usage, usage trend is the first input to test; Datadog ties its retention to usage growth at existing customers.[^ddog10k]

## Pitfalls

- **Circular inputs.** If a CSM's own risk rating is an input, the score can look predictive only because the CSM already knew. Test with and without it.[^glhealth][^unsourced]
- **Small samples.** Tens of churned accounts give a wide margin of error; don't re-weight on one quarter.[^unsourced]
- **Usage is not enough on its own.** In the one B2B study found, usage added very little. It is one vendor, but a reason to test.[^thesis]
- **Testing today's score on past churn.** Use the snapshot from before the outcome.[^hackernoon]
- **Inputs pointing the wrong way.** In one simulation, ticket count was worse than a coin toss.[^hackernoon]
- **Acting on the score changes the outcome.** Saved red accounts make the score look worse; record saves separately, and use a holdout to see what the intervention did.[^ascarza]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^thesis]: Sanchez Ramirez, doctoral thesis, University of Lille, chapter on churn prediction, 2026-01-30.
[^glhealth]: GitLab Handbook, "Customer health scoring", undated, read 2026-12-11.
[^phhealth]: PostHog Handbook, "Customer health tracking", undated, read 2026-12-11.
[^gainsight]: Gainsight, "Configure Renewal Center", product documentation, undated.
[^hackernoon]: Hackernoon, "Your customer health score is probably astrology: here's how to test it", 2026-10-27.
[^ddog10k]: Datadog, 10-K for 2025, filed 2026.
[^neslin]: Neslin, Gupta, Kamakura, Lu and Mason, "Defection detection", Journal of Marketing Research 43(2), 2006 (B2C wireless; analogy).
[^ascarza]: Ascarza, "Retention futility: targeting high-risk customers might be ineffective", Journal of Marketing Research 55(1), 2018 (abstract read; B2C).
