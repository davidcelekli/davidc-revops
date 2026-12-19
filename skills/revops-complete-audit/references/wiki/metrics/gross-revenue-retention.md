---
type: Metric
title: "Gross revenue retention (GRR)"
description: "Share of recurring revenue from existing customers kept over a period, counting churn and downgrades but not expansion, so it can't exceed 100%."
status: stable
tags: [renewals, retention, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
x-revops-id: revops.renewal-expansion.gross_revenue_retention
x-revops-synonyms: ["GRR", "gross dollar retention", "GDR"]
x-revops-hint: "Cohort of customers paying 12 months ago: cap each at their starting recurring revenue so expansion is never added back; leave out customers who joined in the window and one-off amounts."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: trailing_12m, cohort: start_of_window, grain: account, excludes: [new_customers_in_period, one_off_revenue, bookings_amounts, usage_above_commitment], splits: [deal_size_band, segment, pricing_model], direction: higher_better }
sources:
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: benchmarkit, resource: /sources/benchmarkit-2025.md }
  - { id: czforecast, resource: /sources/churnzero-renewal-forecast.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: bvp, resource: /sources/bvp-scaling-to-100m.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: alephbm, resource: /sources/aleph-benchmarkit-2026.md }
  - { id: mehta, resource: /sources/saastr-mehta-cs-2025.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: saascapgood, resource: /sources/saas-capital-good-retention-2025.md }
  - { id: chartmogul, resource: /sources/chartmogul-ai-churn-wave.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: workday, resource: /sources/wday-10k-fy2026.md }
  - { id: procore, resource: /sources/procore-10k-fy25.md }
  - { id: cfltcall, resource: /sources/cflt-q3-2025-call.md }
  - { id: salesforce, resource: /sources/salesforce-10k-fy2026.md }
  - { id: zoom10k, resource: /sources/zm-10k-fy2026.md }
  - { id: atlassian, resource: /sources/atlassian-10k-fy2026.md }
  - { id: saascfo, resource: /sources/saascfo-grr-benchmark-2026.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: lemkin13, resource: /sources/saastr-csm-hire-early-2013.md }
  - { id: kellogg, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: kellogg2, resource: /sources/saastr-kellogg-churn-is-dead.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "definition and reporting; finance co-owns it in many companies" }
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: input_to, to: /metrics/net-revenue-retention.md, note: "NRR adds expansion to what GRR keeps" }
---

# Gross revenue retention (GRR)

## Definition

Of the recurring revenue a group of existing customers paid at the start of a period, the share still paid at the end, after churn and downgrades. Upsell, cross-sell and price rises are left out, so GRR can't be higher than 100%.[^saascap] It shows how much revenue the company keeps before any growth.[^czforecast]

## Formula

- **Cohort method (used here):** recurring revenue at the end of 12 months from customers who were paying at the start, leaving out upsell, cross-sell and price rises ÷ recurring revenue from those same customers at the start.[^saascap] In practice each customer is capped at their starting amount, as SaaS Capital's definition does.[^saascapgood]
- **Numerator:** starting revenue minus churned revenue minus downgrades (contraction). Expansion is not added back.[^saascap]
- **Denominator:** recurring revenue from the cohort at the start of the period.[^saascap]
- **Window:** a one-year customer cohort, reported monthly or quarterly.[^saascap] Build cohorts forward from the starting group to avoid survivorship bias.[^kellogg]
- **Excluded:** customers who joined during the period;[^saascap] one-off and bookings-based amounts such as total contract value;[^kellogg] and, by this wiki's choice, usage above a commitment in usage-priced contracts.[^unsourced]

## When and how it is measured

Monthly or quarterly from the billing system, reconciled to the CRM's renewal outcomes. Report it by contract size, segment and pricing model, because the benchmarks differ by all three.[^saascap][^benchmarkit] The operator's teams watched it next to net revenue retention and logo churn.[^operator]

## Benchmarks

