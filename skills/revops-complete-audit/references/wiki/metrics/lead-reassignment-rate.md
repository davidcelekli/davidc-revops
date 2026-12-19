---
type: Metric
title: "Lead reassignment rate"
description: "Share of routed leads whose owner changes after the first assignment."
status: stable
tags: [lead-lifecycle]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.marketing-demand.lead_reassignment_rate
x-revops-synonyms: ["lead re-routing rate"]
x-revops-hint: "Leads routed in the period whose owner changed after first assignment / leads routed in the period; planned handoffs such as BDR to account executive are not reassignments. Needs owner field history."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: entered_in_period, grain: lead, excludes: [planned_handoffs], splits: [routing_rule, reason], direction: lower_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: sfassign, resource: /sources/salesforce-assignment-rules.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/sales-operations.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
---

# Lead reassignment rate

## Definition

Of the leads routed in a period, the share reassigned to a different owner after the first
assignment, excluding planned handoffs (BDR to account executive). Routing rules are on
[Lead lifecycle](../connective/lead-lifecycle.md).

## Formula

- Numerator: routed leads with an owner change that was not a planned handoff.
- Denominator: leads routed in the period.

## When and how it is measured

Monthly, by routing rule, with a reason for each reassignment. Needs field history on the owner
field.

## Benchmarks

No published benchmark found.

## What good looks like

- Each reassignment has a reason code, and recurring reasons lead to a routing-rule fix.[^unsourced]
- Records owned by deactivated users are rerouted on a schedule, not by hand.[^leandata]
- Unmatched leads go to a named default owner who works that queue, not to whoever ran the
  import.[^sfassign]

## Pitfalls

- Where accounts are named, each reassignment usually points to an account-matching problem rather
  than a capacity one.[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated.
[^sfassign]: Salesforce Help, "Set up assignment rules", undated.
