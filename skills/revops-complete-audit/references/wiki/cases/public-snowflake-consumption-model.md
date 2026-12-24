---
type: Case Study
title: "Public case: Snowflake's consumption model, and what it did to forecasting and sales pay"
description: "Snowflake sells capacity commitments but earns revenue as customers consume; its filings and a former sales leader describe the effects on forecasting, retention and new-logo selling."
status: stable
tags: [case, public, usage-based, forecasting, compensation]
x-revops-case-profile: { size: enterprise, motion: [plg, partner-channel, hybrid-motion], model: usage-based, ownership: public, era: 2025 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: snows1, resource: /sources/snowflake-s1-2020.md }
  - { id: snow10k, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snow10q, resource: /sources/snowflake-10q-q3-fy27.md }
  - { id: snowcall, resource: /sources/snowflake-q1-fy2026-call.md }
  - { id: degnan, resource: /sources/captivateiq-degnan-snowflake-comp-2026.md }
x-revops-relations:
  - { rel: illustrates, to: /connective/revenue-forecasting.md }
  - { rel: illustrates, to: /connective/gtm-planning-quotas.md }
  - { rel: illustrates, to: /areas/finance-revenue-recognition.md }
  - { rel: illustrates, to: /areas/renewals-expansion.md }
  - { rel: illustrates, to: /failure-modes/comp-pays-wrong-behaviour.md }
  - { rel: illustrates, to: /failure-modes/usage-forecast-as-bookings.md }
  - { rel: illustrates, to: /failure-modes/rpo-read-as-forecast.md }
  - { rel: illustrates, to: /metrics/net-revenue-retention.md }
  - { rel: illustrates, to: /metrics/remaining-performance-obligations.md }
---

# Public case: Snowflake's consumption model, and what it did to forecasting and sales pay

This is a public case. The facts come from Snowflake's filings and earnings call, and from an interview with a former Snowflake sales leader published by a compensation-software vendor. The interview is one person's recollection and is not confirmed by a Snowflake filing.[^degnan]

## Situation

Most of Snowflake's revenue comes from capacity contracts: customers commit to an amount of consumption, usually over one to four years. Revenue is recognised as customers consume, not evenly over the contract. Customers control the timing and can use more than they committed. On-demand use is billed monthly in arrears.[^snow10k]

Many customers start with a self-service trial. Direct sales covers executives, alongside resellers and distributors.[^snow10k] At its 2020 listing it had 3,117 customers, 56 of them with more than $1 million of trailing 12-month product revenue, and net revenue retention of 158%.[^snows1]

## What was wrong

Two problems are on the public record.

- **Forecasting:** a contract does not say when revenue will arrive. Snowflake says deferred revenue is not a meaningful indicator of future revenue.[^snow10k] Large customers buying capacity as they consumed affected the timing of bookings and cash.[^snowcall]
- **Sales pay:** in the former sales leader's account, the company devalued new-logo business before its listing. Reps drifted to the installed base, and new-logo pipeline dried up within two to three years.[^degnan]

## What changed

- **Forecast from behaviour:** the CFO said the company forecasts "based on observed customer behavior", meaning consumption seen up to the day of guidance. He pointed to tracking new workloads going into production, and the full-year forecast is revised each quarter.[^snowcall]
- **Pay plan aims:** the 10-K names as a risk that sales compensation plans must reward driving consumption and new capacity arrangements on favourable terms.[^snow10k]
- **What reps were paid on:** the former sales leader would not pay reps on on-demand consumption. Pay focused on committed multi-year contracts and contractual ARR. Early on, each rep needed at least eight new logos a year.[^degnan]
- **New-logo team:** the fix for the dried-up new-logo pipeline was a dedicated new-logo organisation. He called it late and expensive.[^degnan]

## Results

- Customers above $1 million of trailing 12-month product revenue rose from 56 at listing to 733 at 31 January 2026, and 906 at 31 October 2026.[^snows1][^snow10k][^snow10q]
- Net revenue retention was 158% at listing, 125% at 31 January 2026 and 129% at 31 October 2026.[^snows1][^snow10k][^snow10q]
- Remaining performance obligations were about $9.8 billion at 31 January 2026, about 46% expected within 12 months.[^snow10k]
- The filings report outcomes. They don't attribute them to any one pay or forecasting change.

## Lessons

- In a consumption model, contracted value and recognised revenue move apart. Forecast from observed consumption and revise often.[^snowcall] See [Revenue forecasting](../connective/revenue-forecasting.md).
- Don't read the backlog of contracted value as a forecast of timing. See [Remaining performance obligations](../metrics/remaining-performance-obligations.md).[^snow10k]
- A plan that pays mostly on the installed base can starve new-logo pipeline years later.[^degnan] See [Comp pays the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md).
- Template to reuse: the consumption-seller variant in the [Sales comp plan one-pager](../templates/sales-comp-plan-one-pager.md).

## How it transfers

- **What carries over:** In a consumption model, forecast revenue from observed usage and revise it often, keep contracted backlog apart from timing, and check that the pay plan still rewards new-logo selling.[^snowcall][^snow10k][^degnan]
- **What was specific to this case:** Snowflake is a listed company where about 97% of revenue came from capacity contracts recognised as customers consume, with 4,159 sales and marketing staff.[^snow10k] The new-logo pipeline problem is the former sales leader's account, not a company filing.[^degnan]
- **For a smaller or differently priced company:** Run the same checks monthly from billing data at a smaller usage-priced company: compare each account's committed amount with its actual usage run-rate, forecast from the run-rate, and check what share of each rep's pay last year came from new logos versus existing accounts.

[^snows1]: Snowflake, Form S-1, 2020.
[^snow10k]: Snowflake, Form 10-K, fiscal 2026.
[^snow10q]: Snowflake, Form 10-Q, quarter ended 31 October 2026.
[^snowcall]: Snowflake, first-quarter fiscal 2026 earnings call, corrected transcript.
[^degnan]: CaptivateIQ, interview with Chris Degnan on comp mistakes, 2026.
