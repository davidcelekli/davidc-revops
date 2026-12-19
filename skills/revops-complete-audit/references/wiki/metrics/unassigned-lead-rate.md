---
type: Metric
title: "Unassigned lead rate"
description: "Share of routable leads sitting with a default owner, a catch-all queue or no owner."
status: stable
tags: [lead-lifecycle, routing]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.marketing-demand.unassigned_lead_rate
x-revops-synonyms: []
x-revops-hint: "Of routable leads only, count as unassigned any owned by a default owner, a queue, an inactive user or nobody; report how long they have sat there."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: lead, direction: lower_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: sfassign, resource: /sources/salesforce-assignment-rules.md }
  - { id: hsrotate, resource: /sources/hubspot-rotate-owners.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/sales-operations.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
---

# Unassigned lead rate

## Definition

Of the routable leads at a point in time, or created in a period, the share whose owner is a default
owner, a queue, an inactive user or blank. Routing rules are on
[Lead lifecycle](../connective/lead-lifecycle.md).

## Formula

- Numerator: routable leads owned by a default owner, a queue, an inactive user, or nobody.
- Denominator: routable leads.
- Report how long they have sat there as well.

## When and how it is measured

Daily, with an alert to a named owner above an agreed level.

## Benchmarks

No published benchmark found. The target is close to zero for leads older than the routing
SLA.[^unsourced]

## What good looks like

- Assignment rules end in a default owner who works that queue daily, because unmatched records
  (including imports) go there.[^sfassign]
- Records owned by deactivated users are found and reassigned on a schedule.[^leandata]
- Round robin assigns only to active users.[^hsrotate]

## Pitfalls

- Leads owned by deactivated users have a non-blank owner field, so count them explicitly; a
  scheduled job can find them.[^leandata]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^sfassign]: Salesforce Help, "Set up assignment rules", undated.
[^hsrotate]: HubSpot Knowledge Base, "Assign and rotate record owners using workflows", undated.
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated.
