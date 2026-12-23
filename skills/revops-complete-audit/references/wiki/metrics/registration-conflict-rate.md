---
type: Metric
title: "Registration conflict rate"
description: "Share of approved deal registrations that conflict: a later registration for an account and product another partner already holds, a second sourced registration on one opportunity, or one filed after the account was already in the direct pipeline."
status: draft
tags: [partners, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.registration_conflict_rate
x-revops-synonyms: []
x-revops-hint: "Approved registrations that are the later party in a cross-partner overlap, a second sourced registration on one opportunity, or registered after a direct opportunity existed / approved registrations."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: record, splits: [source, segment], direction: lower_better }
sources:
  - { id: gitops, resource: /sources/gitlab-channel-operations.md }
  - { id: sem, resource: /sources/semgrep-deal-registration-rules.md }
  - { id: nf, resource: /sources/nightfall-deal-registration-terms.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/deal-desk.md }
  - { rel: owned_by, to: /roles/deal-desk.md }
---

# Registration conflict rate

## Definition

How often approved registrations break the programme's own rules on who registered first and what was already in the pipeline. Programmes approve the first registering partner, allow one sourced registration per opportunity, and refuse deals already in the vendor's pipeline.[^nf][^gitops][^sem]

## Formula

- **Registration conflict rate** = approved registrations in conflict ÷ approved registrations.[^unsourced]
- A pending registration can be the later party, never the earlier, protecting one.[^unsourced]

## When and how it is measured

Weekly, from the registration and opportunity exports, matching accounts on domain.[^unsourced]

## Benchmarks

No published benchmark was found.

## What good looks like

- Conflicts are found at approval, not when the commission is paid.[^unsourced]

## Pitfalls

- Account matching on names misses conflicts; match on domain.[^unsourced]
- First to register is one factor among several in some programmes, not the whole rule.[^unsourced]

[^gitops]: GitLab Handbook, channel operations (company programme).
[^sem]: Semgrep, deal registration program rules (company programme).
[^nf]: Nightfall AI, deal registration terms (company programme).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
