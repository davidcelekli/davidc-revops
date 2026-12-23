---
type: Metric
title: "Average revenue per account (ARPA)"
description: "Recurring revenue per paying customer on a date: ARR or MRR divided by the customer count, with one-off fees and free users left out."
status: draft
tags: [reporting, pricing, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.revops-operating-system.average_revenue_per_account
x-revops-synonyms: ["ARPA", "average revenue per customer", "ARPC", "ARR per customer"]
x-revops-hint: "Recurring revenue on the as-of date / paying customers on the same date, using the customer-count definition; leave out one-off fees and free users, and say whether it is monthly (MRR) or annual (ARR)."
x-revops-spec: { kind: amount, unit: currency, aggregation: ratio_of_sums, window: point_in_time, cohort: active_at_date, grain: account, excludes: [one_off_revenue, free_or_promotional], splits: [segment, pricing_model], direction: context }
sources:
  - { id: cmarpa, resource: /sources/chartmogul-arpa-help.md }
  - { id: cmbill, resource: /sources/chartmogul-billing-report-2025.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: janz, resource: /sources/janz-five-ways-100m-2014.md }
  - { id: cursor, resource: /sources/sacra-cursor-100m-2025.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "computes it from the same ARR and customer count the board sees" }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: input_to, to: /metrics/customer-lifetime-value.md, note: "revenue per customer is one of LTV's inputs" }
---

# Average revenue per account (ARPA)

## Definition

The average recurring revenue each paying customer brings in. ChartMogul computes it as total monthly recurring revenue (MRR) divided by the number of paying subscribers, and treats ARPU and ARPC as the same metric.[^cmarpa] It shows the price point a company sells at, which goes with a sales model: one investor maps $100K+ a year to field sales, $10K+ to inside sales and $1K+ to no-touch selling.[^janz]

## Formula

- **ARPA** = recurring revenue on the as-of date ÷ paying customers on the same date.[^cmarpa]
- **Numerator:** ARR (annual) or MRR (monthly) on the date; ARR = 12 × MRR, without one-off revenue.[^sacksm] Say which, because the two differ twelvefold.
- **Denominator:** the [customer count](customer-count.md) on the same date. A customer with several subscriptions counts once; free subscriptions are not counted.[^cmarpa]
- **Window:** a snapshot at month or quarter end.[^unsourced]
- **Excluded:** one-off transactions such as set-up fees[^cmarpa] and customers on free or fully discounted plans.[^cmarpa]
- **Aggregation:** total revenue ÷ total customers, not the average of each segment's ARPA.[^unsourced]

## When and how it is measured

Monthly or quarterly from the billing system's MRR and the customer count, split by segment and pricing model. Report it next to customer count so a change in either is visible. It feeds [Customer lifetime value](customer-lifetime-value.md), whose page lists revenue per customer among its inputs.

## Benchmarks

No open survey reports a median ARPA; vendors publish other metrics by ARPA band instead.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Marketing and CRM software, freemium | average subscription revenue per customer $11,414 in 2025, $11,343 in 2024 (period revenue ÷ average customers) | fiscal 2025 | HubSpot 10-K[^hubspot] | filing |
| AI coding tool, mostly individual developers | about 360,000 customers paying $20–40 a month; about $276 average ACV | 2025-02, third-party estimate | Sacra[^cursor] | practitioner |
| SaaS companies at $250–500 ARPA (period not stated) | median NRR 88% on annual plans, 76% on monthly | 2024 data, 2,500+ companies | ChartMogul[^cmbill] | vendor |
| SaaS companies under $25 ARPA | median customer retention 62% annual, 41% monthly; gap about 10 points above $100 ARPA | same | ChartMogul[^cmbill] | vendor |
| SaaS companies at $1K+ ARPA | annual plans 55% of ARR, monthly plans 34% | same | ChartMogul[^cmbill] | vendor |

**Where sources disagree.** ChartMogul's help centre defines ARPA from MRR, while its billing report uses total revenue; HubSpot uses revenue over a period divided by the period's average customers.[^cmarpa][^cmbill][^hubspot] The three give different numbers for the same company.

## What good looks like

- One written definition says whether ARPA is monthly or annual, which customers count, and that one-off fees are out.[^cmarpa][^sacksm]
- ARPA uses the same customer count as the board deck, so ARPA × customers equals reported ARR or MRR.[^unsourced]
- ARPA is reported by segment and pricing model; retention differs sharply between ARPA bands and between monthly and annual plans.[^cmbill]
- A change in ARPA is explained as price, expansion or mix, since growth that comes only from mix is not a price gain.[^unsourced]
- **By company type:** freemium software with many small customers sits near $11K a year (HubSpot);[^hubspot] self-serve developer tools in the hundreds of dollars (Cursor estimate);[^cursor] enterprise field sales above $100K a year.[^janz] Customer counts these price points imply are on [Customer count](customer-count.md). Usage-heavy companies report concentration instead: Datadog's customers above $100K ARR hold 90% of ARR.[^datadog]

## Pitfalls

- **Monthly against annual.** MRR-based ARPA is a twelfth of ARR-based ARPA; comparisons across reports break when the unit isn't stated.[^sacksm][^cmarpa]
- **Period revenue against a snapshot.** HubSpot divides a period's revenue by the period's average customers; a snapshot divides the run-rate on one date by customers on that date. In a growing company the two differ.[^hubspot]
- **One-off revenue.** Set-up and services fees inflate ARPA in the month they are billed.[^cmarpa]
- **Free and trial users in the denominator** pull ARPA down; free subscriptions are left out in ChartMogul's method.[^cmarpa]
- **Average of averages.** Averaging segment ARPAs weights a segment of ten customers the same as one of ten thousand.[^unsourced]
- **Mix shift.** Losing small customers raises ARPA with no price change.[^unsourced]

[^cmarpa]: ChartMogul, "Chart: average revenue per account", help centre, 2026-11-20 (vendor).
[^cmbill]: ChartMogul, "SaaS billing report 2025", 2025-05-18 (vendor).
[^hubspot]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^janz]: Janz, "Five ways to build a $100 million business", The Angel VC, 2014-10-05.
[^cursor]: Sacra, "Cursor at $100M ARR", 2025-02-05 (third-party estimate).
[^sacksm]: Sacks, "The SaaS metrics that matter", 2021-10-18.
[^datadog]: Datadog, 10-K for 2025, 2026.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
