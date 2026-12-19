---
type: Metric
title: "Seller attrition rate"
description: "The share of sellers in a role who leave in a year, voluntarily or not."
status: stable
tags: [planning, sales, sdr]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.seller_attrition_rate
x-revops-synonyms: ["rep attrition", "sales turnover"]
x-revops-hint: "Leavers from the role in the last 12 months / average headcount in the role over those months, not start headcount; report voluntary, involuntary and promotions out of the role separately."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: trailing_12m, cohort: none, grain: seller, excludes: [promotions], splits: [role, exit_type], direction: lower_better }
sources:
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: kcap, resource: /sources/kellblog-capacity-model-2020.md }
  - { id: rre, resource: /sources/kellblog-ramped-rep-equivalents-2018.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bridge17, resource: /sources/skok-bridge-ae-2017.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: tunmed, resource: /sources/tunguz-median-attainment-2021.md }
  - { id: rimpact, resource: /sources/revops-impact-capacity-planning-2025.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: measures, to: /connective/gtm-planning-quotas.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
  - { rel: input_to, to: /metrics/capacity-coverage.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "with HR, which owns the leaver records" }
---

# Seller attrition rate

## Definition

Sellers in a role who left during the year, divided by the average number in that role. Promotions
out of the role also remove capacity, and some surveys count them while others don't.[^bridgesdr][^bridge17]

## Formula

- Leavers from the role in the last 12 months ÷ average headcount in the role over those months.
- Report voluntary, involuntary and promotions out of the role separately, as the SDR survey does.[^bridgesdr]

## When and how it is measured

Quarterly, on a rolling 12 months, by role. Feed it into the capacity plan as an explicit rate.[^kcap][^rre]
Attrition is one of the named inputs to a capacity plan, with recruiting time.[^rimpact]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| SDRs | 40% median annual attrition; middle half of companies 21–57%; average tenure 1.9 years | 2025 (data for 2024); 351 companies | Bridge Group[^bridgesdr] | survey |
| SDRs, split | 13 points involuntary, 11 voluntary, 16 promotions | same | Bridge Group[^bridgesdr] | survey |
| AEs | 30% a year, slightly over half involuntary; average tenure 2.4 years, longer with bigger contracts | 2017; 384 respondents | Bridge Group via For Entrepreneurs[^bridge17] | survey |
| AEs and sales managers | about 20–25% a year | 2021 | Tunguz[^tunmed] | practitioner |
| Sellers in CRM data | rep turnover rose from 22% to 36% | 2024; 4.2M opportunities | Ebsta and Pavilion[^ebsta24] | vendor dataset |
| One startup's reps | stayed 1.5–2 years on average | 2026 | operator interview[^operator] | operator |

No current AE-only attrition survey was read; the 2026 AE report doesn't give one. The figures range
from 20–25% (practitioner) to 36% (vendor), with different populations.[^tunmed][^ebsta24]

## What good looks like

- Attrition is an explicit annual rate per role in the capacity plan, not hidden in a lower productivity assumption.[^rre][^kcap]
- Voluntary, involuntary and promotion leavers are reported separately.[^bridgesdr][^bridge17]
- Each quarter, bookings are compared with start-of-quarter capacity, so a shortfall from empty seats is told apart from low productivity.[^rre][^kcap]
- The rate is compared with a current figure for the role, such as the 40% SDR median.[^bridgesdr]
- **By company type:** SDR roles turn over fastest (tenure 1.9 years); AE tenure rises with contract size.[^bridgesdr][^bridge17]

## Pitfalls

- Lowering the productivity assumption instead of modelling attrition hides the cost of turnover.[^rre]
- In our reasoning, leavers are rarely fully ramped, so each one costs more capacity than one head.[^unsourced]
- Comparing a rate that includes promotions with one that doesn't.[^bridgesdr][^bridge17]

[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^kcap]: Kellogg, "How to make and use a proper sales bookings productivity and quota capacity model", Kellblog, 2020-02-15.
[^rre]: Kellogg, "The use of ramped rep equivalents (RREs) in sales analytics and modeling", Kellblog, 2018-07-17.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^bridge17]: The Bridge Group, "2017 SaaS AE metrics report", as published on For Entrepreneurs, 2017.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024" (4.2 million opportunities; vendor), 2024-02.
[^tunmed]: Tunguz, "Sales planning using median, not mean", 2021-02-01 (investor).
[^rimpact]: RevOps Impact, "Sales capacity planning", 2025-07-06 (practitioner).
[^operator]: Operator interviews, 2026-12-11, generalised.
