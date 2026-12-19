---
type: Metric
title: "Forecast category conversion"
description: "For each forecast category (commit, best case, pipeline), the share of its value at a fixed point in the period that closed won in the period."
status: stable
tags: [forecasting, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.forecast_category_conversion
x-revops-synonyms: []
x-revops-hint: "Freeze category membership and value on a fixed snapshot day; closed-won value by period end from those deals / the category's snapshot value, with count-based conversion beside it."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: period, cohort: active_at_date, grain: opportunity, splits: [forecast_category, owner], direction: context }
sources:
  - { id: sloftfc, resource: /sources/salesloft-forecast-categories.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: kupside, resource: /sources/kellblog-upside-unlikely-2018.md }
  - { id: kvp, resource: /sources/kellblog-vp-forecast-2017.md }
  - { id: kboard, resource: /sources/kellblog-board-forecast-2018.md }
  - { id: balderton, resource: /sources/balderton-founders-guide-2023.md }
  - { id: pointnine, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
x-revops-relations:
  - { rel: measures, to: /connective/revenue-forecasting.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: input_to, to: /metrics/forecast-accuracy.md }
  - { rel: reviewed_in, to: /connective/revenue-forecasting.md, note: "weekly forecast call" }
  - { rel: owned_by, to: /roles/revops-analyst.md }
---

# Forecast category conversion

## Definition

For each forecast category, the value of deals in it at a fixed snapshot that closed won by the end of the period, divided by the category's value at the snapshot. It shows whether each category means what its rules say, and gives the weights for a category-weighted forecast.[^ktri]

For commit, the complement is defined on [Commit slip rate](commit-slip-rate.md).

## Formula

- Closed-won value in the period from deals in category C at the snapshot ÷ value of category C at the snapshot.[^ktri]
- Snapshot on a fixed day (for example the end of week 3), and measure per rep and per manager as well as in total.[^ktri]
- Report count-based conversion beside value-based, because one large deal can swing a category.[^unsourced]

## When and how it is measured

Every period, from stored snapshots. Average several periods, use the results as category weights, and correct them when they are consistently off.[^ktri]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Practitioner weights | commit about 90%, forecast about 70%, upside about 30–33%, unlikely about 5% | 2017–2018, one practitioner | [^kvp][^kupside] | practitioner |
| Same author, investor guide | commit 90%, forecast 70%, upside 30%, unlikely 0% | 2023 | [^balderton] | practitioner |
| Upside and unlikely deals | about 75% are lost | 2018, one practitioner | [^kupside] | practitioner |
| Illustrative category weights | 0.3, 0.7, 0.9 (upside, forecast, commit) | 2021 | [^ktri] | practitioner |
| Vendor rule of thumb | about 90% of commit expected to close | 2021, not measured | [^sloftfc] | vendor |
| One operator's best case | roughly 40–60% expected to close | 2026 interview | [^operator] | operator |
| Best case as a total | a number the sales leader reaches about 20% of the time | 2017–2018 | [^kvp][^kboard] | practitioner |
| Deals with close date moved more than three times | win 77% less often | 2024; 4.2 million opportunities | [^ebsta24] | vendor |

**"Best case" means different things.** For some it is a category of deals; for Point Nine it is a total, closed won plus commit plus everything in play; for Kellogg it is a number reached about one time in five. Say which before comparing.[^pointnine][^kboard][^sloftfc] The operator's 40–60% best case and the practitioners' 20% are therefore not in conflict as measured, but they can't be compared directly.

## What good looks like

- Each category has written entry rules; for commit they are checkable, such as a buyer with authority, a confirmed start date, a mutual action plan and a reason to buy now.[^sloftfc]
- Conversion per category is measured from fixed-day snapshots every period, per rep and per manager.[^ktri]
- Category weights in the weighted forecast come from this history.[^ktri]
- Categories stay in order every period: commit converts clearly above best case, and best case above pipeline.[^kupside]
- After the first month of the quarter, no current-quarter deal sits in pipeline: it is best case, commit, or moved out, as at GitLab.[^gitcmr]

## Pitfalls

- Commit converting near 100% while much best case also closes points to sandbagging; low commit conversion points to optimism.[^unsourced]
- Deals added to a category after the snapshot aren't counted, so the snapshot day matters.[^ktri]

[^sloftfc]: Salesloft, "Defining sales forecast categories", 2021-12-20 (vendor).
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^kupside]: Kellogg, "How to sales manage upside and unlikely deals", Kellblog, 2018-07-11.
[^kvp]: Kellogg, "How to train your VP of sales to think about the forecast", Kellblog, 2017-05-10.
[^kboard]: Kellogg, "How to present a quarterly sales forecast to your SaaS company board", Kellblog, 2018-09-17.
[^balderton]: Kellogg and Lavner, "Founder's guide to B2B sales", Balderton Capital, 2023.
[^pointnine]: Point Nine, "Sales forecasts and pipeline reviews", 2020-12.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitcmr]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas summarised, no text reused).
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
