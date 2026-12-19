---
type: Metric
title: "Recycled lead reactivation rate"
description: "Share of leads sent to nurture or recycled that reach MQL again within a set period."
status: stable
tags: [lead-lifecycle]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.marketing-demand.recycled_lead_reactivation_rate
x-revops-synonyms: []
x-revops-hint: "Cohort by the date leads were moved to nurture or recycled; count those that reach MQL again within the stated window (e.g. 6 or 12 months)."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: stated, cohort: entered_in_period, grain: lead, splits: [reason], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hubspot, resource: /sources/hubspot-lifecycle-stages.md }
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/marketing-operations.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
---

# Recycled lead reactivation rate

## Definition

Of the leads moved to nurture or recycled in a period, the share that re-qualify (reach MQL again)
within a set window, for example 6 or 12 months. Nurture and recycle rules are on
[Lead lifecycle](../connective/lead-lifecycle.md).

## Formula

- Numerator: leads in the cohort that reached MQL again within the window.
- Denominator: leads moved to nurture or recycled in the cohort period.

## When and how it is measured

Quarterly, by nurture reason. In the maintainer's experience every nurtured lead carries a reason
and a cooling period, after which it goes back to the start, so both are available to cut by.[^operator]

## Benchmarks

No published benchmark found.

## What good looks like

- Every lead leaving active follow-up has an outcome by an agreed day (for example day 10): SQL,
  disqualified with a reason, or recycled.[^shoutex]
- Recycling is a defined step, because CRMs move the lifecycle stage forward only; moving it back
  means clearing it first.[^hubspot]
- A recycled lead keeps its history and original source and comes back flagged as returning.[^unsourced]

## Pitfalls

- A recycled lead that returns without its history looks new and inflates new-lead counts.

[^operator]: Operator interview, 2026-12-10, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hubspot]: HubSpot Knowledge Base, "Use contact and company lifecycle stages", updated 2026-10-20.
[^shoutex]: ShoutEx, "Marketing and sales SLA", data checked 2026-09-26.
