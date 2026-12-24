---
type: Metric
title: "Signed paper coverage"
description: "Share of deals marked closed won whose evidence holds a signed order form or contract."
status: draft
tags: [pipeline, forecasting, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.signed_paper_coverage
x-revops-synonyms: []
x-revops-hint: "Closed won deals with a signed or countersigned order form or contract in their evidence / closed won deals in the period; a draft, an unsigned copy or a verbal yes doesn't count."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: closed_in_period, grain: opportunity, splits: [owner, segment], direction: higher_better }
sources:
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/closed-won-handoff.md }
  - { rel: owned_by, to: /roles/deal-desk.md }
---

# Signed paper coverage

## Definition

Whether every win rests on signed paper. In a published stage model closed won means a received signed order form, and a verbal agreement is the stage before.[^gitstages]

## Formula

- **Signed paper coverage** = closed won deals with signed paper in their evidence ÷ closed won deals in the period.[^unsourced]
- List the wins on a verbal yes only apart.[^unsourced]

## When and how it is measured

Monthly and at quarter close, before bookings are reported.[^unsourced]

## Benchmarks

No published benchmark was found. The target is 100%.

## What good looks like

- Closed won can't be set without the signed document attached.[^gitstages]

## Pitfalls

- The signed form may sit in another system: check before calling a win unsupported.[^unsourced]

[^gitstages]: GitLab Handbook, go-to-market resources, stage definitions (read 2026-12-22).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
