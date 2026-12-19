---
type: Metric
title: "Lead disposition coverage"
description: "Share of worked leads that reach an outcome (qualified, disqualified, nurture or recycled) within the SLA window."
status: stable
tags: [lead-lifecycle]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.marketing-demand.lead_disposition_coverage
x-revops-synonyms: []
x-revops-hint: "Cohort by SAL entry date; count only SALs whose SLA window (N days) has closed, and a lead counts if it reached SQL or an exit status with a reason by day N."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, clock: calendar, window: stated, cohort: entered_in_period, grain: lead, excludes: [items_inside_window], splits: [owner, team], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/sales-operations.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
---

# Lead disposition coverage

## Definition

Of the leads that entered SAL in a period, the share that had an outcome (SQL, or an exit status
with a reason) by the end of the SLA window. Statuses and the window are on
[Lead lifecycle](../connective/lead-lifecycle.md).

## Formula

- Numerator: SALs in the cohort with an exit status or SQL by day N of the SLA.
- Denominator: SALs in the cohort whose SLA window has closed.

## When and how it is measured

Weekly, by rep and team.

## Benchmarks

No published benchmark found. In the maintainer's experience the target is close to 100%: every
lead ends with an outcome.[^operator] One guide's window: by day 10 every lead is an SQL,
disqualified with a reason, or recycled; some teams allow 14 days.[^shoutex]

## What good looks like

- Nearly every SAL has an outcome by the end of the window.[^operator]
- The window is written down.[^shoutex]
- Every non-SQL outcome has a reason code, and "Other" is a small share.[^unsourced]

## Pitfalls

- "Other" as a reason code hides the real reasons; watch its share.

[^operator]: Operator interview, 2026-12-10, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^shoutex]: ShoutEx, "Marketing and sales SLA", data checked 2026-09-26.
