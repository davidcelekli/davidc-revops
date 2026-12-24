---
type: Case Study
title: "Public case: Okta cuts its outlook mid-year after sales capacity falls behind plan (2022)"
description: "Okta lowered its full-year billings outlook by about $140 million in August 2022, citing the integration of two sales teams and attrition that left capacity lower than planned."
status: draft
tags: [case, public, planning, forecasting]
x-revops-case-profile: { size: enterprise, offering: software-platform, industry: "identity software", ownership: public, era: 2022 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: okta22, resource: /sources/okta-q2-fy2023-call.md }
  - { id: okta10k, resource: /sources/okta-10k-fy2022.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/plan-not-reforecast.md }
  - { rel: illustrates, to: /failure-modes/unplanned-ramp-and-attrition.md }
  - { rel: illustrates, to: /connective/gtm-planning-quotas.md }
  - { rel: illustrates, to: /metrics/capacity-coverage.md }
---

# Public case: Okta cuts its outlook mid-year after sales capacity falls behind plan (2022)

This is a public case. The facts come from Okta's own earnings call. They are management's account; the call gives no seller counts or attrition rates.

## Situation

Okta sells identity software. It had acquired Auth0 and was combining the two sales organisations during its fiscal 2023, which began in February 2022.[^okta22][^okta10k] Its CEO said the company came into the year with a very aggressive hiring plan.[^okta22]

## What was wrong

On its second-quarter call, on 31 August 2022, management described three causes of a weaker outlook:[^okta22]

- Sales integration: over half of the outlook headwind came from challenges in combining the Okta and Auth0 sales teams.
- Attrition: heightened seller attrition, more pronounced in the former Auth0 team, resulted in a lower-than-expected capacity build as the year went on.
- A smaller part was extra caution about the economy.

## What changed

- Okta lowered its full-year calculated billings outlook by about $140 million, to about $2.04 to $2.05 billion, part-way through the year.[^okta22]
- The CEO said the sales integration problems were his responsibility, and that if he did it again he would change the aggressive hiring plan.[^okta22]

## Results

The re-forecast came in the middle of the year, after a quarter's results, rather than at a planned trigger. Okta's later annual report discloses a securities class action alleging misleading statements about the Auth0 integration, so the account above is contested.[^okta22]

## Lessons

- A capacity plan rests on hires landing and sellers staying; watch both against the plan every month, not only bookings.[^okta22]
- Mergers of sales teams add attrition and ramp risk that the plan should carry as explicit assumptions with triggers.[^okta22]
- Re-forecast as soon as a capacity assumption breaks, as a new named version, rather than waiting for the quarter.[^okta22]

## How it transfers

- **What carries over:** A capacity plan rests on hires landing and sellers staying, so when attrition or integration breaks that assumption the outlook should be redone at once rather than after a quarter's results.[^okta22]
- **What was specific to this case:** Okta was combining its own and Auth0's sales teams after an acquisition, had started the year with a very aggressive hiring plan, and cut its full-year billings outlook by about $140 million.[^okta22]
- **For a smaller or differently priced company:** Track hires against plan, start dates and departures every month and recompute ramped capacity from them; a company with a handful of reps should treat one unfilled seat or one early leaver as the trigger to redo the quota plan.

[^okta22]: Okta, Q2 fiscal 2023 earnings call, 2022-08-31 (transcript via The Motley Fool).
[^okta10k]: Okta, annual report on Form 10-K for fiscal 2022.
