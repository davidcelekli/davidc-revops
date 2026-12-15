---
type: Case Study
title: "GitHub Sponsors: Dispute response and case expiry"
description: "GitHub Sponsors receives one-time and recurring payments in support of open-source work."
status: stable
tags: [case, public]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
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

[^public-record]: [Source notes and original publication](../sources/github-sponsors-disputes.md).
