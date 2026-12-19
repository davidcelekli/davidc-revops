---
type: Metric
title: "Time to assignment"
description: "Time from a lead becoming routable to it having a named owner who has been alerted."
status: stable
tags: [lead-lifecycle, routing]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.marketing-demand.time_to_assignment
x-revops-synonyms: ["lead routing time"]
x-revops-hint: "From the lead becoming routable (hand-raise or MQL) to a named owner assigned and alerted; a catch-all queue or default owner counts as unassigned. Report median and 90th percentile per intent tier."
x-revops-spec: { kind: duration, unit: minutes, aggregation: percentile, stats: [median, p90], clock: calendar, window: period, cohort: entered_in_period, grain: lead, splits: [lead_tier], direction: lower_better }
sources:
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
  - { id: hsrotate, resource: /sources/hubspot-rotate-owners.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: sfassign, resource: /sources/salesforce-assignment-rules.md }
  - { id: workato, resource: /sources/workato-lead-response.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/sales-operations.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
---

# Time to assignment

## Definition

The time between the moment a lead becomes routable (a hand-raise, or reaching MQL) and the moment a
named person owns it and has been alerted. It splits [Time to first touch](time-to-first-touch.md)
into routing delay and rep delay. Targets are on [Lead lifecycle](../connective/lead-lifecycle.md).

## Formula

- Per lead: owner-assigned timestamp minus routable timestamp.
- Report the median and 90th percentile per intent tier. A catch-all queue or default owner counts as
  unassigned, not assigned.

## When and how it is measured

Weekly, from owner field history.

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Vendor SLA guide (target) | Route and alert a high-intent lead within 5 minutes | 2026 | [^shoutex] | vendor |
| B2B companies, by tooling (response, not assignment) | Average reply 3h32m with a routing tool, nearly 13 hours without | 2026; 114 companies | [^workato] | vendor |

No measured benchmark for assignment time alone was found.

## What good looks like

- High-intent leads are routed and the owner alerted within minutes.[^shoutex]
- Unmatched leads land with a watched fallback owner, because rule engines send them to a default
  owner otherwise.[^sfassign]
- Round robin assigns only to active users, and records owned by deactivated users are reassigned on
  a schedule.[^hsrotate][^leandata]

## Pitfalls

- Time spent in a queue or with a default owner looks like an assignment unless it is excluded.

[^shoutex]: ShoutEx, "Marketing and sales SLA", data checked 2026-09-26.
[^workato]: Workato, "B2B lead response times across 114 companies", 2026-03-19 (vendor).
[^hsrotate]: HubSpot Knowledge Base, "Assign and rotate record owners using workflows", undated.
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated.
[^sfassign]: Salesforce Help, "Set up assignment rules", undated.
