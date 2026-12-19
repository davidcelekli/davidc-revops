---
type: Metric
title: "Pipeline per SDR"
description: "Value of qualified pipeline created per ramped SDR per year: the output measure for a business development team."
status: stable
tags: [sdr, capacity]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.marketing-demand.pipeline_per_sdr
x-revops-synonyms: []
x-revops-hint: "SDR-sourced opportunities accepted by an AE, at their value when sales-qualified, over trailing 12 months / average ramped SDRs, counting ramping SDRs at their ramp fraction; leave out AE-rejected and AE-created deals."
x-revops-spec: { kind: amount, unit: currency_per_person, aggregation: formula, window: trailing_12m, cohort: entered_in_period, grain: seller, excludes: [unqualified_opportunities, duplicates], splits: [owner, team], inputs: [], direction: higher_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bridge, resource: /sources/bridge-group-sdr-2025.md }
  - { id: gitsdr, resource: /sources/gitlab-sales-development-handbook.md }
  - { id: vercel, resource: /sources/saastr-vercel-coo.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: dbx5, resource: /sources/saastr-databricks-gabrisko-5-2026.md }
  - { id: dbx10, resource: /sources/saastr-databricks-gabrisko-top10-2026.md }
x-revops-relations:
  - { rel: measures, to: /areas/sdr-bdr.md }
  - { rel: input_to, to: /metrics/capacity-coverage.md, note: "SDR output feeds the AE capacity plan" }
  - { rel: reviewed_in, to: /connective/operating-cadences.md }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Pipeline per SDR

## Definition

The value of pipeline that SDRs created and account executives accepted in a year, divided by the number of ramped SDRs. It combines meetings, conversion and deal size in one number; the main survey reports it alongside meeting quotas and deal size.[^bridge]

## Formula

- Numerator: value of SDR-sourced opportunities accepted by an AE in the period, at the value recorded when the opportunity became sales-qualified.[^gitsdr]
- Denominator: average ramped SDRs in the period (count a ramping SDR at their ramp fraction).
- Window: trailing twelve months, or annualised from a quarter.
- Excluded: opportunities the AE rejected, duplicates, and AE-created opportunities.
- Decomposition: meetings held × share converted to opportunities × average opportunity value.

## When and how it is measured

Monthly per SDR and team, with the three parts shown, so a change can be traced to volume, conversion or deal size. One public company anchors SDR goals to meetings, sales-accepted opportunities and stage-1 net ARR.[^gitsdr]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| B2B companies, mostly North American SaaS, median revenue $47M | $3.78M pipeline per SDR a year (from $2.83M in 2022); the rise is driven by average deal size ($44K vs $27K), not more meetings | 2025, 351 companies | [^bridge] | survey |
| Same | Median monthly quota 10 meetings held (introductory model 16.0, fully qualified 9.0), or 6 converted to stage 1; down 40% since 2018 | 2025, 351 companies | [^bridge] | survey |
| Same | 112 activities and 4.1 quality conversations per SDR a day | 2025, 351 companies | [^bridge] | survey |
| Rippling | 1,300 outbound demos in one month from a 150-person SDR team | undated talk, one company | [^rippling] | practitioner |
| Monaco (AI-native start-up) | One SDR books about 400 outbound meetings a month, with research and email automated | 2026 talk, one company (the host's) | [^dbx5] | practitioner |
| Databricks | SDR headcount held flat while AEs and solutions architects were added | 2026 talk, one company | [^dbx10] | practitioner |
| Vercel | SDR quotas rose 30% the quarter after automating 30 SDR workflows | 2026, self-reported, one company | [^vercel] | practitioner |

## What good looks like

- Pipeline per SDR is reported with its three parts, so growth from bigger deals isn't mistaken for better prospecting.[^bridge]
- Only AE-accepted pipeline counts.[^gitsdr]
- The figure feeds the AE capacity plan.[^unsourced]
- **By company type:** higher deal sizes raise the figure without more meetings;[^bridge] automation can lift per-SDR output, as at Vercel and Monaco (self-reported);[^vercel][^dbx5] large outbound teams track demos per month as the volume driver.[^rippling]

## Pitfalls

- A rise driven by deal size alone, as in the 2025 survey, hides flat productivity.[^bridge]
- Counting pipeline at a later, inflated value rather than the value when it was qualified.[^gitsdr]
- Comparing inbound and outbound SDRs on one number; their deal sizes and conversion differ.[^unsourced]
- Reading automation-era per-SDR figures (hundreds of meetings a month) against human-only teams.[^dbx5][^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^bridge]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06 (survey of 351 companies).
[^gitsdr]: GitLab Handbook, "Sales development", modified 2026-12-01.
[^vercel]: SaaStr, "Top 5 learnings from Vercel's COO", 2026 (self-reported).
[^rippling]: SaaStr, Rippling's growth tactics at scale, undated.
[^dbx5]: SaaStr, Databricks CRO Ron Gabrisko, 5 learnings, 2026-10-28 (practitioner; Monaco is the host's company).
[^dbx10]: SaaStr, Databricks CRO Ron Gabrisko, top 10 learnings, 2026-11-28 (practitioner).
