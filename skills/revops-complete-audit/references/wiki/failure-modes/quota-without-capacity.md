---
type: Failure Mode
title: "Quotas set top-down without a capacity check"
description: "The revenue target is divided among sellers as quota without checking it against ramped capacity, pipeline and attainment history."
status: stable
tags: [planning, quotas, sales]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: kcap, resource: /sources/kellblog-capacity-model-2020.md }
  - { id: rre, resource: /sources/kellblog-ramped-rep-equivalents-2018.md }
  - { id: agquota, resource: /sources/alexander-group-quota-practices.md }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: tunmed, resource: /sources/tunguz-median-attainment-2021.md }
  - { id: rimpact, resource: /sources/revops-impact-capacity-planning-2025.md }
  - { id: tun6, resource: /sources/tunguz-six-month-quotas-2018.md }
  - { id: echai, resource: /sources/echai-hybrid-comp.md }
  - { id: marvell, resource: /sources/sec-marvell-pull-ins-order-2019.md }
  - { id: wfsof, resource: /sources/doj-wells-fargo-statement-of-facts-2020.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/gtm-planning-quotas.md }
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: signalled_by, to: /metrics/capacity-coverage.md }
  - { rel: signalled_by, to: /metrics/quota-attainment.md }
  - { rel: fix_verified_by, to: /metrics/quota-attainment.md }
  - { rel: causes, to: /failure-modes/forecast-bias.md, note: "pressure to show the target in the forecast" }
---

# Quotas set top-down without a capacity check

## What happens

The board target is divided by the number of sellers, plus an uplift, and that becomes quota. Nobody checks whether the team in seat, at its real ramp and productivity, with the pipeline it can get, can deliver it, and the miss is blamed on selling.[^kcap] Planning on mean rather than median attainment makes it worse: planning at 80% and achieving 50% means hiring about 40% too few AEs.[^tunmed]

Quota setting is the problem sales compensation leaders name most often: more than half of companies in one consultancy's survey, 59% in 2015.[^agquota]

Two public cases show the pattern, though neither is a B2B quota plan:

- At [Marvell](../cases/public-marvell-quarter-end-pull-ins.md), senior management replaced bottom-up targets with top-down ones in the fiscal 2016 operating plan in late 2014, over sales staff's protests that they were unrealistic.[^marvell] Facing a gap against guidance, it pulled future sales into each quarter with rebates, discounts and free product: $24 million in Q4 FY2015, rising to $77 million in Q2 FY2016.[^marvell]
- At [Wells Fargo](../cases/public-wells-fargo-unattainable-sales-goals.md)'s Community Bank (retail product goals, not B2B quotas), plans were raised nearly every year through 2013, although by about 2010 parts of the bank saw them as far above market opportunity and by 2012 regional executives were regularly objecting.[^wfsof]

## Signal

- Few ramped sellers reach quota, year after year. For context, 48% of AEs were at quota in one 2026 survey, so a low share is common, not proof of this failure.[^bridgeae]
- The plan assumes every head is fully productive from the start date.[^rre]
- Nobody can show the bottom-up capacity number next to the target.[^kcap]
- Mid-year quota relief is common.[^cichelli]
- Goals are cut during the year and sellers still largely miss the lowered number, as at Wells Fargo from 2012.[^wfsof]

## How to check

Ask PLN-Q01 to PLN-Q03. Rebuild capacity for the current year from actual heads, hire dates, measured ramp and attrition, and compare it with the sum of quotas and with the target.[^rre][^kcap]

## Fix

- Build the plan from both ends: top-down from the target (deals and pipeline needed), bottom-up from capacity. Make the gap the hiring plan, or change the target.[^operator][^kcap]
- Set quota from productivity plus an explicit over-assignment, not the other way round.[^kcap]
- Combine top-down potential with sellers' own account knowledge when allocating.[^agquota]
- Set mid-year review triggers and a zero-sum relief policy in advance.[^cichelli]
- Owner: RevOps and finance, with sales leadership.
- Common snag: the target is fixed by the board. Then show the gap and the hiring it needs: in one practitioner's example, a $10M target with $1M quotas needs 10 reps at 100% attainment but 14.3 at 70%.[^rimpact]

## How to verify the fix

Capacity coverage is near 1 at the start of the year, and the share of ramped sellers at quota rises over the next two to four quarters (our reasoning on timing).[^unsourced]

## What good looks like

- A bottom-up capacity number, built from actual heads, hire dates, measured ramp and attrition, sits next to the target and the sum of quotas.[^rre][^kcap]
- Quota is set from productivity plus an explicit, stated over-assignment.[^kcap]
- Any gap between target and capacity is either a hiring plan or a changed target, written down.[^operator][^kcap]
- Quota allocation combines top-down potential with sellers' own account knowledge.[^agquota]
- Mid-year review triggers and a zero-sum relief policy are written before the year starts.[^cichelli]
- **By company type:** early-stage companies use six-month, adjustable quotas until results are predictable.[^tun6] Product-led businesses credit self-serve revenue only where a seller took part.[^echai]

## Varies by segment

- [Early-stage](../segments/early-stage.md): little history; one investor suggests objectives, then logo counts, then six-month adjustable quotas before annual ones.[^tun6]
- [Product-led](../segments/plg.md) and [usage-based](../segments/usage-based.md): revenue sellers don't drive shouldn't sit in quota; credit self-serve only with seller involvement.[^echai]

[^kcap]: Kellogg, "How to make and use a proper sales bookings productivity and quota capacity model", Kellblog, 2020-02-15.
[^rre]: Kellogg, "The use of ramped rep equivalents (RREs) in sales analytics and modeling", Kellblog, 2018-07-17.
[^agquota]: Alexander Group, "Five best sales quotas practices", about 2015.
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^operator]: Operator interviews, 2026-12-10, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^tunmed]: Tunguz, "Sales planning using median, not mean", 2021-02-01 (investor).
[^rimpact]: RevOps Impact, "Sales capacity planning", 2025-07-06 (practitioner).
[^tun6]: Tunguz, "Six-month quotas", 2018-11-25 (investor).
[^echai]: eChai, "How do the best companies pay reps in a hybrid or product-led motion", undated.
[^marvell]: US Securities and Exchange Commission, "In the Matter of Marvell Technology Group, Ltd.", order, Release No. 33-10684, 2019-09-16.
[^wfsof]: US Department of Justice, "Exhibit A: Statement of Facts" (Wells Fargo deferred prosecution agreement), 2020-02-21.
