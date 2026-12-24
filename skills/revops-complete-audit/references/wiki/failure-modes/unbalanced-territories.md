---
type: Failure Mode
title: "Unbalanced territories"
description: "Territories are drawn on past sales or convenience, so some reps have far more opportunity or workload than others."
status: stable
tags: [territories, segmentation]
x-revops-severity: high
x-revops-effort: L
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: zs, resource: /sources/sellingpower-zs-territory-balance.md }
  - { id: zsinha, resource: /sources/zoltners-sinha-territory-design-2005.md }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: arca, resource: /sources/lopez-perez-rios-mercado-arca-territory-2013.md }
  - { id: dt24, resource: /sources/dynatrace-q4-fy2024-call.md }
  - { id: dt25, resource: /sources/dynatrace-q1-fy2025-call.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/icp-segmentation-territories.md }
  - { rel: signalled_by, to: /metrics/territory-potential-balance.md }
  - { rel: fix_verified_by, to: /metrics/territory-potential-balance.md }
---

# Unbalanced territories

## What happens

Some reps sit on rich patches they can't cover, while others run out of accounts. ZS Associates
found 56% of the territories it studied had a workload 15% or more off the ideal.[^zs] Attainment
then reflects the patch more than the rep, and good accounts in overloaded territories go
unworked.[^unsourced]

At Embotelladoras ARCA, a Mexican Coca-Cola bottler, planners drew route-sales territories by hand,
with compactness first. The authors describe those designs as 20–25 percent imbalanced on customers
and demand, and elsewhere as up to 30 percent off target, so some salesmen and drivers finished
very early and others very late ([case](../cases/public-arca-territory-balance.md)).[^arca] These
were route-sales and delivery territories, measured on customers and demand rather than B2B account
potential, and the figures are the authors' own.[^arca] At Dynatrace, management said in May 2024 that accounts per rep in its Global 500 were
not the density it wanted, while propensity to spend there was significantly higher.[^dt24] The accounts it
then moved to new reps had a significant propensity to spend but little ARR or pipeline, in the
CFO's words ([case](../cases/public-dynatrace-account-resegmentation.md)).[^dt25]

## Signal

- A high share of territories out of balance in
  [territory potential balance](../metrics/territory-potential-balance.md).[^zs]
- Territories drawn on last year's bookings.[^zs]
- Reps in some territories asking for accounts while others have untouched ones.[^unsourced]
- Reps in some territories finishing their day early while others work late, as ARCA's route-sales
  staff did before the redesign.[^arca]

## How to check

Ask ICP-Q03, ICP-Q04 and ICP-Q10. Compute territory potential balance with an agreed potential
estimate: account plans for major accounts, an algorithm where territories hold hundreds of
accounts.[^cichelli]

## Fix

- Redraw on potential, workload and earning potential, weighing each account's potential against
  its cost to serve.[^zs]
- Use a model, then have front-line managers adjust it with local knowledge; across about 1,500
  projects this improved solutions and raised implementation rates.[^zsinha]
- Split dense areas (for example by postal code) among several reps.[^operator]
- Redraw once, at a period boundary, with a set date for moving open opportunities. The maintainer
  waited for quarter end;[^operator] one company finished territories within 3 days of the fiscal
  year turning (self-reported).[^workato]
- Owner: RevOps with sales leadership, using the pack's territory skill.
- Common snag: reps resist losing accounts they have worked, so agree hold-back rules for active
  deals.[^unsourced] Dynatrace moved more than 30% of accounts to new reps in 2024; on the August
  2024 call the CFO said no disruption had been seen (management's account).[^dt24][^dt25]

## How to verify the fix

Fewer territories fall outside 15% of the average at the next check.[^zs]

## What good looks like

- Territories are drawn on account potential and workload, with the potential method written
  down.[^zs][^cichelli]
- Few territories are 15% or more off the ideal.[^zs]
- Managers reviewed the model's proposal before it went live.[^zsinha]
- Territories change once, at a period boundary.[^operator]
- **By company type:** named-account enterprise teams balance by account plan; teams with hundreds
  of accounts per rep use an algorithm.[^cichelli]

## Varies by segment

Applies once there are territories, which the maintainer added only once there were enough reps and
accounts for ownership to matter.[^operator]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interview, 2026-12-10, generalised.
[^zs]: Canaday, "Territorial dominance: perfect balance", Selling Power, 2010, quoting ZS Associates.
[^zsinha]: Zoltners and Sinha, "Sales Territory Design: Thirty Years of Modeling and Implementation", Marketing Science, 2005 (research; abstract).
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^workato]: RevOps FM ep. 36, Cody Guymon (Workato), 2024-06-10 (practitioner, self-reported).
[^arca]: López-Pérez and Ríos-Mercado, "Embotelladoras ARCA Uses Operations Research to Improve Territory Design Plans", Interfaces 43(3), 2013.
[^dt24]: Dynatrace, Q4 fiscal 2024 earnings call, 2024-05-15 (transcript via The Motley Fool).
[^dt25]: Dynatrace, Q1 fiscal 2025 earnings call, 2024-08-07 (transcript via The Motley Fool).
