---
type: Failure Mode
title: "Churn not classified"
description: "Lost renewals are closed with no churn outcome, no avoidable or unavoidable flag, and no written explanation, so nobody can say why customers leave or which losses could have been prevented."
status: stable
tags: [renewals, retention, customer-success]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: czforecast, resource: /sources/churnzero-renewal-forecast.md }
  - { id: meddiccnrr, resource: /sources/meddicc-nrr-use-case.md }
  - { id: sanchez, resource: /sources/sanchez-ramirez-churn-2026.md }
  - { id: kellogg, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: ascarza, resource: /sources/ascarza-retention-futility-2018.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: occurs_in, to: /areas/renewals-expansion.md }
  - { rel: occurs_in, to: /areas/customer-success.md }
  - { rel: signalled_by, to: /metrics/loss-reason-quality.md }
  - { rel: fix_verified_by, to: /metrics/loss-reason-quality.md }
---

# Churn not classified

## What happens

A customer leaves. The renewal is closed lost, or left open past its date, with no churn outcome and at most a one-word reason. Downgrades aren't recorded. The company can count churn but can't say why it happened or which losses it could have prevented (the operator's teams fixed this with required fields).[^operator] Health scores then can't be checked against real outcomes, and churn prediction from the data available is already weak.[^sanchez] Without reasons, save plays get aimed at whoever looks riskiest, which field experiments on consumer subscriptions show is not always where they work.[^ascarza]

## Signal

- Closed-lost renewals with a blank or "other" churn reason.[^operator]
- No field separating avoidable from unavoidable churn (for example, acquired or went out of business).[^operator]
- Churn counted from billing, or booked when the customer gives notice rather than when the contract ends.[^kellogg]
- Downgrades closed won with no record of what was lost.[^czforecast]

## How to check

- Ask REN-Q06 and REN-Q07.
- Pull every renewal closed lost in the last four quarters. Count the share with an outcome, an avoidable or unavoidable flag, a reason from a list, and written detail.[^operator]
- Measure [loss reason quality](../metrics/loss-reason-quality.md) on lost renewals separately from lost new business.
- Split lost revenue into full churn and downsell; in one small survey most of it (7 of 10 points) was full churn, so a downsell-only view misses most of the story.[^keybanc]

## Fix

- Close every lost renewal as closed lost with a churn outcome. Require an avoidable or unavoidable flag, a churn reason from a short list, and a written explanation by the account owner.[^operator] The codes are in the [renewal playbook](../templates/renewal-playbook-and-churn-codes.md).
- Build the reason list around causes. Include failed onboarding and loss of the champion, which one practitioner names as the two most common.[^skok]
- Record downgrades as their own outcome, so gross retention shows them.[^czforecast]
- Count churn at contract end; count non-payment churn when the receivable is written off, for example at 90 days.[^kellogg]
- Treat each renewal as a deal of its own, and re-test the champion over time.[^meddiccnrr]
- Owner: customer success leadership, with RevOps or CS operations enforcing the fields; in multi-product companies each product leader owns that product's churn.[^operator][^kellogg]
- Common snag: owners mark most churn unavoidable. Spot-check the flag against the written explanation each quarter.[^unsourced]

## How to verify the fix

Every renewal closed lost after the change has an outcome, flag, reason and explanation, and [loss reason quality](../metrics/loss-reason-quality.md) on lost renewals rises.[^operator]

## What good looks like

- Churned renewals are closed lost with a churn outcome; renewed ones (early, automatic or negotiated) are closed won.[^operator]
- Each churn has an avoidable or unavoidable flag, a reason from a list and a written explanation by the account owner.[^operator]
- Downgrades are recorded as their own outcome.[^czforecast]
- Save plays are judged against a holdout, not only aimed at the highest-risk accounts (consumer-data evidence).[^ascarza]
- **By company type:** usage-priced customers often shrink rather than cancel, and their reasons differ; Confluent names moves to in-house builds on open-source software.[^cflt]

## Varies by segment

Where accounts are few and large, every churn gets a written review by its owner.[^operator] Usage-priced customers shrink as often as they leave, so contraction needs its own reasons.[^cflt]

[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^czforecast]: Lu, "Customer renewal forecast", ChurnZero, 2023-05-25, updated 2025-12-17.
[^meddiccnrr]: MEDDICC, "Increase net revenue retention", undated.
[^sanchez]: Sanchez Ramirez, doctoral thesis, University of Lille, chapter on churn prediction, 2026-01-30.
[^kellogg]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^ascarza]: Ascarza, "Retention futility: targeting high-risk customers might be ineffective", Journal of Marketing Research, 2018-02.
[^keybanc]: SaaStr, "KeyBanc's 2026 AI x Software Survey", 2026-11-19 (secondary summary).
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
