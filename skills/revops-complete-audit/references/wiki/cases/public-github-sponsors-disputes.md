---
type: Case Study
title: "GitHub Sponsors: Dispute response and case expiry"
description: "GitHub Sponsors receives one-time and recurring payments in support of open-source work."
status: stable
tags: [case, public]
x-revops-case-profile: { industry: "open-source sponsorship payments" }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/github-sponsors-disputes.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/billing-collections.md }
---

# GitHub Sponsors: Dispute response and case expiry

## Situation

GitHub Sponsors receives one-time and recurring payments in support of open-source work.[^public-record]

## What was wrong

Gathering supporting records took time, and cases were often left uncontested in the vendor’s account.[^public-record]

## What changed

Automated evidence preparation reduced the manual review workload for chargeback responses.[^public-record]

## Results

Stripe reports less time spent handling disputes and more recovered revenue. It does not provide an independent comparison or full denominator.[^public-record]

## Lessons

**Check to apply.** Review all eligible disputes, not only submitted ones. Track expiry, time to submit, final win rate on resolved cases and net recovery after fees. Require a human owner for unclear supporting evidence.

**Evidence boundary.** The vendor took part in or sells into this workflow. Its customer account is evidence of the reported process. Outcomes and counterfactuals need independent verification.[^public-record]

## How it transfers

- **What carries over:** Automated evidence preparation cut the manual work of answering chargebacks.[^public-record] The check is to count every eligible dispute, not only the ones answered, and track expiry, time to submit, win rate and net recovery after fees.
- **What was specific to this case:** The account is Stripe's write-up of a platform taking one-time and recurring payments for open-source work, and it gives no independent comparison or full denominator.[^public-record]
- **For a smaller or differently priced company:** Run the check at a smaller subscription company with a handful of chargebacks a month from the payment processor's dispute export: list each dispute's deadline, whether it was answered, and the outcome, and count how many expired unanswered.

[^public-record]: [Source notes and original publication](../sources/github-sponsors-disputes.md).
