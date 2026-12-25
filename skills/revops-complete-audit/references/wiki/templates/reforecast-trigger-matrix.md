---
type: Template
title: "Reforecast trigger matrix"
description: "A fill-in table of the plan's assumptions, the trigger that watches each one, its band, owner and response, with plan version naming."
status: draft
tags: [template, planning, forecasting]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-18T00:00:00Z" }
sources:
  - { id: gartnerfc, resource: /sources/gartner-ai-forecasting-2026.md }
  - { id: kaemingk, resource: /sources/fpa-trends-kaemingk-forecast-vs-plan-2025.md }
  - { id: wdversion, resource: /sources/workday-adaptive-plan-versions.md }
  - { id: okta22, resource: /sources/okta-q2-fy2023-call.md }
  - { id: a16zcomp, resource: /sources/a16z-sales-comp-2015.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: elastic, resource: /sources/elastic-fy2025-guidance.md }
  - { id: glfpa, resource: /sources/gitlab-handbook-fpa.md }
x-revops-relations:
  - { rel: implements, to: /connective/gtm-planning-quotas.md }
  - { rel: implements, to: /failure-modes/plan-not-reforecast.md }
  - { rel: implements, to: /metrics/bookings-pace-to-plan.md }
  - { rel: implements, to: /metrics/capacity-coverage.md }
  - { rel: owned_by, to: /roles/gtm-strategy-planning.md, note: "GTM planning or the head of RevOps, with finance" }
---

# Reforecast trigger matrix

## Purpose

Agree before the year starts which changes force a re-forecast, so the plan is re-forecast when its assumptions break rather than at the next board date. An analyst firm recommends decision triggers and materiality thresholds rather than acting on every forecast refresh; this table is one way to write them.[^gartnerfc]

## Template

**Plan versions**

| Version | Name | Approved by | Date | Locked? |
|---|---|---|---|---|
| Plan of record | FY___ plan v1 | ___ | ___ | yes |
| Re-forecast | FY___ re-forecast ___ (month) | ___ | ___ | yes once approved |
| Example naming | GitLab: "FY21 - 0 + 12 Plan", "FY21 - 1 + 11 Forecast"[^glfpa] | | | |

Lock the plan of record and give every re-forecast a distinct name; never edit the plan of record in place.[^kaemingk][^wdversion]

**Triggers** (checked at every month-end; the defaults are revops-quota-capacity's pack defaults, not benchmarks):

| Assumption in the plan | Trigger | Band | Owner | Response |
|---|---|---|---|---|
| Bookings phasing | [Bookings pace to plan](../metrics/bookings-pace-to-plan.md) below 1 − band at consecutive month-ends | 10% for 2 month-ends | ___ | re-forecast; review pipeline generation |
| Hiring plan | a planned hire not started one month after the expected start | 1 month | ___ | re-forecast capacity; reset the hiring line |
| Attrition allowance | leavers since plan start ≥ 1.5 × the allowance to date and at least 2 more than expected | 1.5× and +2 | ___ | re-forecast; backfill plan |
| Capacity | [Capacity coverage](../metrics/capacity-coverage.md) rebuilt on today's roster below 1 − band | 10% | ___ | re-forecast; decide on the gap |
| Go-to-market redesign (segments, territories, coverage) | opportunities on moved accounts not advancing at the usual rate by the end of month 1 | ___ | ___ | re-forecast; review handovers account by account[^elastic] |
| ___ (e.g. a product release, a price change) | ___ | ___ | ___ | ___ |

**Responses that are not allowed:** changing quotas or the comp plan to make a re-forecast fit; use the plan's written relief rule.[^a16zcomp]

## How to adapt

- Tie each trigger to an assumption the plan actually made; Okta put over half of its 2022 outlook cut down to sales-team integration problems and part to attrition that left capacity lower than planned.[^okta22]
- Seasonal businesses phase bookings by their own history; usage-priced businesses add committed and consumed revenue as separate rows.[^unsourced]
- Early-stage teams with few sellers drop the monthly pace trigger and watch hires and ramp.[^unsourced]

## Pitfalls

- One bad month triggering a re-plan; require consecutive month-ends or a minimum size.[^gartnerfc]
- A re-forecast that overwrites the plan of record, so no one can see how far the year moved.[^kaemingk]

[^gartnerfc]: Gartner, "AI can generate forecasts faster than CFOs can act on them", 2026-08-21.
[^kaemingk]: Kaemingk, "Forecasting vs planning: why mixing them fails FP&A", FP&A Trends, 2025-06-24.
[^wdversion]: Workday Adaptive Planning, "Reference: settings for plan versions", updated 2023-06-23 (vendor documentation).
[^okta22]: Okta, Q2 fiscal 2023 earnings call, 2022-08-31 (transcript via The Motley Fool).
[^a16zcomp]: a16z, "Sales compensation: beware you get what you ask for", 2015-07-23.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^elastic]: Elastic, 8-K results releases 2024-05-30 to 2025-05-29, with the 2024-08-29 call (third-party transcript).
[^glfpa]: GitLab Handbook, "Financial planning and analysis", read 2026-12-18.
