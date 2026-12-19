---
type: Metric
title: "Capacity coverage"
description: "Planned productive sales capacity (ramped rep equivalents times steady-state productivity) divided by the bookings target."
status: stable
tags: [planning, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.capacity_coverage
x-revops-synonyms: []
x-revops-hint: "Count each seller at their ramp fraction after expected attrition (ramped rep equivalents), times median steady-state productivity, divided by the period's bookings target; not headcount times quota."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: formula, window: period, cohort: none, grain: segment, splits: [role, segment], inputs: [rep-ramp-time, seller-attrition-rate], direction: higher_better }
sources:
  - { id: kcap, resource: /sources/kellblog-capacity-model-2020.md }
  - { id: rre, resource: /sources/kellblog-ramped-rep-equivalents-2018.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: mdbcall, resource: /sources/fool-mongodb-q4-fy24-call.md }
  - { id: poly, resource: /sources/polychrome-efficient-growth-sales-2023.md }
  - { id: rimpact, resource: /sources/revops-impact-capacity-planning-2025.md }
  - { id: tunmed, resource: /sources/tunguz-median-attainment-2021.md }
x-revops-relations:
  - { rel: measures, to: /connective/gtm-planning-quotas.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "with finance; built in the annual plan" }
---

# Capacity coverage

## Definition

How much of the bookings target the planned sales team can be expected to deliver, given who will be
in seat, how ramped they will be, and what a ramped seller sells.[^rre] It is different from
[Pipeline coverage](pipeline-coverage.md), which compares open deals with the target.

## Formula

- **Ramped rep equivalents (RREs)** in a period = Σ over sellers of (share of steady-state productivity at their tenure), after expected attrition.[^rre]
- **Capacity** = RREs × steady-state productivity per period.[^rre]
- **Capacity coverage** = capacity ÷ bookings target for the period. Under 1, the target needs more or earlier hires, higher productivity, or a lower target.[^operator][^rimpact]
- Compute by role and segment, using measured [Rep ramp time](rep-ramp-time.md) and [Seller attrition rate](seller-attrition-rate.md).[^rre]
- **Utilisation** afterwards = actual bookings ÷ start-of-period capacity: it tells a capacity shortfall from under-use.[^rre]
- Build steady-state productivity on median, not mean, attainment.[^tunmed]

## When and how it is measured

In the annual plan, by quarter; re-run each quarter with actual heads and hire dates. Compare it with
the top-down number of deals needed from pipeline coverage: the gap is the hiring plan.[^kcap][^operator]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Mature sales teams | bookings-to-capacity settles around 0.8; well below 0.8 signals slow hiring | 2023 | Polychrome[^poly] | practitioner |
| Worked example | $10M target with $1M quotas needs 10 reps at 100% attainment, 14.3 at 70% | 2025; illustration | RevOps Impact[^rimpact] | practitioner |
| One team | planned at 20 reps, had 12; delivered 59–75% of plan but 101–109% of a model re-run on actual capacity | 2020; one example | Kellogg[^kcap] | practitioner |
| RRE example | 30% of headcount capacity lost to ramping | 2018; one example | Kellogg[^rre] | practitioner |
| B2B software GTM | top-quartile net new ARR per GTM FTE about $545–575K at smaller companies, $615–710K at $250M+; high AI adopters $640K vs $370K | 2026; 150+ GTM leaders | ICONIQ[^iconiqorg] | investor survey |
| AEs | median quota $960,000; 48% at quota | 2026; 158 B2B companies | Bridge Group[^bridgeae] | survey |
| MongoDB | prioritised growth in sales productive capacity, headcount up in the mid-teens | 2024 | earnings call[^mdbcall] | filing-grade |

No survey benchmark for capacity coverage itself was found; the ICONIQ top-quartile ranges could not
be confirmed in the page text and may come from chart labels.[^iconiqorg]

## What good looks like

- Capacity is built from ramped rep equivalents and historical steady-state productivity for each rep type, not from the sum of quotas.[^rre][^kcap]
- Ramp and turnover are written into the model as explicit assumptions.[^kcap]
- Each quarter the model is re-run with actual heads and hire dates, and results are compared with both the plan and the re-run model.[^kcap]
- Utilisation is reported, so every miss is labelled a capacity shortfall or under-use.[^rre]
- The capacity plan is reconciled with the deals needed from pipeline coverage, and the gap has a named hiring plan or a lower target.[^kcap][^operator]
- Steady-state productivity per head is compared with an outside range once a year, and any gap is explained.[^iconiqorg]
- **By company type:** enterprise teams have the longest ramp, so capacity arrives later; a reasonable default for product-led, hybrid and usage-based companies is to model self-serve, landing and expanding capacity separately.[^rimpact][^unsourced]

## Pitfalls

- Counting every head as fully productive.[^rre]
- Assuming hires start on the planned date; in one practitioner's example, late hiring explained most of a miss. Allow about three months to hire.[^kcap][^rimpact]
- Setting quota first and calling the sum "capacity".[^kcap]

[^kcap]: Kellogg, "How to make and use a proper sales bookings productivity and quota capacity model", Kellblog, 2020-02-15.
[^rre]: Kellogg, "The use of ramped rep equivalents (RREs) in sales analytics and modeling", Kellblog, 2018-07-17.
[^operator]: Operator interviews, 2026-12-10, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^iconiqorg]: ICONIQ, "Building the modern GTM org", 2026 (150+ B2B software GTM leaders).
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^mdbcall]: MongoDB, fourth-quarter fiscal 2024 earnings call transcript, 2024-03-07.
[^poly]: Polychrome Capital, "Efficient growth deep dive: sales", 2023-09-12 (investor blog).
[^rimpact]: RevOps Impact, "Sales capacity planning", 2025-07-06 (practitioner).
[^tunmed]: Tunguz, "Sales planning using median, not mean", 2021-02-01 (investor).
