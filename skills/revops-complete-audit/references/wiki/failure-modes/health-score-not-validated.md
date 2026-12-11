---
type: Failure Mode
title: "Health score never tested against churn"
description: "The customer health score uses inputs and weights someone chose, and nobody has checked whether red accounts actually churn more than green ones."
status: stable
tags: [customer-success, health-score, retention]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: thesis, resource: /sources/sanchez-ramirez-churn-2026.md }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
  - { id: phhealth, resource: /sources/posthog-health-tracking.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: hackernoon, resource: /sources/hackernoon-health-score.md }
  - { id: neslin, resource: /sources/neslin-et-al-defection-detection-2006.md }
  - { id: ascarza, resource: /sources/ascarza-retention-futility-2018.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/customer-success.md }
  - { rel: signalled_by, to: /metrics/health-score-churn-lift.md }
  - { rel: fix_verified_by, to: /metrics/health-score-churn-lift.md }
  - { rel: causes, to: /failure-modes/renewals-worked-late.md, note: "green accounts churn with no warning, so renewal work starts late" }
---

# Health score never tested against churn

## What happens

A team builds a health score from inputs that sound right, such as logins, ticket counts and the
CSM's opinion, and gives them weights. The score drives where CSMs spend time, but nobody checks
whether red accounts churned more often than green ones.[^unsourced] Two well-documented public
company scores publish their weights, and neither gives evidence that the score predicts churn.[^glhealth][^phhealth]

The obvious inputs can carry little signal. In one study of a software vendor's annual
subscriptions, adding product usage barely improved a churn model (AUC 0.592 to 0.604).[^thesis] In a
practitioner's simulation, a composite score did worse than usage trend alone, and ticket count
pointed the wrong way.[^hackernoon] Churn-model research shows why it matters: differences in
predictive accuracy changed a retention campaign's profit by hundreds of thousands of dollars (B2C
wireless, an analogy).[^neslin]

## Signal

- Churned accounts that were green a quarter before renewal.[^hackernoon]
- No stored history of scores, only today's value, so no test is possible.[^hackernoon]

## How to check

- Ask CSM-Q01 and CSM-Q02 on the [Customer success](../areas/customer-success.md) page.
- Take last year's churned and renewed accounts, find the band each held 90–120 days before its
  renewal due date, and compute [Health score churn lift](../metrics/health-score-churn-lift.md) and
  missed churn.[^gainsight][^hackernoon]

## Fix

Use the [Customer health score spec](../templates/customer-health-score-spec.md).

- **Store snapshots.** Save each account's score and inputs monthly.[^hackernoon]
- **Test against outcomes.** Compare bands with actual renewals and churn, placing each by its renewal due date, and benchmark the score against a one-line usage-drop rule.[^gainsight][^hackernoon] The operator's teams calibrated inputs and weights against actual churn this way.[^operator]
- **Choose inputs by business model.** Product use and adoption depth for software; use cases and integrations for API and workflow products; relationships, the customer's own business health and willingness to recommend where the operator found them useful.[^operator] Champion loss and failed onboarding are two common churn causes worth capturing.[^skok]
- **Keep human judgement separate.** Record the CSM's risk view as its own field and test it on its own.[^glhealth]
- **Judge the save play separately from the score.** The riskiest accounts are not necessarily the ones an intervention helps; targeting by predicted response beat targeting by risk in field experiments. Use a holdout.[^ascarza]
- **Recalibrate on a schedule.** Churn models held their accuracy on data three months after calibration in one study, so a periodic (for example annual) recalibration is enough; the interval is the wiki's choice.[^neslin]
- **Owner:** CS operations or RevOps, with the CS leader signing off weight changes.[^unsourced]
- **Common snag:** too few churned accounts to test. Then review every churned account against its past score each quarter.[^unsourced]

## How to verify the fix

Lift rises across two test windows and the share of churned accounts that were green falls.[^hackernoon]

## What good looks like

- Lift, missed churn and false alarms are reported at least yearly, and weights change only after a test.[^operator]
- Unavoidable churn (acquisition, closure) is excluded from the test and reported separately.[^operator]
- The score reaches an AUC of about 0.7 or more, the practitioner bar.[^hackernoon]

## Varies by segment

- **Seat subscription:** licence use is the usual input; the one B2B study found suggests not relying on usage alone.[^thesis]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^thesis]: Sanchez Ramirez, doctoral thesis, University of Lille, chapter on churn prediction, 2026-01-30.
[^glhealth]: GitLab Handbook, "Customer health scoring", undated, read 2026-12-11.
[^phhealth]: PostHog Handbook, "Customer health tracking", undated, read 2026-12-11.
[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^gainsight]: Gainsight, "Configure Renewal Center", product documentation, undated.
[^hackernoon]: Hackernoon, "Your customer health score is probably astrology: here's how to test it", 2026-10-27.
[^neslin]: Neslin, Gupta, Kamakura, Lu and Mason, "Defection detection", Journal of Marketing Research 43(2), 2006 (B2C wireless; analogy).
[^ascarza]: Ascarza, "Retention futility: targeting high-risk customers might be ineffective", Journal of Marketing Research 55(1), 2018 (abstract read; B2C).
