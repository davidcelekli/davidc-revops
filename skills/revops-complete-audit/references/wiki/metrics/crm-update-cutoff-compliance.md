---
type: Metric
title: "CRM update cutoff compliance"
description: "Share of in-scope open opportunities that are current and free of hygiene exceptions at the weekly CRM update cutoff."
status: stable
tags: [operations, pipeline, forecasting]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.revops-operating-system.crm_update_cutoff_compliance
x-revops-synonyms: []
x-revops-hint: "At the weekly cutoff, an in-scope open deal counts only if a forecast field was changed or confirmed since the last cutoff and it has no open exception; deals created since then are judged on exceptions only."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: opportunity, excludes: [self_serve], splits: [owner, team], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hsfc, resource: /sources/hubspot-forecast-tool.md }
  - { id: ff, resource: /sources/flowfuse-forecast-review.md }
  - { id: frgtm, resource: /sources/firstround-gtm-questions-2023.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: weflow, resource: /sources/weflow-pipeline-health.md }
  - { id: rcoop, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: ktogo, resource: /sources/kellblog-to-go-coverage-2021.md }
x-revops-relations:
  - { rel: measures, to: /connective/operating-cadences.md }
  - { rel: measures, to: /connective/revenue-forecasting.md }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "weekly pipeline hygiene review" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "runs the cutoff report; RevOps analysts where there is no sales operations team" }
---

# CRM update cutoff compliance

## Definition

At the weekly CRM update cutoff, the share of open opportunities in the forecast scope that are
current: reviewed by their owner since the previous cutoff and free of hygiene exceptions. It shows
whether the forecast call will run on this week's data or last week's. It measures whether data is
current, not whether it is right; read it next to [forecast accuracy](forecast-accuracy.md). The rule behind it, in the
operator's description of common practice: what isn't in the CRM before the cutoff doesn't
count.[^operator]

## Formula

No source defines this metric; the formula below is this wiki's working definition.[^unsourced]

- **Numerator:** in-scope open opportunities that, at the cutoff, (a) have had a forecast field
  (close date, amount, stage, category or next step) changed or explicitly confirmed since the
  previous cutoff, and (b) carry no open exception (past close date, missing next step or required
  field, no activity in the stale window).
- **Denominator:** open opportunities in the forecast scope at the cutoff: due to close this period
  or next, or in any category above pipeline.
- **Window:** one weekly cutoff; report the latest week and a four-week average.
- **Excluded:** self-serve and consumption revenue not managed as opportunities; deals created since
  the previous cutoff count only on part (b).
- **Person-level variant:** the share of forecasters who submitted before the cutoff. HubSpot's
  forecast tool flags users who haven't updated within a set number of days.[^hsfc]

## When and how it is measured

Weekly, by RevOps, from a snapshot or field history taken at the cutoff, by rep and by
manager.[^operator] The rules it measures are published in a few
places: First Round suggests sellers spend 30 minutes a week updating stages and close dates before
the forecast meeting,[^frgtm] and FlowFuse asks reps to update the CRM forecast before its weekly
review.[^ff] Kellogg, who scrubs in weeks 2, 5 and 8 rather than weekly, bases snapshot metrics on
week 3.[^ktogo]

## Benchmarks

No benchmark for this metric was found. Related context only:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Opportunities in the vendor's customer data | 31% past their close date | 2024-02; vendor's own customer base | Ebsta and Pavilion[^ebsta24] | vendor data |
| HubSpot forecast tool | 8 days: default "not updated" flag | updated 2026-09-09 | HubSpot[^hsfc] | product setting, not a benchmark |

## What good looks like

- A written weekly cutoff exists, and compliance is reported at that time every week.[^operator]
- Remaining exceptions are fixed before the forecast call.[^operator]
- Low compliance is broken down by rep and manager, and repeated misses are discussed in the hygiene review.[^operator]
- The stale window in part (b) is set from the company's own sales cycle; Weflow's 14–21 days without activity is one vendor's example.[^weflow]
- **By company type:** short-cycle teams reach high compliance mostly through automation, such as auto-close rules and push counters.[^rcoop]

## Pitfalls

- **Edits that only touch the record:** a rep moves a close date by a day to count as current. Count pushes, as RevOps Co-op's push counter does,[^rcoop] and require a reason with each date move.[^operator]
- **Automations count as updates:** a record's general last-modified date also changes when automations run. Measure forecast-field history or a "last reviewed" field instead.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hsfc]: HubSpot Knowledge Base, "Set up the forecast tool", updated 2026-09-09.
[^ff]: FlowFuse Handbook, "Forecast review", undated, read 2026-12-11.
[^frgtm]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 2024-02.
[^weflow]: Stelzer, "How to measure sales pipeline health", Weflow, 2026-10-26.
[^rcoop]: RevOps Co-op, "9 easy fixes for better pipeline hygiene", 2025-05-13.
[^ktogo]: Kellogg, "Using to-go coverage to understand pipeline", Kellblog, 2021-04-30.
