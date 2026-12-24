---
type: Metric
title: "Gross renewal rate"
description: "Of the contract value that came up for renewal in a period, the share renewed, capped at its prior value so upsell is left out."
status: draft
tags: [renewals, retention, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.renewal-expansion.gross_renewal_rate
x-revops-synonyms: ["renewal rate", "dollar renewal rate", "available-to-renew rate"]
x-revops-hint: "Base is contract value due for renewal in the period (ATR), not all ARR; renewed value is capped at each contract's prior value, downgrades count, upsell and price rises don't; multi-year contracts not due are left out."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: period, cohort: due_in_period, grain: contract, excludes: [expansions, new_customers_in_period, one_off_revenue], splits: [segment, deal_size_band], direction: higher_better }
sources:
  - { id: kellogg, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: czforecast, resource: /sources/churnzero-renewal-forecast.md }
  - { id: gitlabcs, resource: /sources/gitlab-cs-monthly-metrics-dashboard.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: clarivate, resource: /sources/clarivate-10k-fy2025.md }
  - { id: stripe, resource: /sources/stripe-saas-renewal-rate.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "renewal tracking and reporting; finance agrees the definition" }
  - { rel: reviewed_in, to: /connective/revenue-forecasting.md, note: "renewal forecast: forecast against amount up for renewal" }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "customer success monthly business review" }
  - { rel: leading_indicator_of, to: /metrics/gross-revenue-retention.md, note: "renewals lost or downgraded this quarter show up in trailing-12-month GRR over the following year" }
---

# Gross renewal rate

## Definition

Of the contract value that came up for renewal in a period, the share the customers renewed. Renewed value counts downgrades but not upgrades or price rises, so the rate can't exceed 100%.[^clarivate] The base is the amount available to renew (ATR), the measure Kellogg uses to judge customer success teams,[^kellogg] and the denominator in renewal tools and renewal forecasts.[^gainsight][^czforecast]

It is not [gross revenue retention](gross-revenue-retention.md): GRR's base is all recurring revenue from a customer cohort over 12 months; this rate's base is only the contracts due in the period.[^saascap][^gainsight]

## Formula

- **Numerator:** value renewed from contracts due in the period, each capped at its prior value (downgrades reduce it; upgrades and price rises are left out).[^clarivate]
- **Denominator:** value of contracts due for renewal in the period (ATR), at its value entering the period.[^kellogg][^gainsight]
- **Window:** the period the contracts fall due in, usually a quarter; GitLab shows it quarter to date.[^gitlabcs] Track the due date apart from the close date, so early and late renewals land in the right period.[^gainsight]
- **Excluded:** expansion, new customers, and one-off amounts;[^clarivate][^stripe] multi-year contracts not due in the period, which are in GRR's base but not here.[^unsourced] Clarivate also leaves out renewals still open at period end from both sides.[^clarivate]

## When and how it is measured

From renewal opportunities in the CRM or a renewal tool, each carrying the original due date and the renewable amount.[^gainsight] GitLab reports renewal rate as won ATR ÷ ATR, against a target, in its monthly customer success dashboard, filterable by segment.[^gitlabcs] For forecasting, a gross retention forecast divides the renewal forecast (less any upsell at renewal) by the amount up for renewal.[^czforecast] Count a contract as churned when it ends without renewal, not on notice; a late renewal still counts if the customer keeps using the product.[^kellogg]

## Benchmarks

No survey found reports a renewal rate on an available-to-renew base; surveys report cohort GRR instead, which is on the [GRR page](gross-revenue-retention.md). The figures here are company disclosures and a vendor's rule of thumb.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| ServiceNow, enterprise system of record on three-year terms | 98% in each of 2023, 2024 and 2025 | 2025; one company; its own definition (below) | ServiceNow 10-K[^servicenow] | filing |
| Clarivate, subscription information services | 92.5% (91.9% in 2024) | 2025; one company; value due for renewal | Clarivate 10-K[^clarivate] | filing |
| Rule of thumb, SaaS | many aim for 80–90% or more | 2025; one payments vendor, no data given | Stripe[^stripe] | vendor |

### Named companies and their definitions

| Company | Type/lens | Metric as named | Their definition | Value | As of |
|---|---|---|---|---|---|
| ServiceNow | Enterprise, three-year subscriptions | Renewal rate | 100% minus attrition; attrition = contract value from lost customers ÷ (renewed value excluding price or user changes + lost value); downsell at customers who stay is not counted | 98% | 2025[^servicenow] |
| Clarivate | Information services | Annual renewal rate | Value renewed, including downgrades, ÷ value up for renewal; upgrades and price rises out; open renewals out of both sides | 92.5% | 2025[^clarivate] |
| GitLab | Developer tools, seats plus usage | Renewal rate (internal dashboard) | Won ATR ÷ ATR, quarter to date | not published | 2026[^gitlabcs] |

ServiceNow's rate is a lost-customer measure, so it reads higher than a rate that also counts downgrades, like Clarivate's.[^servicenow][^clarivate]

## What good looks like

- The base is the value due in the period, written down with the cap rule (downgrades in, upsell and price out) and the treatment of open renewals.[^clarivate][^kellogg]
- Each renewal carries its original due date, so a renewal signed late or early counts in the period it was due.[^gainsight]
- The rate is reported against a target by segment each month, from actuals, beside a separate renewal forecast.[^gitlabcs]
- Gross and net renewal are forecast separately on the same base, so churn is not hidden by upsell.[^czforecast]
- **By company type:** enterprise systems of record on multi-year terms report rates near 98% (ServiceNow);[^servicenow] subscription data businesses with annual terms nearer 92% (Clarivate).[^clarivate] Companies with mostly multi-year contracts have a small ATR in any one quarter, so the rate swings more.[^unsourced]

## Pitfalls

- **Wrong base.** Dividing by all ARR instead of ATR makes the loss look smaller in quarters with few renewals due; GRR and renewal rate are different numbers.[^kellogg][^saascap]
- **Upsell leaking in.** If renewed value includes upgrades, the rate can pass 100% and stops being gross; Stripe's guide shows this confusion.[^stripe] Cap each contract at its prior value.[^clarivate]
- **Logo-loss only.** ServiceNow's method ignores downsell at customers who renew; say whether downgrades count.[^servicenow]
- **Open renewals.** Leaving open renewals out of both sides (as Clarivate does) raises the rate if the open ones later churn; report them.[^clarivate]
- **Churn on notice.** Booking churn when the customer gives notice, not at contract end, pulls losses into the wrong period.[^kellogg]

[^kellogg]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30.
[^czforecast]: Lu, "Customer renewal forecast", ChurnZero, 2023-05-25, updated 2025-12-17.
[^gitlabcs]: GitLab Handbook, "Customer Success Monthly Metrics Dashboard", 2026-09-13.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^clarivate]: Clarivate, 10-K for 2025, filed 2026.
[^stripe]: Stripe, "SaaS renewal rate", updated 2025-12-19 (vendor).
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09.
[^unsourced]: The agent's reasoning; needs a source.
