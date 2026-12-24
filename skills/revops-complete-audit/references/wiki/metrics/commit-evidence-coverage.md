---
type: Metric
title: "Commit evidence coverage"
description: "Share of open commit deals, by count and value, whose written evidence meets the commit rule: signer, decision process and paper process confirmed in the buyer's own words."
status: draft
tags: [pipeline, forecasting, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.commit_evidence_coverage
x-revops-synonyms: ["evidenced commit share"]
x-revops-hint: "Open commit deals whose evidence meets every commit requirement / open commit deals; confirmed means the buyer's own quoted words, never a rep note; report value-weighted beside the count."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: opportunity, splits: [owner, segment], direction: higher_better }
sources:
  - { id: gitmedd, resource: /sources/gitlab-meddppicc.md }
  - { id: sloftcat, resource: /sources/salesloft-forecast-categories.md }
  - { id: bonney, resource: /sources/bonney-2020-sales-forecast-assessments.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/revenue-forecasting.md }
  - { rel: leading_indicator_of, to: /metrics/commit-slip-rate.md, note: "commit without evidence is what slips" }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "weekly forecast call" }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Commit evidence coverage

## Definition

The share of deals in the commit category whose written evidence supports commit. Commit needs the economic buyer, the decision process and the paper process confirmed by the buyer's own words, a champion at least indicated, a close date in the period, a dated next step and recent buyer contact.[^gitmedd][^sloftcat]

## Formula

- **Commit evidence coverage** = open commit deals meeting every commit requirement ÷ open commit deals, at the as-of date.[^unsourced]
- Report the same ratio by value beside the count, and per owner.[^unsourced]
- Confirmed means a quote from a buyer-side email or a buyer speaker in a transcript that is found word for word in the evidence. A rep's note counts as partial.[^unsourced]

## When and how it is measured

Before each forecast call, from the opportunity export and the deals' emails, notes, transcripts and order forms.[^unsourced] Frontline assessments become the forecast and are often inaccurate, so the evidence is checked independently of the rep's category.[^bonney]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Commit expected to close | about 90% | 2021 blog | [^sloftcat] | vendor |

No published benchmark for evidence coverage itself was found. The 90% figure is what commit should convert at, not a coverage target.

## What good looks like

- Every commit deal has a named signer in the buyer's words and a dated paper path.[^gitmedd]
- The gap between stated and evidenced commit is reviewed deal by deal on the call, not averaged away.[^unsourced]

## Pitfalls

- Counting CRM fields filled in as evidence: a field saying "EB confirmed" is the rep's claim.[^unsourced]
- Teams with no recorded calls will show low coverage from missing evidence, not missing qualification; say which.[^unsourced]

[^gitmedd]: GitLab Handbook, MEDDPPICC (page modified 2026-04-28).
[^sloftcat]: Salesloft, defining sales forecast categories, 2021 (vendor).
[^bonney]: Bonney et al., Industrial Marketing Management, 2020 (abstract).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
