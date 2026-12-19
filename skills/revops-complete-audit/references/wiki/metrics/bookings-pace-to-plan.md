---
type: Metric
title: "Bookings pace to plan"
description: "Credited bookings so far in the plan year as a share of what the plan of record expected by the same date, using the plan's own phasing."
status: draft
tags: [planning, forecasting]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-18T00:00:00Z" }
x-revops-id: revops.revops-operating-system.bookings_pace_to_plan
x-revops-synonyms: []
x-revops-hint: "Window runs from plan start to the last complete month-end: credited bookings / planned bookings to that date using the plan's own phasing, never an even split; count only booking types the target counts."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: stated, cohort: none, grain: company, excludes: [automatic_renewals], direction: higher_better }
sources:
  - { id: kaemingk, resource: /sources/fpa-trends-kaemingk-forecast-vs-plan-2025.md }
  - { id: gartnerfc, resource: /sources/gartner-ai-forecasting-2026.md }
  - { id: okta22, resource: /sources/okta-q2-fy2023-call.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/gtm-planning-quotas.md }
  - { rel: measures, to: /connective/revenue-forecasting.md }
  - { rel: owned_by, to: /roles/gtm-strategy-planning.md }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "monthly plan-versus-actual review" }
  - { rel: leading_indicator_of, to: /metrics/quota-attainment.md }
---

# Bookings pace to plan

## Definition

How far the plan year has delivered against what the plan of record expected by the same date. The expectation comes from the plan's own phasing (its quarterly split or monthly capacity), never an even split of the annual target unless the plan itself was even.

## Formula

- Bookings pace to plan = credited bookings from the plan start to the last complete month-end ÷ planned bookings to the same month-end.
- Planned bookings to date = annual target × the plan's cumulative share for the months elapsed (quarterly split pro-rated by whole months), or the sum of the plan's monthly capacity.
- Count only the booking types the plan's target counts (for example new and expansion, not automatic renewals), in the plan's currency.
- Report the gap as a share: a pace of 0.88 is 12% behind plan.

## When and how it is measured

At each month-end, against the locked plan of record, and again against the latest named re-forecast.[^kaemingk] One month behind is noise; the signal is a gap beyond a set band at consecutive month-ends, which is the kind of materiality threshold an analyst firm recommends before acting on a forecast change.[^gartnerfc]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Any | no published band for when a pace gap should trigger a re-plan | 2026 | [^gartnerfc] | practitioner |
| One public company, mid-year | full-year billings outlook cut by about $140 million after lower capacity build | 2022, Okta | [^okta22] | filing |

The trigger band is the company's choice; the pack's default (10% behind at two month-ends running) is a pack default, not a benchmark.[^unsourced]

## What good looks like

- Pace is measured against the plan's own phasing and the locked plan of record.[^kaemingk]
- A trigger needs consecutive month-ends beyond the band.[^gartnerfc]
- The re-forecast that follows is a named version beside the plan of record.[^kaemingk]
- **By company type:** seasonal businesses phase by their history; usage-priced businesses track committed and consumed revenue separately.[^unsourced]

## Pitfalls

- Using an even monthly split for a business that books most in the fourth quarter makes the first half look behind.[^unsourced]
- Counting automatic renewals or other types the target excludes inflates pace.[^unsourced]
- Comparing with a plan that was edited in place hides how far the year has moved.[^kaemingk]

[^kaemingk]: Kaemingk, "Forecasting vs planning: why mixing them fails FP&A", FP&A Trends, 2025-06-24.
[^gartnerfc]: Gartner, "AI can generate forecasts faster than CFOs can act on them", 2026-08-21.
[^okta22]: Okta, Q2 fiscal 2023 earnings call, 2022-08-31 (transcript via The Motley Fool).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
