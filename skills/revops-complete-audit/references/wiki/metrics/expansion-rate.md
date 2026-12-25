---
type: Metric
title: "Expansion rate"
description: "Expansion ARR (upsell, cross-sell and price rises) from customers paying at the start of a 12-month window, as a share of their starting ARR."
status: draft
tags: [expansion, renewals, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.renewal-expansion.expansion_rate
x-revops-synonyms: ["gross expansion rate", "expansion ARR rate"]
x-revops-hint: "Trailing 12 months, cohort of customers paying at the start: their expansion ARR ÷ their starting ARR; leave out new customers' ARR and one-off fees, and don't net off churn or downgrades (that is NRR)."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: trailing_12m, cohort: start_of_window, grain: account, excludes: [new_customers_in_period, one_off_revenue], splits: [segment, revenue_type], direction: higher_better }
sources:
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: czforecast, resource: /sources/churnzero-renewal-forecast.md }
  - { id: stripebill, resource: /sources/stripe-billing-analytics.md }
  - { id: chartmogulexp, resource: /sources/chartmogul-expansion-refresher-2018.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: highalphablog, resource: /sources/high-alpha-expansion-revenue-2026.md }
  - { id: zylo, resource: /sources/zylo-saas-pricing-trends-2026.md }
  - { id: clarivate, resource: /sources/clarivate-10k-fy2025.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: elastic, resource: /sources/elastic-10k-fy2026.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: twilio10k, resource: /sources/twilio-10k-2025.md }
  - { id: zoom10k, resource: /sources/zm-10k-fy2026.md }
  - { id: kellogg, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "definition and reporting; customer success operations tracks the pipeline behind it" }
  - { rel: input_to, to: /metrics/net-revenue-retention.md, note: "on the same cohort and window, NRR = GRR + expansion rate" }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric, next to GRR and NRR" }
---

# Expansion rate

## Definition

How much more a group of existing customers pays at the end of a 12-month window than at the start, from upsell, cross-sell and price rises only, as a share of what they paid at the start. These are the items gross revenue retention leaves out and net revenue retention adds back.[^saascap] Expansion is additional recurring revenue from existing customers, usually from add-ons and upsells.[^chartmogulexp]

## Formula

- **Numerator:** expansion ARR over the trailing 12 months from customers paying at the start: upsell (more seats or usage), cross-sell (other products) and price rises.[^saascap] Count each customer's increase once, net of any downgrade on the same account, or gross, but say which.[^kellogg]
- **Denominator:** ARR of the same customers at the start of the window.[^saascap]
- **Window:** 12 months, comparing the same customers' recurring revenue with a year earlier.[^saascap]
- **Excluded:** ARR from customers who joined during the window; one-off and services fees.[^saascap]
- **Identity:** on the same cohort and window, [net revenue retention](net-revenue-retention.md) = [gross revenue retention](gross-revenue-retention.md) + expansion rate, because NRR adds back exactly what GRR leaves out.[^saascap] A vendor's renewal forecast uses the same split, forecasting upsell, downsell and churn separately.[^czforecast]

## When and how it is measured

From the ARR or MRR movement report, which already classifies each change as new, expansion, contraction or churn ([ARR bridge](arr-bridge.md)).[^stripebill] Take the expansion line for customers in the starting cohort only. Split by revenue type (seats or volume, new products, price), because price rises and volume growth mean different things for the customer relationship.[^unsourced]

## Benchmarks

