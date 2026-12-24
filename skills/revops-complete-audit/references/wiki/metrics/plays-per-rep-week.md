---
type: Metric
title: "Plays per rep per week"
description: "Number of new account plays scheduled for each rep this week, against the weekly cap."
status: draft
tags: [capacity, expansion]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.renewal-expansion.plays_per_rep_week
x-revops-synonyms: []
x-revops-hint: "Count of plays scheduled per rep in the week; compare with the cap (10 by default, derived from about 1,500 selling hours a year at about 3 hours per play, a pack assumption)."
x-revops-spec: { kind: count, unit: count, aggregation: count, window: period, cohort: none, grain: seller, splits: [owner], direction: band }
sources:
  - { id: wbd, resource: /sources/winning-by-design-target-account-list.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/gtm-planning-quotas.md }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Plays per rep per week

## Definition

How many new plays each rep is asked to run in a week. Reps have roughly 1,500 selling hours a year, so a list longer than the week allows isn't a plan.[^wbd]

## Formula

- Per rep: plays scheduled this week.[^unsourced]
- Cap = weekly selling hours ÷ hours per play; 1,500 ÷ 50 weeks ≈ 30 hours, ÷ about 3 hours ≈ 10.[^wbd][^unsourced]

## When and how it is measured

Weekly, when the play list is set.[^unsourced]

## Benchmarks

No benchmark: the cap is derived, and the hours per play is an assumption.

## What good looks like

- Plays past the cap are deferred to a named week, with protect plays first.[^unsourced]

## Pitfalls

- Hours per play differ by motion; set it from your own data.[^unsourced]

[^wbd]: Winning by Design, calculating your target account list (practitioner).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
