---
type: Failure Mode
title: "Gated or shipped features logged as gaps"
description: "Requests for features that sit on a higher plan, or that already shipped, are logged as product gaps, so packaging and adoption problems go to engineering."
status: draft
tags: [customer-success, product-feedback, pricing]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-24T00:00:00Z" }
sources:
  - { id: glcip, resource: /sources/gitlab-customer-issues-prioritization.md }
  - { id: pendo, resource: /sources/pendo-feature-adoption-2019.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /areas/customer-success.md }
  - { rel: signalled_by, to: /metrics/feature-gate-share.md }
  - { rel: fix_verified_by, to: /metrics/feature-gate-share.md }
---

# Gated or shipped features logged as gaps

## What happens

A customer asks for a capability. It exists on a higher plan, or it shipped months ago, but the request is logged as
a missing feature. Product sees demand for something already built, while the account team misses an upgrade
conversation or an enablement gap. One published process scopes each customer label to a product or
plan (SKU).[^glcip] One vendor estimated that public cloud software companies invested up to $29.5 billion in R&D on
unadopted or underutilized features.[^pendo]

## Signal

- Requests are logged without the customer's plan.[^glcip]
- Requested features appear in the price list or the release notes.[^unsourced]

## How to check

Ask SUP-Q11. Compare the top requests with the plan entitlements and release notes; measure feature gate share.[^unsourced]

## Fix

- Record the customer's plan (SKU) with every request.[^glcip]
- Send requests for features on a higher plan to the account team as expansion, and requests for shipped features to
  enablement.[^unsourced] A product-analytics vendor describes little-used features as ones that "need to be improved,
  promoted, or retired".[^pendo]
- Owner: customer success operations.

## How to verify the fix

Feature gate share is reported, and gated requests reach the account team instead of the product backlog.[^unsourced]

## What good looks like

- Every request carries the plan (SKU).[^glcip]
- The product backlog holds only capabilities no plan has.[^unsourced]

## Varies by segment

Where customers buy different plans, one request can block a sale on one plan and already be included on
another.[^unsourced] One published process labels customer requests per product or plan (SKU).[^glcip]

[^glcip]: GitLab Handbook, customer issues prioritization framework (company).
[^pendo]: Pendo, 2019 Feature Adoption Report announcement (vendor).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
