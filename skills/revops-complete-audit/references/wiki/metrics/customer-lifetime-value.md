---
type: Metric
title: "Customer lifetime value (LTV)"
description: "Gross profit (or contribution) a customer generates over its whole relationship with the company."
status: stable
tags: [finance, retention, efficiency]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.customer_lifetime_value
x-revops-synonyms: ["LTV", "CLV", "CLTV"]
x-revops-hint: "Built from gross profit or contribution, never revenue; with short history measure actual 12- or 24-month LTV per cohort rather than predicting lifespan, and say which version is used."
x-revops-spec: { kind: composite, unit: currency, aggregation: formula, window: cohort_life, cohort: none, grain: account, splits: [cohort_period, segment], inputs: [gross-margin, net-revenue-retention, logo-churn-rate, customer-acquisition-cost], direction: higher_better }
sources:
  - { id: cohen, resource: /sources/asmartbear-ltv-2013.md }
  - { id: a16z16, resource: /sources/a16z-16-metrics-2015.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: skok, resource: /sources/skok-saas-metrics-2.md }
  - { id: tunguzltv, resource: /sources/tunguz-ltv-cac-2017.md }
  - { id: bvp100, resource: /sources/bvp-scaling-to-100m.md }
  - { id: a16zai, resource: /sources/a16z-new-business-of-ai-2020.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: input_to, to: /metrics/ltv-to-cac-ratio.md }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# Customer lifetime value (LTV)

## Definition

The profit a customer generates over its lifetime. Definitions vary: total gross profit over the lifetime,[^cohen] the present value of future net profit,[^a16z16] or cumulative gross profit net of CAC for a cohort.[^sacksm]

## Formula

- **Contribution version:** contribution margin per customer × average customer lifespan.[^a16z16]
- **Cohort version:** cumulative gross profit from a cohort, net of its CAC, tracked month by month.[^sacksm]
- **Short-history version:** measure 12-month and 24-month LTV from actual data rather than predicting lifespan.[^a16z16]
- **Inputs:** [Gross margin](gross-margin.md), retention ([net revenue retention](net-revenue-retention.md) or churn) and revenue per customer.[^sacksm][^cohen]
- **Window:** the expected lifetime, or a fixed 12 or 24 months for young companies.[^a16z16]
- **Excluded:** revenue that isn't profit; a16z calls using revenue a common mistake.[^a16z16]

## When and how it is measured

Quarterly or yearly, by cohort and by segment.[^skok][^sacksm] With net retention above 100%, LTV keeps rising instead of flattening.[^sacksm]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| what one investor wants at Series A | Healthy cohorts cross zero (gross profit = CAC) before month 12 and reach at least 3x CAC | 2021 | Craft Ventures[^sacksm] | practitioner |
| HubSpot, as reported by a critic | One company's LTV rose 3x in 18 months | 2013 | Cohen[^cohen] | practitioner |

## What good looks like

- The definition (gross profit, contribution or net profit; discounted or not) is written down.[^a16z16][^cohen]
- Early companies report actual 12- and 24-month cohort value, not a projected lifetime.[^a16z16][^tunguzltv]
- LTV is cut by segment; segments with different churn have very different LTV.[^skok]
- **By company type:** SMB customers churn more, so LTV is lower.[^skok][^bvp100] Usage-priced and high-NRR companies see LTV grow over time.[^sacksm] LTV is built on gross profit, so low-margin AI companies, which a16z found often run 50–60% margins, earn less LTV per dollar of revenue.[^a16zai][^sacksm]

## Pitfalls

- **Unstable:** every input changes; a number that can move 2x in a year leads to bad decisions.[^cohen]
- **Too little data:** at 10% churn, 73% of customers are still paying after three years, so lifetime can't be measured yet.[^tunguzltv]
- **Revenue instead of profit.**[^a16z16]

[^cohen]: Cohen, "Why I don't like the LTV metric", 2013-10-07.
[^a16z16]: a16z, "16 Startup Metrics", 2015-08-21.
[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.
[^skok]: Skok, "SaaS Metrics 2.0", For Entrepreneurs, 2013, updated.
[^tunguzltv]: Tunguz, "The False Confidence of the LTV/CAC Ratio", 2017-11-09.
[^bvp100]: Bessemer, "Scaling to $100 Million", 2021-09-21.
[^a16zai]: Casado and Bornstein, "The New Business of AI", a16z, 2020-02-16.

