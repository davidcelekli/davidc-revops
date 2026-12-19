---
type: Metric
title: "MQL acceptance rate"
description: "Share of MQLs that sales accepts (SAL) rather than rejects, in a cohort."
status: stable
tags: [lead-lifecycle]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.marketing-demand.mql_acceptance_rate
x-revops-synonyms: ["SAL rate", "lead acceptance rate"]
x-revops-hint: "Cohort by the month the lead became an MQL: reached SAL / accepted or rejected; leave out MQLs still inside the acceptance window rather than counting them as rejected."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: entered_in_period, grain: lead, excludes: [items_inside_window], splits: [source, segment, lead_tier, reason], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: pedguide, resource: /sources/pedowitz-sla-guide.md }
  - { id: rework, resource: /sources/rework-sla-template.md }
  - { id: ped2026, resource: /sources/pedowitz-sla-blog-2026.md }
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/marketing-operations.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: measures, to: /areas/marketing.md }
  - { rel: input_to, to: /metrics/lead-stage-conversion-rate.md }
---

# MQL acceptance rate

## Definition

Of the MQLs created in a period, the share a rep accepted and started working (SAL) rather than
rejecting with a reason. Stage definitions and the acceptance window are on
[Lead lifecycle](../connective/lead-lifecycle.md).

## Formula

- Numerator: MQLs in the cohort that reached SAL.
- Denominator: MQLs in the cohort that were accepted or rejected (exclude those still inside the
  acceptance window).
- Cohort by the month the lead became an MQL.

## When and how it is measured

Monthly, by source, segment and score band, with rejection reasons alongside. Templates set the
decision window at 24 hours with a reason,[^pedguide] and rejection feedback within 48
hours.[^ped2026]

## Benchmarks

No independent benchmark found. Targets only:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Maintainer's rule of thumb | Sales accepts roughly 70% or more of MQLs | 2026, B2B software experience | [^operator] | operator |
| Consultancy SLA template | Acceptance 70–90%, revisited quarterly | undated | [^pedguide] | vendor |
| SLA template | Rejection above 30% for two months running triggers a scoring audit within 10 business days (called a placeholder) | 2026 | [^rework] | vendor |

## What good looks like

- Every MQL is accepted or rejected within an agreed window, with a reason.[^pedguide]
- Acceptance runs at about 70% or more.[^operator][^pedguide]
- A written trigger starts a scoring review when rejections run high.[^rework]
- **By company type:** a verbal agreement can work for small teams; one consultancy calls for a
  written SLA above about 20 salespeople,[^ped2026] another at the first sales hire.[^shoutex]

## Pitfalls

- A rate near 100% can mean reps accept everything and reject later, out of sight. Read it beside
  SAL-to-SQL conversion ([Lead stage conversion rate](lead-stage-conversion-rate.md)).

[^operator]: Operator interview, 2026-12-10, generalised.
[^pedguide]: The Pedowitz Group, "What SLAs should exist between sales and marketing", undated.
[^rework]: Rework, "Marketing–sales SLA template", updated 2026-05-04.
[^ped2026]: The Pedowitz Group, "How to write a sales and marketing SLA", 2026-04-23.
[^shoutex]: ShoutEx, "Marketing and sales SLA", data checked 2026-09-26.
