---
type: Metric
title: "Owned account touch rate"
description: "Share of planned outbound touches that the rules of engagement block or re-route because the account is a customer, has an open opportunity, or was recently worked by another owner."
status: draft
tags: [compliance, outbound]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.marketing-demand.owned_account_touch_rate
x-revops-synonyms: []
x-revops-hint: "Planned touches matched to an account that the rules of engagement block or re-route (customer, open opportunity or renewal, another owner active in 30 days, partner registration) / planned touches matched to an account."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: none, grain: record, splits: [owner, reason], direction: lower_better }
sources:
  - { id: gitsdr, resource: /sources/gitlab-sales-development-handbook.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/sdr-bdr.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Owned account touch rate

## Definition

How much of a planned outbound list lands on accounts someone else already works. A published sales development handbook checks for an existing customer, an open opportunity and activity in the last 30 days before reaching out.[^gitsdr]

## Formula

- **Owned account touch rate** = touches blocked or re-routed ÷ touches matched to an account.[^unsourced]

## When and how it is measured

Before each sequence launch, from the send list and the account ownership export.[^unsourced]

## Benchmarks

No published benchmark was found.

## What good looks like

- Lists are checked against ownership before launch, and blocked touches go to the owner.[^gitsdr]

## Pitfalls

- Matching on company names misses owned accounts; match on domain.[^unsourced]

[^gitsdr]: GitLab Handbook, sales development (company).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
