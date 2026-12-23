---
type: Metric
title: "Days since buyer evidence"
description: "Days from the last buyer-side email, call line or document on an opportunity to the as-of date."
status: draft
tags: [pipeline, forecasting, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.days_since_buyer_evidence
x-revops-synonyms: ["buyer silence"]
x-revops-hint: "Calendar days from the latest dated item written or spoken by the buyer's side to the as-of date; seller emails and rep notes don't reset it."
x-revops-spec: { kind: duration, unit: days, aggregation: median, stats: [median, share_over_target], clock: calendar, window: point_in_time, cohort: active_at_date, grain: opportunity, splits: [forecast_category, owner], direction: lower_better }
sources:
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: leading_indicator_of, to: /metrics/close-date-push-rate.md }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Days since buyer evidence

## Definition

How long the buyer has been silent on a deal. Only the buyer's own emails, transcript lines and documents count; outreach from the seller doesn't.[^unsourced]

## Formula

- Per deal: as-of date − date of the latest buyer-side item.[^unsourced]
- Report the median for commit and best case, and the share over the team's limit (14 days by default in the deal inspection skill, a pack default).[^unsourced]

## When and how it is measured

Before each weekly forecast call; managers review commit and best case weekly in a published operating rhythm, so two weeks covers one missed call.[^gitcmr]

## Benchmarks

No published benchmark was found.

## What good looks like

- No commit deal goes into a forecast call with the buyer silent for longer than the team's limit without that being said on the call.[^unsourced]

## Pitfalls

- Activity logs often record the seller's emails as touches; count buyer replies only.[^unsourced]
- Deals worked mostly by phone with no logged notes look silent: say so.[^unsourced]

[^gitcmr]: GitLab Handbook, commercial manager operating rhythm.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
