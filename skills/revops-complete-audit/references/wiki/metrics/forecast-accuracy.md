---
type: Metric
title: "Forecast accuracy"
description: "How far the forecast made at a fixed point in a period was from the actual result, measured the same way every period."
status: stable
tags: [forecasting, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.forecast_accuracy
x-revops-synonyms: ["forecast error"]
x-revops-hint: "Compare the forecast snapshot taken at a fixed point (e.g. week 3) with the actual, per stream; report signed error for bias beside absolute percentage error, over the last four to eight periods."
x-revops-spec: { kind: ratio, unit: percent, aggregation: mean, window: stated, cohort: none, grain: forecast, splits: [deal_type, forecast_method, forecast_category, owner], direction: lower_better }
sources:
  - { id: fpp3, resource: /sources/hyndman-fpp3-forecast-accuracy.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: kboard, resource: /sources/kellblog-board-forecast-2018.md }
  - { id: kvp, resource: /sources/kellblog-vp-forecast-2017.md }
  - { id: fildes07, resource: /sources/fildes-goodwin-interfaces-2007-judgment.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: clouded, resource: /sources/clouded-judgement-q1-2025.md }
  - { id: balderton, resource: /sources/balderton-founders-guide-2023.md }
  - { id: gartner, resource: /sources/gartner-forecast-confidence-2020.md }
  - { id: xactly, resource: /sources/xactly-forecasting-benchmark-2024.md }
  - { id: clari, resource: /sources/clari-salesloft-forecasting-guide.md }
  - { id: larkin, resource: /sources/larkin-gaming-enterprise-software-2014.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/revenue-forecasting.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: measures, to: /areas/finance-revenue-recognition.md }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "month-end lookback and QBR" }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "stores snapshots and scores each forecaster" }
---

# Forecast accuracy

## Definition

The difference between the forecast submitted at a fixed point in a period (for example the end of week 3) and the actual result, for each forecast stream: new business, expansion, renewal and consumption. Practitioners measure new-business accuracy as the week-3 forecast against the result.[^balderton]

## Formula

- **Error** = actual − forecast. Keep the sign: a run of under-forecasts is sandbagging, a run of over-forecasts is optimism.[^fpp3]
- **Absolute percentage error** for one period = |actual − forecast| ÷ actual; its mean over periods is MAPE. It fails when actuals are zero or near zero and weighs over- and under-forecasts unequally.[^fpp3]
- **Against a benchmark:** divide a method's error by a naive forecast's error (last period, or the same period last year). Below 1 means the method adds something.[^fpp3]
- **Per method and per person:** score the rep sum, manager sum, weighted pipeline and leader call separately.[^ktri] Forecasting research also advises tracking the effect of every judgmental adjustment.[^fildes07]
- One operator used |actual − forecast| ÷ actual, tracked separately for commit and best case.[^operator]

## When and how it is measured

Snapshot each forecast at fixed points every period, store it, and compare at period end; report error and bias over the last four to eight periods.[^ktri][^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Sales leaders and sellers | 45% had high confidence in their forecast accuracy | 2020, sample not stated | [^gartner] | survey |
| North American sales and finance staff | typical error: 20% of respondents under 5%, 38% at 5–9%, 36% at 10–19%, 6% at 20–25%, 1% over 25% | March 2024; 405 respondents | [^xactly] | vendor |
| Same, by function | about 66% of finance leaders usually off by less than 9%; 52% of sales leaders off by 10% or more | same | [^xactly] | vendor |
| Same | 4 in 5 missed a quarterly forecast in the past year; over half missed two or more times | same | [^xactly] | vendor |
| Sales leaders, no method stated | 93% can't forecast within 5% with two weeks left | 2020 blog | [^clari] | vendor |
| One scale-up's target | middle call within about ±3–5%, with the commit-to-high range converging over the quarter | 2024, Workato (self-reported) | [^workato] | practitioner |
| One operator's target | within about 5–10% of the commit set at quarter start | 2026 interview | [^operator] | operator |
| Practitioner standard for the sales leader's number | beaten about 9 quarters in 10 (a miss about once every 2.5 years); best case reached about 20% of the time | 2017–2018 | [^kvp][^kboard] | practitioner |
| One company, illustration | manager-level forecast within about 1% in one quarter; stage-weighted value 20% low | 2021 | [^ktri] | practitioner |
| Public cloud software, Q1 2025 | about 92% of 60 companies beat revenue consensus, median beat about 2.2%; companies often guide to the low end of internal projections | 2025 | [^clouded] | practitioner |

The surveys disagree: a fifth of one vendor's respondents say they are usually within 5%, while another vendor's blog says 93% can't reach 5% even two weeks out.[^xactly][^clari] No independent benchmark of actual error by segment was found.

## What good looks like

- Accuracy is judged on the early snapshot, not the last forecast of the period.[^balderton][^operator]
- Signed error is reported per stream and per forecaster, so a run in one direction is visible.[^fpp3]
- Each method is scored, and the leader's call beats a naive benchmark.[^fpp3][^ktri]
- Commit and best case are scored separately.[^operator]
- Error at the snapshot is under 10%, and the best teams are under 5%, a band about a fifth of one vendor survey's respondents report.[^xactly]
- **By company type:** usage-based companies report consumption error apart from bookings, because their visibility of timing is limited.[^mongodb] Public companies deliberately forecast conservatively for guidance, so beating the number is the norm.[^clouded]

## Pitfalls

- Measuring the last forecast of the period, when most deals are closed, flatters accuracy.[^balderton]
- An accurate total can hide offsetting errors between teams or streams.[^unsourced]
- Quarter-end discounting can make the forecast look right while costing margin; steep accelerators have been shown to cause deal timing and lower prices.[^larkin][^gartner]

[^fpp3]: Hyndman and Athanasopoulos, "Forecasting: principles and practice", 3rd edition, online, read 2026-12-11.
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^kboard]: Kellogg, "How to present a quarterly sales forecast to your SaaS company board", Kellblog, 2018-09-17.
[^kvp]: Kellogg, "How to train your VP of sales to think about the forecast", Kellblog, 2017-05-10.
[^fildes07]: Fildes and Goodwin, "Against your better judgment? How organizations can improve their use of management judgment in forecasting", Interfaces, 2007 (abstract; survey of 149 forecasters and four case studies, mostly outside sales).
[^workato]: RevOps FM, episode 36, with Workato's COO of GTM operations, 2024-06-10 (self-reported).
[^clouded]: Clouded Judgement, "A look back at Q1 '25 public cloud software earnings", 2025-06-17.
[^balderton]: Kellogg and Lavner, "Founder's guide to B2B sales", Balderton Capital, 2023.
[^gartner]: Gartner, press release on forecast confidence, 2020-02-12.
[^xactly]: Xactly, "2024 sales forecasting benchmark report", survey of 405 North American sales and finance staff, 2024-07 (vendor).
[^clari]: Clari, "Sales forecasting guide", blog, 2020-02-04 (vendor; no method stated).
[^larkin]: Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 (abstract).
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
