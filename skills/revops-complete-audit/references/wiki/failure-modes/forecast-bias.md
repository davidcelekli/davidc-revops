---
type: Failure Mode
title: "Forecast bias: sandbagging and happy ears"
description: "Sellers or managers consistently forecast below what they expect to close (sandbagging) or above it (happy ears), and nobody measures the bias."
status: stable
tags: [forecasting, sales]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: einstein, resource: /sources/salesforce-einstein-forecasting-2017.md }
  - { id: misra, resource: /sources/misra-nair-quota-removal-2011.md }
  - { id: fildes09, resource: /sources/fildes-goodwin-ijf-2009-judgmental-adjustments.md }
  - { id: fildes07, resource: /sources/fildes-goodwin-interfaces-2007-judgment.md }
  - { id: clouded, resource: /sources/clouded-judgement-q1-2025.md }
  - { id: fpp3, resource: /sources/hyndman-fpp3-forecast-accuracy.md }
  - { id: gartner, resource: /sources/gartner-forecast-confidence-2020.md }
  - { id: larkin, resource: /sources/larkin-gaming-enterprise-software-2014.md }
  - { id: xactly, resource: /sources/xactly-forecasting-benchmark-2024.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: signalled_by, to: /metrics/commit-bridge.md, note: "deals moved into commit with no new buyer evidence" }
  - { rel: occurs_in, to: /connective/revenue-forecasting.md }
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: signalled_by, to: /metrics/forecast-category-conversion.md }
  - { rel: signalled_by, to: /metrics/commit-slip-rate.md }
  - { rel: signalled_by, to: /metrics/forecast-accuracy.md }
  - { rel: fix_verified_by, to: /metrics/forecast-accuracy.md }
---

# Forecast bias: sandbagging and happy ears

## What happens

- **Happy ears:** a seller hears interest as commitment. Rep-level forecasts tend to be optimistic.[^ktri] In supply-chain forecasting, upward judgmental adjustments were much less likely to improve accuracy than downward ones, which the authors read as optimism bias; this is an analogy, not sales data.[^fildes09]
- **Sandbagging:** a seller forecasts low to look good at the end or to keep quota down. One study concluded that reps may have held sales back across periods to suit the quota plan.[^misra]
- **Leader pressure:** where expense budgets are tied to the forecast, leaders may inflate it.[^ktri]
- **Built from quota:** most sellers miss quota (78% in one 2025 vendor dataset), so a forecast built from quota runs high.[^ebstagtm]

The bias is predictable per person, so it can be measured and corrected.[^einstein]

## Signal

- The same people are always under, or always over, at period end.[^einstein]
- Commit converts near 100% while much best case also closes (sandbagging), or commit converts poorly (happy ears).[^unsourced]
- Discounts approved late "to make the number".[^gartner][^larkin]

## How to check

Ask FCS-Q04 and FCS-Q09. Compute signed error and commit conversion per forecaster over four to eight periods.[^fpp3][^ktri]

## Fix

- Measure each forecaster's signed error and show it in forecast reviews.[^fpp3][^einstein]
- Put the call next to weighted and statistical forecasts, and ask about the gaps.[^ktri]
- Require a written reason for each manager adjustment, and track whether adjustments helped, as forecasting research advises.[^fildes07]
- Don't tie expense budgets to the forecast.[^ktri]
- Owner: sales leadership, with RevOps producing the measures.
- Common snag: reps see bias tracking as a threat. Frame it as calibration.[^unsourced]

## How to verify the fix

Signed error per forecaster moves towards zero, and the spread between forecasters narrows.[^fpp3]

## What good looks like

- Signed error and commit conversion are tracked per forecaster, and each person's bias is shown in the review.[^ktri][^einstein]
- Sales and finance forecasts are both scored: in one vendor survey, about 66% of finance leaders were usually within 9%, while 52% of sales leaders were off by 10% or more.[^xactly]
- Large and small adjustments are told apart: in the supply-chain study, large adjustments helped and small ones often hurt.[^fildes09]

## Varies by segment

- [Enterprise](../segments/enterprise.md) and long cycles: a few deals decide the period and sellers control timing, so bias matters most.[^larkin]
- Public companies deliberately guide to the low end of internal projections, so beating the number is expected; about 92% of 60 cloud companies beat consensus in Q1 2025.[^clouded]

[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^einstein]: Salesforce, "Salesforce introduces Sales Cloud Einstein Forecasting", press release, 2017-09-19 (vendor).
[^misra]: Stanford GSB, "Eliminating sales quotas may stimulate profits", 2011-09-01, on Misra and Nair.
[^fildes09]: Fildes, Goodwin, Lawrence and Nikolopoulos, "Effective forecasting and judgmental adjustments", International Journal of Forecasting, 2009 (abstract; supply-chain forecasts, an analogy).
[^fildes07]: Fildes and Goodwin, "Against your better judgment?", Interfaces, 2007 (abstract; forecasting in general, not sales).
[^clouded]: Clouded Judgement, "A look back at Q1 '25 public cloud software earnings", 2025-06-17.
[^fpp3]: Hyndman and Athanasopoulos, "Forecasting: principles and practice", 3rd edition, online, read 2026-12-11.
[^gartner]: Gartner, press release on forecast confidence, 2020-02-12.
[^larkin]: Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 (abstract).
[^xactly]: Xactly, "2024 sales forecasting benchmark report", survey of 405 North American sales and finance staff, 2024-07 (vendor).
[^ebstagtm]: Ebsta and Pavilion, "GTM Benchmarks 2025", 655,000 opportunities across 387 companies, 2025 (vendor).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
