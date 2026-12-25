---
type: Metric
title: "Feature gate share"
description: "Share of accounts raising feedback whose request is for a feature on a higher plan than theirs."
status: draft
tags: [customer-success, product-feedback, pricing]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-24T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.feature_gate_share
x-revops-synonyms: ["gated request share"]
x-revops-hint: "Distinct accounts asking for a feature their plan lacks but another plan includes, over distinct accounts in any feedback theme; needs each account's plan and the plan entitlements."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: stated, cohort: active_at_date, grain: account, excludes: [duplicates], splits: [segment, tier], direction: context }
sources:
  - { id: glcip, resource: /sources/gitlab-customer-issues-prioritization.md }
  - { id: pendo, resource: /sources/pendo-feature-adoption-2019.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md }
---

# Feature gate share

## Definition

Of the customers asking for something, the share asking for a feature that exists on a higher plan than the one they
are on. One published process scopes each customer label to a product or plan (SKU).[^glcip]

## Formula

- Numerator: distinct accounts with a request for a feature that their plan lacks and another plan includes.[^unsourced]
- Denominator: distinct accounts with any request in the period.
- Needs each account's plan and the list of plans that include each feature; without them the share is not assessed.

## When and how it is measured

With the feedback review, before packaging or pricing changes.[^unsourced]

## Benchmarks

No published benchmark.

## What good looks like

- Gated requests go to the account team as expansion, not to the product backlog.[^unsourced]
- Requests for features already on the customer's plan are handled as adoption.[^unsourced] Unused features carry a
  cost: one vendor estimated up to $29.5 billion in public cloud R&D on unadopted or underutilized features.[^pendo]

## Pitfalls

- A missing or stale plan field makes every request look gated or none.
- A high share can mean packaging is wrong, or that customers don't know their plan: read the requests.

[^glcip]: GitLab Handbook, customer issues prioritization framework (company).
[^pendo]: Pendo, 2019 Feature Adoption Report announcement (vendor).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
