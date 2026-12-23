---
type: Metric
title: "Commit bridge"
description: "The movement of the commit forecast from one call to the next, broken into named moves per deal that add up exactly."
status: draft
tags: [pipeline, forecasting, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.commit_bridge
x-revops-synonyms: ["commit waterfall"]
x-revops-hint: "Commit at the previous call plus new and moved-up deals and amount increases, less moved-down, closed, pushed, removed deals and decreases, must equal commit now; every move names its deal."
x-revops-spec: { kind: amount, unit: currency, aggregation: sum, window: period, cohort: snapshot_in_period, grain: forecast, splits: [owner], direction: context }
sources:
  - { id: fullcast, resource: /sources/fullcast-pipeline-change.md }
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/revenue-forecasting.md }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "weekly forecast call" }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Commit bridge

## Definition

A waterfall from last call's commit to this call's, with every change attributed to a deal and a move: new, moved up, amount changed, moved down, closed won or lost, pushed out of the period, removed.[^fullcast]

## Formula

- Commit now = commit at the previous call + new + moved up + increases − moved down − closed − pushed − removed − decreases.[^fullcast]
- The moves must balance exactly; a bridge that doesn't balance is a data problem.[^unsourced]
- Flag deals that moved into commit with no buyer-side evidence dated after the previous call.[^unsourced]

## When and how it is measured

Weekly, between forecast calls; managers review commit and best case weekly.[^gitcmr]

## Benchmarks

No benchmark applies: the bridge is a reconciliation, not a rate.

## What good looks like

- Each week's call opens with the bridge, and each upward move names the buyer evidence behind it.[^unsourced]

## Pitfalls

- Rebuilding last week's commit from today's data hides the moves: keep the snapshot.[^unsourced]

[^fullcast]: Fullcast, pipeline change report documentation, 2026 (vendor).
[^gitcmr]: GitLab Handbook, commercial manager operating rhythm.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