No survey found reports expansion as a share of starting ARR. Surveys report expansion as a share of new ARR instead; Benchmarkit's all-company figures are on the [ARR bridge page](arr-bridge.md). For expansion net of churn, see the [NRR page](net-revenue-retention.md).

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Private SaaS by ARR band, expansion share (base unconfirmed: net new ARR in the report note, total revenue in the firm's blog) | 15% (under $1M), 23% ($1–5M), 34% ($5–20M), 40% ($20–50M), 60% (over $50M) | 2025; VC-published survey of 800+ companies, self-reported | High Alpha[^highalpha][^highalphablog] | survey |
| Private SaaS, older survey | median 19% of ARR from upsells and expansion; base not explained | 2017 KBCM and forEntrepreneurs survey, cited in 2018 | ChartMogul[^chartmogulexp] | vendor |
| IT leaders meeting price increases at renewal | 79% in the past 12 months | 2026; buyer-side vendor's index, sample not stated | Zylo[^zylo] | vendor |

**Where sources disagree.** High Alpha's 15–60% (2025) and the 19% from 2017 measure different bases and years and cannot be compared directly; High Alpha's own blog describes the 23%, 34% and 40% band figures as a share of total revenue rather than of net new ARR.[^highalpha][^highalphablog][^chartmogulexp]

### Named companies and their definitions

Public companies disclose expansion only inside net figures, each on its own definition; the values are on the [NRR page](net-revenue-retention.md).

| Company | Type/lens | Metric as named | Their definition | Value | As of |
|---|---|---|---|---|---|
| Elastic | Open-source plus cloud | Net Expansion Rate | Weighted average of trailing monthly rates; includes renewal, contraction and attrition, so it is net, not gross expansion | see NRR page | April 2026[^elastic] |
| MongoDB | Cloud consumption | Net ARR expansion rate | Period-end ARR from year-earlier customers ÷ their base ARR, churned customers included | see NRR page | January 2026[^mongodb] |
| Twilio | API, mostly usage | Dollar-Based Net Expansion Rate | Revenue from active accounts in a quarter ÷ same quarter a year earlier | see NRR page | 2025[^twilio10k] |
| Zoom | Seat-based, Enterprise segment | Net dollar expansion rate | Trailing 12 months, Enterprise customers only | see NRR page | January 2026[^zoom10k] |
| Clarivate | Information services | (renewal rate) | Keeps price improvements and upgrades out of its renewal rate, so they show only as ACV growth | — | 2025[^clarivate] |

## What good looks like

- Expansion, downgrade and churn are each reported on the same cohort, so GRR + expansion rate reconciles to NRR.[^saascap][^czforecast]
- The expansion line comes from the ARR movement report, with every customer change classified once.[^stripebill]
- Price-driven expansion is reported apart from seat, usage and cross-sell expansion, as Clarivate keeps price out of its renewal rate.[^clarivate][^unsourced]
- Expansion's share rises with scale, from about 15% under $1M ARR to 60% above $50M in one survey (whether of new ARR or of total revenue is unconfirmed); a scaled company with a low share has a weak expansion motion.[^highalpha]
- **By company type:** usage-priced companies expand mainly through consumption, which customers control (MongoDB attributes growth to more usage by large customers);[^mongodb] seat-based enterprise software can see little or no net expansion (Zoom Enterprise);[^zoom10k] enterprise systems of record exclude price and user changes from renewal measures.[^servicenow]

## Pitfalls

- **Net expansion rates are NRR.** Names like "net expansion rate" or "dollar-based net expansion rate" include churn and contraction; they are not this metric.[^elastic][^twilio10k]
- **Price rises read as adoption.** With 79% of buyers meeting renewal price increases in one vendor's index, a rising expansion rate can be all price; split price from volume.[^zylo][^unsourced]
- **New customers in the numerator.** Expansion from customers who joined during the window belongs in new ARR, not here.[^saascap]
- **Usage swings.** In consumption pricing, a quarter of higher use shows as expansion and can reverse; MongoDB annualises 90 or 30 days of usage, so short windows swing more.[^mongodb]
- **Netting inside an account.** Netting an upsell against a downgrade on the same account lowers both expansion and contraction; say whether you net.[^kellogg]

[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09.
[^czforecast]: Lu, "Customer renewal forecast", ChurnZero, 2023-05-25, updated 2025-12-17.
[^stripebill]: Stripe, "Billing analytics" documentation, undated (vendor).
[^chartmogulexp]: Shelley, "SaaS metrics refresher: expansion", ChartMogul, 2018-09-26 (vendor).
[^highalpha]: High Alpha, "2025 SaaS Benchmarks Report", 2025 (VC-published survey).
[^highalphablog]: High Alpha, "How expansion revenue drives sustainable SaaS growth", 2026-02-06.
[^zylo]: Wood, "SaaS pricing trends", Zylo, 2026-06-09 (vendor).
[^clarivate]: Clarivate, 10-K for 2025, filed 2026.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^elastic]: Elastic, 10-K for the fiscal year ended 2026-04-30, filed 2026.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^twilio10k]: Twilio, 10-K for 2025, filed 2026.
[^zoom10k]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^kellogg]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^unsourced]: The agent's reasoning; needs a source.
