---
type: Metric
title: "Lead distribution balance"
description: "How evenly routed leads are spread across the reps in a team, adjusted for each rep's capacity."
status: stable
tags: [lead-lifecycle, routing]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.marketing-demand.lead_distribution_balance
x-revops-synonyms: []
x-revops-hint: "Per rep: leads received / leads expected from the rep's weight and available days; report the lowest and highest ratio within one team and lead tier, never across tiers."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: ratio_of_counts, stats: [min, max], window: period, cohort: none, grain: seller, splits: [team, lead_tier], direction: band }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hsrotate, resource: /sources/hubspot-rotate-owners.md }
  - { id: zs, resource: /sources/sellingpower-zs-territory-balance.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/sales-operations.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
---

# Lead distribution balance

## Definition

For one team and period, how far each rep's share of routed leads differs from their intended share,
equal or weighted by capacity. Routing rules are on [Lead lifecycle](../connective/lead-lifecycle.md).

## Formula

- Per rep: leads received ÷ leads the rep should have received, given their weight and the days they
  were available.
- Report the lowest and highest ratio across reps, for the same team and lead tier.

## When and how it is measured

Monthly, by team and lead tier, from owner-assignment history.

## Benchmarks

No published benchmark found. Built-in round robin assigns equally within a team, and only to
active, paid users, so any intended weighting has to be set up separately.[^hsrotate]

## What good looks like

- Each rep's intended share is written down and set up in the routing tool.[^hsrotate]
- Leads go only to active users; records owned by people who left are swept on a schedule.[^hsrotate][^leandata]
- Manual reassignment to fix imbalance is rare.[^unsourced]
- **By company type:** enterprise and field teams route by named account, so balance is judged on
  territory potential, workload and earning potential rather than lead counts.[^zs]

## Pitfalls

- An even count can still be unfair if one rep gets the low-quality leads; check balance by tier.

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hsrotate]: HubSpot Knowledge Base, "Assign and rotate record owners using workflows", undated.
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated.
[^zs]: Canaday, "Territorial dominance: perfect balance", Selling Power, 2010, quoting ZS Associates.
