---
type: Metric
title: "Rep ramp time"
description: "How long a new seller takes to reach full, steady-state productivity, and the ramp curve on the way."
status: stable
tags: [planning, sales, sdr]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.rep_ramp_time
x-revops-synonyms: ["ramp time", "time to productivity"]
x-revops-hint: "First tenure month or quarter at which a hiring cohort's median credited bookings reach about 100% of tenured sellers' steady state in the same role; use the measured curve and report leavers before ramp separately."
x-revops-spec: { kind: duration, unit: months, aggregation: median, clock: calendar, window: cohort_life, cohort: hired_in_period, grain: seller, excludes: [leavers_before_ramp], splits: [role, segment, cohort_period], direction: lower_better }
sources:
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: kcap, resource: /sources/kellblog-capacity-model-2020.md }
  - { id: rre, resource: /sources/kellblog-ramped-rep-equivalents-2018.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
  - { id: rimpact, resource: /sources/revops-impact-capacity-planning-2025.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/gtm-planning-quotas.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
  - { rel: input_to, to: /metrics/capacity-coverage.md }
  - { rel: leading_indicator_of, to: /metrics/quota-attainment.md, note: "slow ramp lowers attainment across the team (reasoning; needs a source)" }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "measured from hiring cohorts for the capacity model" }
---

# Rep ramp time

## Definition

The months from a seller's start date until their productivity reaches the steady-state level of
tenured sellers in the same role. The ramp curve is productivity by month or quarter of tenure, as a
share of steady state.[^kcap]

## Formula

- **Ramp curve:** for each tenure quarter, median credited bookings of sellers in that quarter ÷ steady-state productivity.[^kcap]
- **Ramp time:** the first tenure month or quarter at which the curve reaches about 100%.[^kcap]
- Measure by role and segment, from hiring cohorts; report sellers who left before ramping separately.[^rre][^unsourced]

## When and how it is measured

Each quarter, by hiring cohort. Use the measured curve, not an assumed one, in the capacity plan.[^rre]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| AEs | 6.2 months average, the longest the study has recorded | 2026; 158 B2B companies | Bridge Group[^bridgeae] | survey |
| AEs | experience required at hire 3.7 years, up from 2.7 in 2022, yet ramp still lengthened | 2026; same | Bridge Group[^bridgeae] | survey |
| SDRs | 3.0 months average | 2025; 351 B2B companies | Bridge Group[^bridgesdr] | survey |
| Enterprise sellers | typically 6–12 months, even with a known playbook | 2026; one CRO's account | Vanta CRO[^vanta] | practitioner |
| Enterprise reps; SDRs | up to a year; about a month | 2025 | RevOps Impact[^rimpact] | practitioner |
| One startup's sellers | full ramp 3–5 months, depending on product, sale complexity and deal size | 2026 | operator interview[^operator] | operator |
| Example curves | 0/25/50/75/100% and 0/25/50/100% by quarter | 2018, 2020; illustrations, not measured | Kellogg[^rre][^kcap] | practitioner |

Survey and practitioner figures disagree mainly by segment: the 6.2-month AE average sits between the
startup's 3–5 months and the 6–12 months quoted for enterprise.[^bridgeae][^operator][^vanta]

## What good looks like

- The ramp curve in the capacity plan is measured from the team's own hiring cohorts, separately for each rep type.[^rre][^kcap]
- Capacity is counted in ramped rep equivalents, so a plan full of new hires doesn't assume full productivity.[^rre]
- The measured ramp is compared each year with a current survey: 6.2 months for AEs in 2026 and 3 months for SDRs in 2025.[^bridgeae][^bridgesdr]
- **By company type:** SDR roles ramp in about half the time of AE roles, and enterprise sellers take longest.[^bridgesdr][^bridgeae][^vanta]

## Pitfalls

- Survey ramp figures are self-reported and may mean "time to full quota", not measured productivity; read them as a cross-check.[^bridgeae][^unsourced]
- Hiring the wrong profile shows up as a long ramp: one CRO found 6–8 months in that she had hired the wrong sellers for the demand mix.[^vanta]

[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^kcap]: Kellogg, "How to make and use a proper sales bookings productivity and quota capacity model", Kellblog, 2020-02-15.
[^rre]: Kellogg, "The use of ramped rep equivalents (RREs) in sales analytics and modeling", Kellblog, 2018-07-17.
[^vanta]: First Round, interview with Stevie Case, CRO of Vanta, 2026-02-19 (one CRO's account).
[^rimpact]: RevOps Impact, "Sales capacity planning", 2025-07-06 (practitioner).
[^operator]: Operator interviews, 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