The single home for GRR figures. Surveys are self-reported and skew to the firms that answer.[^saascap][^benchmarkit]

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Private B2B software, all sizes | median 91% | 2025; over 1,000 firms, none under $1M ARR | SaaS Capital[^saascap] | survey |
| By contract size | 95% above $250,000 ACV; 90% under $12,000 | same | SaaS Capital[^saascap] | survey |
| By contract term | 94% multi-year, 90% annual, 89% month-to-month | same | SaaS Capital[^saascap] | survey |
| By funding | 92% bootstrapped, 90% equity-backed | same | SaaS Capital[^saascap] | survey |
| Vertical against horizontal | only minor differences | same | SaaS Capital[^saascap] | survey |
| B2B software | median 88%, down from 90% over three years; authors flag selection bias | 2025; 225 companies | Benchmarkit[^benchmarkit] | survey |
| By pricing model | 92% usage-based; 88% subscription and hybrid | same | Benchmarkit[^benchmarkit] | survey |
| B2B sellers using one sales-software vendor | 82%, down 8% relative to the prior report | 2025 report, mostly 2024; 655,000 opportunities plus 2,000+ sales leaders; vendor's own users | Ebsta and Pavilion[^ebsta] | vendor |
| B2B SaaS and AI-native | median 84% (from 88%); 75th percentile 91% (from 95%) | 2026 Benchmarkit report on 2025 data; sample not stated; one dataset read by two secondary sources | Aleph,[^alephbm] The SaaS CFO[^saascfo] | vendor; practitioner |
| Same dataset, by segment | seat-based pricing lowest median; vertical retains better than horizontal | same | The SaaS CFO[^saascfo] | practitioner |
| Private SaaS by ARR band | median 92% (under $1M), 92% ($1–5M), 88% ($5–20M), 90% ($20–50M), 88% (over $50M) | 2025; VC-published, self-reported | High Alpha[^highalpha] | survey |
| Private SaaS by contract value | 83% under $1,000 to 94% at $50,000–100,000; under $10,000 "most challenged" | same | High Alpha[^highalpha] | survey |
| Private SaaS by channel | 90% direct, 90% partners, 88% sales-assist, 88% marketplace, 87% self-service | same | High Alpha[^highalpha] | survey |
| Private software | median company lost 10% of revenue: 7 points full churn, 3 downsell; gross dollar churn 9% (12-month terms), 7% (24), 4% (36+) | 2025 data; small sample; secondary summary | KeyBanc via SaaStr[^keybanc] | practitioner |
| Rule of thumb by segment | 75–85% SMB, 85–92% enterprise-focused, 95%+ systems of record | 2025; one vendor CEO's view | SaaStr[^mehta] | practitioner |
| Rule of thumb by segment, older | typical 80–90%; 95%+ for the largest enterprise customers; 60–70% for very small businesses | 2013; one founder's view | SaaStr[^lemkin13] | practitioner |
| AI-native companies | median 40%; 70% above $250 a month, 23% under $50 | 2025; billing data skewed to small self-serve firms | ChartMogul[^chartmogul] | vendor |

**Where sources disagree.** The median runs from 84% (Benchmarkit 2026) to 91% (SaaS Capital), largely because of who answers; one vendor's own-user data shows 82%.[^alephbm][^saascap][^ebsta] SaaS Capital finds vertical and horizontal products about level; the 2026 Benchmarkit data has vertical ahead.[^saascap][^saascfo] One venture portfolio shows SMB with the highest churn, without a figure.[^bvp]

### Named companies and their definitions

Few public companies disclose gross retention, and those that do define it differently.

| Company | Type/lens | Metric as named | Their definition | Value | As of |
|---|---|---|---|---|---|
| ServiceNow | Enterprise system of record, three-year terms | Renewal rate | 100% minus attrition; attrition = contract value lost ÷ (renewed value excluding price and user changes + lost value); ignores downsell at retained customers | 98% in each of 2023–2025 | 2025[^servicenow] |
| Workday | Enterprise HR and finance system of record | Gross revenue retention rate | Retained recurring revenue from existing customers ÷ prior-period ARR | about 97% | January 2026[^workday] |
| Procore | Vertical (construction), priced on construction volume | Gross retention rate | (Prior-period ARR minus cancellations) ÷ prior-period ARR; customer losses only, no downsell | 95% (94%, 95% earlier) | 2025[^procore] |
| Confluent | Data infrastructure, hybrid | GRR (CFO remark on a call) | Not defined on the call | close to 90% | Q3 2025[^cfltcall] |
| Salesforce | Enterprise, sales-led | Attrition rate | Excludes Slack self-service and acquisitions in the year; a gross-style loss measure | about 8% | January 2026[^salesforce] |
| Zoom Online | Self-serve | Average monthly churn | Monthly, self-serve segment only | 2.8% a month | fiscal 2026[^zoom10k] |
| Atlassian | PLG-first hybrid | none | A text search of the filing found no GRR or churn rate | — | fiscal 2026[^atlassian] |

