---
type: Failure Mode
title: "Plan kept after its assumptions broke"
description: "The annual plan's assumptions (hires landing on time, attrition, ramp, bookings pace) stop holding during the year, but nobody has written rules for when to reforecast, so the plan of record and the board number drift apart from what the team can deliver."
status: draft
tags: [planning, forecasting]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-18T00:00:00Z" }
sources:
  - { id: okta22, resource: /sources/okta-q2-fy2023-call.md }
  - { id: gartnerfc, resource: /sources/gartner-ai-forecasting-2026.md }
  - { id: kaemingk, resource: /sources/fpa-trends-kaemingk-forecast-vs-plan-2025.md }
  - { id: bogsnes, resource: /sources/fpa-trends-bogsnes-rolling-forecast-2019.md }
  - { id: wdversion, resource: /sources/workday-adaptive-plan-versions.md }
  - { id: a16zcomp, resource: /sources/a16z-sales-comp-2015.md }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glfpa, resource: /sources/gitlab-handbook-fpa.md }
  - { id: elastic, resource: /sources/elastic-fy2025-guidance.md }
  - { id: c3ai, resource: /sources/c3ai-fy2026-guidance-withdrawn.md }
  - { id: libby, resource: /sources/libby-lindsay-2010-budgeting-survey.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/gtm-planning-quotas.md }
  - { rel: occurs_in, to: /connective/revenue-forecasting.md }
  - { rel: signalled_by, to: /metrics/bookings-pace-to-plan.md }
  - { rel: signalled_by, to: /metrics/capacity-coverage.md }
  - { rel: signalled_by, to: /metrics/seller-attrition-rate.md }
  - { rel: fix_verified_by, to: /metrics/bookings-pace-to-plan.md }
  - { rel: causes, to: /failure-modes/forecast-bias.md }
---

# Plan kept after its assumptions broke

## What happens

The plan was built on assumptions: so many sellers hired by a month, so much attrition, a ramp of so many months, bookings landing in a seasonal pattern. During the year some stop holding. Hires slip, more sellers leave, the pace falls behind. With no written rule for when the plan must be re-forecast, each gap is explained away until the quarter is missed. Okta is a public example: in August 2022 it cut its full-year billings outlook by about $140 million, and its CFO put more than half of the cut down to integrating the sales teams after an acquisition and part to attrition that left a lower-than-expected capacity build as the year went on.[^okta22]

## Signal

- Bookings to date run behind the plan's own phasing for two or more month-ends in a row.[^unsourced]
- Planned hires have not started by the date the plan assumed, or more sellers have left than the plan allowed for.[^okta22]
- Capacity rebuilt from today's roster no longer covers the target.[^okta22]
- The only re-forecast happens at a fixed board date, and the plan document is edited in place, so nobody can say what the original plan said.[^wdversion]

## How to check

Ask PLN-Q16 and PLN-Q17. With the roster, bookings and the plan's assumptions, compare the year so far with the plan: bookings pace, planned hires started, leavers against the attrition allowance, and capacity re-run on today's roster. revops-quota-capacity does this when the as-of date falls inside the plan year.

## Fix

- **Write the triggers before the year starts,** each tied to an assumption in the plan: bookings behind the plan's phasing by more than a set band at consecutive month-ends, planned hires not started by their date, attrition above the allowance, capacity coverage on today's roster below a set level. An analyst firm recommends decision triggers and materiality thresholds over reacting to every forecast refresh.[^gartnerfc] Bands are the company's choice; no source publishes one.
- **Keep the target, the plan and the forecast apart.** Forecast monthly; when a trigger fires, decide whether the plan needs revising.[^kaemingk] Beyond Budgeting's author keeps targets, forecasts and resource allocation as separate processes.[^bogsnes]
- **Version the plan.** Lock the approved plan as the plan of record and give a re-forecast its own name, so the original stays readable.[^kaemingk][^wdversion] GitLab's board approves the annual plan; it forecasts monthly ("1 + 11") and re-forecasts formally each quarter (3+9, 6+6, 9+3), with the plan and forecast versions named apart.[^glfpa]
- **Treat a go-to-market redesign as an assumption with its own trigger.** Elastic redrew its sales segments at the start of fiscal 2025; account handovers slowed deals, it showed only two months in, and the revenue outlook was cut in August 2024.[^elastic] C3.ai withdrew its full-year guidance after reorganising sales and services.[^c3ai]
- **Re-forecast the number before touching quotas.** Changing sellers' plans mid-year costs trust and can carry legal duties;[^a16zcomp] use the plan's written relief rule instead.[^cichelli] See [Comp plan changed without the required steps](comp-change-without-required-steps.md).
- Owner: the head of RevOps or GTM planning, with finance.
- Common snag: in businesses where deals close late in the quarter, a bookings trigger fires late; add a leading measure such as deal progression on moved accounts, which Elastic began watching more closely.[^elastic]
- Common snag: a trigger fires on a single bad month; require consecutive months or a minimum size before acting.[^gartnerfc]

## How to verify the fix

Revising a budget during the year is common, not a failure: about half of North American firms surveyed allowed it, most often ad hoc, and about a fifth used rolling budgets.[^libby] The aim is that revisions follow written triggers. A cautious re-forecast can also undershoot: Elastic raised its outlook twice after the cut and ended above its original plan.[^elastic]


Each trigger is checked every month-end and its result recorded; [Bookings pace to plan](../metrics/bookings-pace-to-plan.md) and [Capacity coverage](../metrics/capacity-coverage.md) on today's roster are reported beside the plan of record and the latest re-forecast, each by its version name.

## What good looks like

- The plan lists its assumptions and the trigger that watches each one.[^gartnerfc]
- Triggers need consecutive month-ends or a minimum size, so noise doesn't force a re-plan.[^gartnerfc]
- The approved plan is locked and named; every re-forecast is a new named version.[^kaemingk][^wdversion]
- Quotas change only through relief rules written in advance, not to make a forecast fit.[^cichelli] Announced comp plans are not changed mid-year.[^a16zcomp]
- **By company type:** usage-priced companies watch what customers use against what they committed to; early-stage companies with few sellers re-plan on hires and ramp, since bookings are too lumpy for a monthly pace test.[^unsourced]

## Varies by segment

Companies whose capacity depends on a few large hires or a merged sales team see capacity triggers fire first, as Okta's did.[^okta22] Seasonal businesses compare the year to date with the plan's own seasonal phasing, never an even split.[^unsourced]

[^okta22]: Okta, Q2 fiscal 2023 earnings call, 2022-08-31 (transcript via The Motley Fool).
[^gartnerfc]: Gartner, "AI can generate forecasts faster than CFOs can act on them", 2026-08-21.
[^kaemingk]: Kaemingk, "Forecasting vs planning: why mixing them fails FP&A", FP&A Trends, 2025-06-24.
[^bogsnes]: Bogsnes, "The rolling forecasting trap", FP&A Trends, 2019-04-04.
[^wdversion]: Workday Adaptive Planning, "Reference: settings for plan versions", updated 2023-06-23 (vendor documentation).
[^a16zcomp]: a16z, "Sales compensation: beware you get what you ask for", 2015-07-23.
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glfpa]: GitLab Handbook, "Financial planning and analysis", read 2026-12-18.
[^elastic]: Elastic, 8-K results releases 2024-05-30 to 2025-05-29, with the 2024-08-29 call (third-party transcript).
[^c3ai]: C3.ai, 8-K results release, 2025-09-03.
[^libby]: Libby and Lindsay, Management Accounting Research, 2010.
