---
type: Metric
title: "Economic buyer coverage"
description: "Share of planned account plays whose account has an economic buyer on file who was engaged within the set window."
status: draft
tags: [expansion, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.renewal-expansion.economic_buyer_coverage
x-revops-synonyms: []
x-revops-hint: "Plays whose account has an economic buyer contact engaged within the window (90 days by default, a pack default) / plays; a play with no contact at all counts as not covered."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: account, splits: [owner, segment], direction: higher_better }
sources:
  - { id: gitmedd, resource: /sources/gitlab-meddppicc.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: leading_indicator_of, to: /metrics/stakeholders-per-opportunity.md }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Economic buyer coverage

## Definition

Whether the account behind each play has a known, recently engaged economic buyer: the person who owns the budget.[^gitmedd]

## Formula

- **Economic buyer coverage** = plays whose account has an economic buyer engaged within the window ÷ plays.[^unsourced]

## When and how it is measured

Weekly, when plays are set, from the contact list with roles and last-engaged dates.[^unsourced]

## Benchmarks

No published benchmark was found.

## What good looks like

- Every expand play names who signs, or the first step of the play is finding them.[^gitmedd]

## Pitfalls

- Starting with the economic buyer rather than the most responsive contact is a design choice; no source shows it wins more.[^unsourced]
- Role fields are often blank; low coverage may mean an unfilled field.[^unsourced]

[^gitmedd]: GitLab Handbook, MEDDPPICC (page modified 2026-04-28).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
