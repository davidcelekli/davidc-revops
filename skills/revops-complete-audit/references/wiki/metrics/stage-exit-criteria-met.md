---
type: Metric
title: "Stage exit criteria met"
description: "Share of open opportunities whose written evidence meets the exit criteria of the stage the CRM shows them in."
status: draft
tags: [pipeline, forecasting, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.stage_exit_criteria_met
x-revops-synonyms: []
x-revops-hint: "Open deals whose evidence meets every exit criterion of their CRM stage and all earlier stages / open deals with a recognised stage; filled-in fields alone don't count as evidence."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: opportunity, splits: [stage, owner], direction: higher_better }
sources:
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: input_to, to: /metrics/commit-evidence-coverage.md, note: "commit also needs the late-stage criteria" }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Stage exit criteria met

## Definition

Whether a deal has earned its stage: the buyer facts each stage requires are present in the evidence. Exit criteria add up, so a late stage needs every earlier stage's criteria as well.[^gitstages]

## Formula

- **Stage exit criteria met** = open deals whose evidence meets the cumulative exit criteria of their CRM stage ÷ open deals with a recognised stage.[^unsourced]
- Report by stage; the deals that fail name the one criterion that blocks them.[^unsourced]

## When and how it is measured

Weekly, before pipeline reviews, from the evidence each deal holds.[^unsourced] A published stage model lists what must be completed before each stage and lets stages move only forward.[^gitstages]

## Benchmarks

No published benchmark was found.

## What good looks like

- Each stage's criteria are written down, and a deal that moves without them is visible the same week.[^gitstages]

## Pitfalls

- A deal ahead of its evidence is often a field nobody filled in, not inflation: ask before correcting.[^unsourced]
- Different stage models need their own criteria; don't apply MEDDPICC defaults to a transactional motion unchanged.[^unsourced]

[^gitstages]: GitLab Handbook, go-to-market resources, stage definitions (read 2026-12-22).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
