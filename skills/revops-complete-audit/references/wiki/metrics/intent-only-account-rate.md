---
type: Metric
title: "Intent-only account rate"
description: "Share of accounts with a fresh signal whose only fresh signals are third-party intent or hiring data."
status: draft
tags: [expansion, marketing]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.marketing-demand.intent_only_account_rate
x-revops-synonyms: []
x-revops-hint: "Accounts whose only signals inside the window are third-party intent or hiring / accounts with any signal inside the window; intent older than its expiry (30 days, a pack default) is dropped first."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: account, splits: [owner, segment], direction: context }
sources:
  - { id: forr, resource: /sources/forrester-intent-data-providers-2025.md }
  - { id: gitpql, resource: /sources/gitlab-product-principles-pql.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: owned_by, to: /roles/marketing-operations.md }
---

# Intent-only account rate

## Definition

How much of the signal behind a team's account list is third-party intent rather than the customer's own usage or a hand-raise. First-party usage and hand-raises are the triggers for product-qualified leads.[^gitpql]

## Formula

- Drop intent signals older than the expiry.[^unsourced]
- **Intent-only account rate** = accounts whose remaining signals are all intent or hiring ÷ accounts with any remaining signal.[^unsourced]

## When and how it is measured

Weekly, from the signal feed.[^unsourced] Intent loses value quickly, so stale intent is removed before counting.[^forr]

## Benchmarks

No published benchmark was found.

## What good looks like

- Intent raises the priority of an account that already has a first-party signal; it doesn't start a play alone.[^unsourced]

## Pitfalls

- A high rate means plays rest on bought data; check before adding reps to work it.[^unsourced]

[^forr]: Forrester, how to evaluate intent data providers, 2025-07-01 (analyst blog).
[^gitpql]: GitLab Handbook, product principles (company).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
