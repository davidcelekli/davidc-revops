---
type: Case Study
title: "Intercom: Staged subscription billing cutover"
description: "Intercom redesigned billing to support multiple purchase paths and more flexible pricing."
status: stable
tags: [case, public]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/intercom-billing-cutover.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/billing-collections.md }
  - { rel: illustrates, to: /areas/closed-won-handoff.md }
  - { rel: illustrates, to: /areas/finance-revenue-recognition.md }
  - { rel: illustrates, to: /failure-modes/self-serve-and-sales-split.md }
---

# Intercom: Staged subscription billing cutover

## Situation

Intercom redesigned billing to support multiple purchase paths and more flexible pricing.[^public-record]

## What was wrong

Billing connections to Salesforce, tax and other systems had to stay consistent during migration.[^public-record]

## What changed

The team designed a shared integration layer for self-service and sales-led subscriptions and migrated customers in phases.[^public-record]

## Results

Stripe gives an intermediate migration snapshot. It does not establish full cutover completion or quantify billing accuracy across all cohorts.[^public-record]

## Lessons

**Check to apply.** For each migration wave compare customer, subscription, credit, tax and billable period between systems. Verify zero duplicate or omitted invoices on the release population and assign a hold/release decision owner.

**Evidence boundary.** The vendor took part in or sells into this workflow. Its customer account is evidence of the reported process. Outcomes and counterfactuals need independent verification.[^public-record]

[^public-record]: [Source notes and original publication](../sources/intercom-billing-cutover.md).
