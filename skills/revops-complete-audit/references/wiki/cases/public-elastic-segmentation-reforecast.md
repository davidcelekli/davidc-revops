---
type: Case Study
title: "Public case: Elastic re-forecasts after a sales territory redesign stalls deals (2024)"
description: "Elastic redrew its sales segments at the start of fiscal 2025, saw deals slow as accounts changed hands, cut its revenue outlook in August 2024, then raised it twice and finished above the original plan."
status: draft
tags: [case, public, planning, forecasting, territories]
x-revops-case-profile: { size: enterprise, offering: software-platform, industry: "search and observability software", ownership: public, era: 2024 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: elastic, resource: /sources/elastic-fy2025-guidance.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/plan-not-reforecast.md }
  - { rel: illustrates, to: /connective/gtm-planning-quotas.md }
  - { rel: illustrates, to: /metrics/bookings-pace-to-plan.md }
  - { rel: illustrates, to: /connective/icp-segmentation-territories.md }
---

# Public case: Elastic re-forecasts after a sales territory redesign stalls deals (2024)

This is a public case. The numbers come from Elastic's SEC-filed results releases; what was changed and why comes from management on the earnings call, read in a third-party transcript. The numbers are public guidance, not Elastic's internal plan or quotas.

## Situation

Elastic sells search and observability software. In May 2024 it guided fiscal 2025 (May 2024 to April 2025) revenue of $1.468–1.480 billion. At the start of the year it changed its sales segmentation: a larger strategic segment, fewer accounts per seller to focus on the largest accounts, and separate territories for new-logo selling.[^elastic]

## What was wrong

- Moving accounts between sellers slowed customer commitments. Management said it underestimated the impact of the account transitions, especially in the Americas, where territory changes were largest.[^elastic]
- The CFO said some disruption had been expected and allowed for in the guidance, but the change was much larger than earlier ones.[^elastic]
- Because signings land late in the quarter, the slowdown only became clear in July, two months into the year.[^elastic]

## What changed

On 29 August 2024 Elastic re-forecast:[^elastic]

- The revenue outlook was cut to $1.436–1.444 billion, with a prudent assumption on deal closures for the rest of the year.
- Spend was cut by more than revenue, so the operating-margin outlook went up despite lower revenue.
- Sales hiring continued, but only in the regions with the most opportunity.
- The CEO increased monitoring of how deals moved through the funnel.

## Results

The outlook was raised in November 2024, with the CEO crediting solid sales execution, and again in February 2025. Actual fiscal 2025 revenue was $1.483 billion, above the top of the original range.[^elastic] Some of the original cut was also put down to budget pressure in Europe, and the later beat had more than one cause.

## Lessons

- A territory or segment redesign is a plan assumption in its own right: give it a trigger and watch deal progression on moved accounts from the first month.[^elastic]
- In businesses where bookings land late in the quarter, a pace trigger needs leading measures (deals advancing, accounts touched by their new owner) or it fires too late.[^elastic]
- Re-forecast the number and the spend together, and keep investing where the evidence is good.[^elastic]
- A cautious re-forecast can end up too low; keep the plan of record and each re-forecast as separate versions so the gap is visible.[^elastic]

## How it transfers

- **What carries over:** A territory or segment redesign should be treated as a plan assumption, with deal progression on moved accounts tracked from the first month and a re-forecast that changes the number and the spend together.[^elastic]
- **What was specific to this case:** Elastic is a listed company with revenue of about $1.48 billion, and its redesign was much larger than earlier ones, with the biggest territory changes in the Americas; some of the guidance cut was also put down to budget pressure in Europe.[^elastic]
- **For a smaller or differently priced company:** Run the same check by hand when a smaller company reassigns accounts after hiring its second or third rep: list every moved account with its open deals, and in the first four weeks confirm each one has had a touch from its new owner and that its stage has not stalled.

[^elastic]: Elastic, 8-K results releases 2024-05-30, 2024-08-29, 2024-11-21, 2025-02-27 and 2025-05-29, with the 2024-08-29 earnings call (third-party transcript).