Systems of record win on gross retention: 95–98% at ServiceNow, Workday and Procore, against survey medians near 84–91%.[^servicenow][^workday][^procore][^alephbm][^saascap]

## What good looks like

- GRR is reported on a written definition (cohort, window, what is excluded), and finance and customer success use the same one; churn computed on ARR or on the amount available to renew gives very different results.[^saascap][^kellogg2]
- It is reported by contract-size band and pricing model, and compared with a benchmark for that band, not one overall median.[^saascap][^benchmarkit]
- It is shown next to net revenue retention, so expansion can't hide churn.[^czforecast]
- Every point of lost GRR can be traced to renewals closed lost or downgraded in the CRM, each with a churn outcome and reason.[^operator]
- GRR of 90% or more, which SaaS Capital calls table stakes; growth tracks NRR far more closely.[^saascap]
- Lost revenue is split into full churn and downsell, as in the KeyBanc survey (7 and 3 points).[^keybanc]
- **By company type:** contracts above $250,000 hold about 95% at the median and those under $12,000 about 90%.[^saascap] Enterprise systems of record hold 95–98% (ServiceNow, Workday, Procore);[^servicenow][^workday][^procore] SMB 75–85% in one vendor CEO's rule of thumb;[^mehta] AI-native tools under $50 a month far lower (23% median in one vendor's data).[^chartmogul] Usage-priced companies report higher GRR than subscription ones in one survey (92% against 88%).[^benchmarkit]

## Pitfalls

- **Different bases.** The cohort method uses all recurring revenue from a customer group. Renewal-rate methods use only the amount up for renewal in the period, which is the base in one vendor's forecast formula and in another vendor's renewal tool.[^czforecast][^gainsight] The two give different numbers; say which one is used.
- **Expansion leaking in.** Upsell signed at renewal is sometimes netted against a downgrade on another product. Practitioners differ: one nets expansion against shrinkage within the same account;[^kellogg] the vendor forecast counts downsell separately.[^czforecast] Say which.
- **Usage swings.** Usage customers control when they consume, so a quiet quarter can look like contraction.[^snowflake] Decide whether GRR uses committed or consumed revenue, and keep to it.
- **Survey bias.** Benchmarks are self-reported and lean towards the firms that answer them.[^saascap][^benchmarkit]
- **Renewal rate is not GRR.** ServiceNow's renewal rate leaves out downsell at customers who stay, so it reads higher than a cohort GRR on the same book would.[^servicenow]
- **Churn booked too early.** Count churn when the contract ends without renewal, not on notice; count non-payment churn when the receivable is written off.[^kellogg]

[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09.
[^benchmarkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^czforecast]: Lu, "Customer renewal forecast", ChurnZero, 2023-05-25, updated 2025-12-17.
[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30.
[^bvp]: Bessemer Venture Partners, "Scaling to $100 million", 2021-09-21.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^highalpha]: High Alpha, "2025 SaaS Benchmarks Report", 2025 (VC-published survey).
[^alephbm]: Aleph, "2026 SaaS benchmarks takeaways" (Benchmarkit 2025 data), undated (vendor summary).
[^mehta]: SaaStr, "The top 10 customer success metrics investors really care about in 2025", undated (Gainsight CEO).
[^keybanc]: SaaStr, "KeyBanc's 2026 AI x Software Survey", 2026-11-19 (secondary summary).
[^saascapgood]: SaaS Capital, "What is a good retention rate for a private SaaS company in 2025?", 2025-09-18.
[^chartmogul]: ChartMogul, "SaaS retention: the AI churn wave", 2025-12-10 (vendor).
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^workday]: Workday, 10-K for fiscal 2026, filed 2026-03-06.
[^procore]: Procore, 10-K for 2025, filed 2026-02-24.
[^cfltcall]: Confluent, Q3 2025 earnings call transcript, 2025-10-27.
[^salesforce]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^zoom10k]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^atlassian]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^saascfo]: Murray, "Your 88% GRR benchmark is gone. The new median is 84%", The SaaS CFO, 2026-06-30.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks", 2025. Vendor data from its own users; metric not defined.
[^lemkin13]: SaaStr, "Customer success managers: hire early and no squishy goals", 2013.
[^kellogg]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^kellogg2]: SaaStr, "Churn is dead, long live net dollar retention" (Kellogg), 2020.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
