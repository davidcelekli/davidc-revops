---
type: Metric
title: "Territory potential balance"
description: "How far each territory's opportunity and workload differ from the team average."
status: stable
tags: [territories, segmentation]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.territory_potential_balance
x-revops-synonyms: []
x-revops-hint: "Within one team, a territory is out of balance when its potential or its workload is more than 15% above or below the team average; report the share of territories out of balance."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: territory, splits: [team], direction: lower_better }
sources:
  - { id: zs, resource: /sources/sellingpower-zs-territory-balance.md }
  - { id: zsinha, resource: /sources/zoltners-sinha-territory-design-2005.md }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: sfetm, resource: /sources/salesforce-territory-management-tips.md }
  - { id: gitsops, resource: /sources/gitlab-sales-operations-job-family.md }
x-revops-relations:
  - { rel: measures, to: /connective/icp-segmentation-territories.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "carves territories in annual planning (GitLab handbook)" }
---

# Territory potential balance

## Definition

For one team, how far each territory's potential (the revenue its accounts could produce) and
workload (the time needed to cover them) sit from the team average. Earning potential per rep is
checked as well.[^zs]

## Formula

- Per territory: potential ÷ team-average potential, and workload ÷ team-average workload.
- A territory is out of balance when either is more than 15% above or below the average, the
  threshold ZS used.[^zs]
- Report the share of territories out of balance.

## When and how it is measured

When territories are carved in annual planning, a sales operations task at GitLab.[^gitsops]
Potential comes from an agreed estimate per account: for major accounts, the account plan; for
territories with hundreds of accounts, an algorithm.[^cichelli] Models alone don't settle it,
because objectives conflict; adding front-line managers' local knowledge improved solutions and
raised implementation rates across about 1,500 alignment projects.[^zsinha]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Territories studied by ZS Associates | 56% out of balance (workload 15% or more off the ideal) | 2010 article; no sample given | [^zs] | practitioner (consultancy, trade press) |
| Same | Good alignment claimed to add 2–7% revenue with the same sales force | same | [^zs] | practitioner (consultancy claim) |
| Alignment projects by ZS founders | Method and scale only: about 1,500 projects, 500 companies, 500,000+ territories; no lift figure | 2005, Marketing Science | [^zsinha] | research |

## What good looks like

- Territories are drawn on account potential and workload, not last year's bookings.[^zs]
- The potential method is agreed before territories are drawn, and suits the account count:
  account plans for major accounts, an algorithm for large territories.[^cichelli]
- At each redraw the share of territories more than 15% from the average is reported.[^zs]
- Front-line managers review the model's proposal before it is final.[^zsinha]
- Account owners match territory assignments; in Salesforce assigning a territory doesn't change
  the owner, so the two are reconciled.[^sfetm]

## Pitfalls

- Using last year's bookings instead of potential rewards the rep who already had the best patch.[^zs]
- Potential estimates are guesses too. Agree the method before arguing about the result.[^cichelli]

[^zs]: Canaday, "Territorial dominance: perfect balance", Selling Power, 2010, quoting ZS Associates.
[^zsinha]: Zoltners and Sinha, "Sales Territory Design: Thirty Years of Modeling and Implementation", Marketing Science, 2005 (research; abstract).
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^sfetm]: Salesforce Trailhead, "Get tips and tricks for enterprise territory management", undated.
[^gitsops]: GitLab Handbook, "Sales Operations roles", 2026-10-30 (company).
