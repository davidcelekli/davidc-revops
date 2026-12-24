---
type: Metric
title: "Average contract value (ACV)"
description: "Average annualised recurring value of the deals won in a period, with the median and the deal count beside it."
status: draft
tags: [sales, pricing, deal-desk]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.average_contract_value
x-revops-synonyms: ["ACV", "average deal size", "average selling price", "ASP"]
x-revops-hint: "Mean annualised recurring value (contract value / years) of new and expansion deals won in the period, shown with median and count; leave out renewals and one-off fees, and say how multi-year deals are annualised."
x-revops-spec: { kind: amount, unit: currency, aggregation: mean, stats: [mean, median, count], window: period, cohort: closed_in_period, grain: opportunity, excludes: [one_off_revenue, renewals], splits: [segment, deal_type], direction: context }
sources:
  - { id: stripeacv, resource: /sources/stripe-acv-guide-2026.md }
  - { id: cmacv, resource: /sources/chartmogul-acv-guide-2020.md }
  - { id: hockey, resource: /sources/hockeystack-acv-2025.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: scg26, resource: /sources/saas-capital-growth-2026.md }
  - { id: gitlabstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitlabops, resource: /sources/gitlab-sales-operations-job-family.md }
  - { id: skok, resource: /sources/skok-sales-comp.md }
  - { id: saastrcomp, resource: /sources/saastr-first-comp-plan.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: elastic, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "keeps the annualisation rule and the amount fields on the opportunity" }
  - { rel: input_to, to: /metrics/sales-velocity.md, note: "the average deal size term" }
  - { rel: input_to, to: /metrics/deal-profile-by-segment.md, note: "the profile uses this page's median, per segment" }
---

# Average contract value (ACV)

## Definition

The average yearly recurring value of the deals a company wins in a period. The letters ACV carry two meanings that are often mixed:

- **Annual contract value** is one contract's recurring value per year: a two-year $200,000 contract has an ACV of $100,000.[^stripeacv]
- **Average contract value** is the average of that figure across deals, used to judge sales performance by segment, channel or region.[^cmacv]

This page is the second: the average across won deals, built from each deal's annualised value. It differs from [Deal profile by segment](deal-profile-by-segment.md), which is a per-segment composite of the median won contract value, the median cycle and the win rate. This page is the deal-size figure alone, across all won deals, with the mean as its headline and the median and count beside it.

## Formula

- **ACV** = sum of annualised recurring value of won deals closed in the period ÷ number of those deals.[^cmacv][^hockey]
- **Annualised value of one deal** = total recurring contract value ÷ contract term in years.[^stripeacv][^cmacv]
- **Stats:** report the mean, the median and the deal count; one large deal moves the mean far more than the median.[^unsourced]
- **Window:** deals won (closed) in the month or quarter.[^hockey]
- **Excluded:** one-off charges such as set-up, onboarding and implementation;[^stripeacv] renewals, which are reported on their own. New business and expansion are shown separately.[^unsourced]
- **Value used:** the amount on the won deal, not the value when it was first qualified; GitLab stamps the qualified-stage value separately for deal-size analysis.[^gitlabstages]

## When and how it is measured

Monthly and quarterly from closed-won opportunities, split by segment and deal type. The same annualised amount feeds [Sales velocity](sales-velocity.md) as average deal size and the per-segment medians in [Deal profile by segment](deal-profile-by-segment.md). Commission plans often pay on first-year ACV,[^saastrcomp] and one investor says to pay on ACV or MRR rather than total contract value unless the full amount is collected up front.[^skok] New-customer ACV should exceed the cost of acquiring the customer.[^sacksm]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| B2B companies (SDR study) | average selling price $44K, up from $27K in 2022 (the driver of pipeline per SDR on [that page](pipeline-per-sdr.md)) | 2025, 351 companies | Bridge Group[^bridgesdr] | survey |
| B2B SaaS, US, UK and Canada | $20.8K, set against a median benchmark; ACV defined as new-business revenue ÷ won deals; deals above $500K and below $5K removed | published 2025-12, 54 companies, period not stated | HockeyStack[^hockey] | vendor |
| Mixed B2B, 2023 against 2022 | deal values down 21% | 2024 report, 4.2 million opportunities | Ebsta and Pavilion[^ebsta24] | vendor |
| AE study | AE and customer success roles tend to merge below about $25K average deal size | 2026 survey | Bridge Group[^bridgeae] | survey |
| Private B2B SaaS | ACV shows no overall correlation with growth rate | 2026, 1,000+ companies | SaaS Capital[^scg26] | survey |

