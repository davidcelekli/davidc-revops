---
type: Failure Mode
title: "Ramp and attrition left out of the plan"
description: "The capacity plan counts every planned head as fully productive for the whole year, with no ramp curve, hiring delay or attrition."
status: stable
tags: [planning, sales, sdr]
x-revops-severity: high
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: kcap, resource: /sources/kellblog-capacity-model-2020.md }
  - { id: rre, resource: /sources/kellblog-ramped-rep-equivalents-2018.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: rimpact, resource: /sources/revops-impact-capacity-planning-2025.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/gtm-planning-quotas.md }
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: occurs_in, to: /areas/sdr-bdr.md }
  - { rel: signalled_by, to: /metrics/rep-ramp-time.md }
  - { rel: signalled_by, to: /metrics/seller-attrition-rate.md }
  - { rel: fix_verified_by, to: /metrics/capacity-coverage.md }
  - { rel: causes, to: /failure-modes/quota-without-capacity.md }
  - { rel: causes, to: /failure-modes/plan-not-reforecast.md, note: "in-year: hires or attrition off plan with no re-forecast trigger" }
---

# Ramp and attrition left out of the plan

## What happens

The plan says "20 AEs" and multiplies by full productivity. In reality hires arrive late, take months to ramp and some leave. The team delivers far less than the plan, and the miss is blamed on execution.[^kcap]

In one practitioner's example, 30% of headcount capacity was still ramping.[^rre] Average AE ramp was 6.2 months in a 2026 survey, and median SDR attrition was 40% a year in 2024.[^bridgeae][^bridgesdr]

## Signal

- The plan has a headcount row but no ramp or attrition rows.[^rre]
- Plan misses line up with late hires or departures.[^kcap]
- Ramp is assumed, not measured from hiring cohorts.[^rre]

## How to check

Ask PLN-Q02 and PLN-Q04. Re-run last year's plan with actual start dates, measured ramp and actual leavers, and compare it with what was delivered.[^kcap][^rre]

## Fix

- Add a ramp curve by role, measured from cohorts, and convert heads to ramped rep equivalents.[^rre]
- Model attrition explicitly as a rate, with backfill time and fresh ramp, instead of lowering productivity.[^rre][^kcap]
- Plan hires ahead of need: allow about three months to hire, then the ramp.[^rimpact][^rre]
- Owner: RevOps with finance and recruiting.
- Common snag: the measured ramp is longer than leaders expect, which raises the hiring need. AE ramp reached 6.2 months in 2026, the longest recorded.[^bridgeae]

## How to verify the fix

Actual bookings ÷ start-of-quarter capacity (utilisation) stays in a steady range, and misses are explained by productivity rather than by missing heads.[^rre]

## What good looks like

- The capacity plan has rows for hire dates, ramp and attrition by role, not just a headcount row.[^rre][^kcap]
- Ramp curves are measured from hiring cohorts, separately for each rep type.[^rre]
- Capacity is counted in ramped rep equivalents, and attrition is a rate with backfill time and fresh ramp.[^rre][^kcap]
- Utilisation (actual bookings ÷ start-of-quarter capacity) is reviewed each quarter and stays in a steady range.[^rre]
- Re-running the plan on actual hires and leavers explains most of the gap between plan and results.[^kcap]
- **By company type:** enterprise roles ramp longest (6–12 months by one CRO's account), so ramp rows matter most there.[^vanta] SDR teams turn over fastest, so attrition matters most for their pipeline targets.[^bridgesdr]

## Varies by segment

- [Enterprise](../segments/enterprise.md) roles ramp longest, up to a year in one practitioner's estimate, so the gap is largest there.[^vanta][^rimpact]
- SDR teams turn over fastest, so attrition matters most for pipeline targets.[^bridgesdr]
- The gap is widening: AE ramp reached 6.2 months in 2026, the longest recorded,[^bridgeae] and seller turnover in one vendor dataset rose from 22% to 36%.[^ebsta24] In our reasoning, plans built on older ramp and tenure figures overstate capacity.[^unsourced]

[^kcap]: Kellogg, "How to make and use a proper sales bookings productivity and quota capacity model", Kellblog, 2020-02-15.
[^rre]: Kellogg, "The use of ramped rep equivalents (RREs) in sales analytics and modeling", Kellblog, 2018-07-17.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024" (4.2 million opportunities; vendor), 2024-02.
[^rimpact]: RevOps Impact, "Sales capacity planning", 2025-07-06 (practitioner).
[^vanta]: First Round, interview with Stevie Case, CRO of Vanta, 2026-02-19 (one CRO's account).
