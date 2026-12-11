---
type: Failure Mode
title: "Unbalanced territories"
description: "Territories are drawn on past sales or convenience, so some reps have far more opportunity or workload than others."
status: stable
tags: [territories, segmentation]
x-revops-severity: high
x-revops-effort: L
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: zs, resource: /sources/sellingpower-zs-territory-balance.md }
  - { id: zsinha, resource: /sources/zoltners-sinha-territory-design-2005.md }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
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

## Signal

- A high share of territories out of balance in
  [territory potential balance](../metrics/territory-potential-balance.md).[^zs]
- Territories drawn on last year's bookings.[^zs]
- Reps in some territories asking for accounts while others have untouched ones.[^unsourced]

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
  deals.[^unsourced]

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