**Where sources disagree.** Bridge Group's $44K and HockeyStack's $20.8K differ in sample and in method: one is a survey average selling price, the other a vendor's trimmed figure from its own customers.[^bridgesdr][^hockey]

### Named companies and their definitions

No filing read for this page discloses an average contract value. Filers instead count customers above an ACV threshold (ServiceNow above $5M, Elastic above $100K); those counts are on [Customer count](customer-count.md). GitLab's sales operations roles are measured on incremental ACV (IACV) against plan.[^gitlabops]

## What good looks like

- One written rule says how a deal is annualised (total recurring value ÷ years) and that one-off fees are out.[^stripeacv][^cmacv]
- Mean, median and count are reported together, by segment and deal type.[^unsourced]
- The definition matches what commission pays on, or the difference is stated; many plans pay on first-year ACV.[^saastrcomp]
- New-customer ACV is read against CAC; one investor's rule is that it should exceed it.[^sacksm]
- **By company type:** below about $25K average deal size, AEs often own renewal and expansion too;[^bridgeae] self-serve tools sit in the hundreds of dollars a year (see [ARPA](average-revenue-per-account.md)); enterprise filers track counts of customers above $100K or $5M ACV.[^elastic][^servicenow]

## Pitfalls

- **Two meanings of ACV.** Annual value of one contract and average across deals share the letters; label which one a report shows.[^stripeacv][^cmacv]
- **Multi-year contracts.** Use the yearly value, not the total: a 36-month $6,000 contract is $2,000 of ACV.[^cmacv] Total contract value covers the whole term and sometimes includes one-time fees.[^stripeacv]
- **First-year against average annual value.** For ramped contracts, first-year value and the average over the term differ; commission often uses the first year.[^saastrcomp] Pick one and keep it.[^unsourced]
- **Short contracts.** ChartMogul does not scale up a six-month contract to a year; ARR treats it as ongoing.[^cmacv] Say which.
- **Renewals mixed in.** Renewals pull ACV towards the installed base's prices and hide what new deals sell for.[^unsourced]
- **Currency.** ServiceNow fixes ACV at the exchange rate when signed, so its band counts move with currency.[^servicenow]

[^stripeacv]: Stripe, "Annual contract value (ACV) in SaaS", 2026-01-21 (vendor).
[^cmacv]: ChartMogul, "The leader's guide to annual contract value (ACV)", 2020-11-06 (vendor).
[^hockey]: HockeyStack, "ACV, sales cycles and sales reps", 2025-12-15 (vendor).
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 2024-02 (vendor).
[^scg26]: SaaS Capital, "2026 private B2B SaaS company growth rate benchmarks", 2026.
[^gitlabstages]: GitLab Handbook, "Go-to-market resources", modified 2026-12-01.
[^gitlabops]: GitLab Handbook, "Sales Operations roles", modified 2026-10-30.
[^skok]: Skok, "SaaS sales compensation: how to design the right plan", For Entrepreneurs, undated.
[^saastrcomp]: SaaStr, "8 top tips to building your very first sales comp plan", undated.
[^sacksm]: Sacks, "The SaaS metrics that matter", 2021-10-18.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^elastic]: Elastic, 10-Q for the quarter ended 2026-10-31, filed 2026-11-20.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
