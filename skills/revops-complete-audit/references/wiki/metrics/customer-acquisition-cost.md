---
type: Metric
title: "Customer acquisition cost (CAC)"
description: "Sales and marketing cost to win one new customer, or one dollar of new ARR (CAC ratio)."
status: stable
tags: [sales, marketing, efficiency, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.customer_acquisition_cost
x-revops-synonyms: ["CAC", "blended CAC"]
x-revops-hint: "Full sales and marketing cost including people, lagged for the sales cycle, divided by new customers in the period; say whether it is blended (all channels) or paid CAC."
x-revops-spec: { kind: amount, unit: currency, aggregation: ratio_of_sums, window: period, cohort: closed_in_period, grain: account, splits: [segment, channel], direction: lower_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: a16z16, resource: /sources/a16z-16-metrics-2015.md }
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: skok, resource: /sources/skok-saas-metrics-2.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: bmk, resource: /sources/benchmarkit-2025-site.md }
  - { id: sacksb, resource: /sources/sacks-board-meeting-2021.md }
  - { id: bmkr, resource: /sources/benchmarkit-2025.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: input_to, to: /metrics/cac-payback-period.md }
  - { rel: input_to, to: /metrics/ltv-to-cac-ratio.md }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# Customer acquisition cost (CAC)

## Definition

The sales and marketing cost of acquiring new customers, stated per customer or per dollar of new ARR.[^a16z16][^kboard] It should be the full cost, including people, not only program spend.[^a16z16][^skok]

## Formula

- **Blended CAC:** total acquisition cost ÷ all new customers in the period, from every channel.[^unsourced]
- **Paid CAC:** total acquisition cost ÷ new customers acquired through paid marketing. Investors weigh paid CAC more because it shows whether paid acquisition can scale profitably.[^unsourced]
- **Lagged CAC:** sales and marketing expense in the prior period ÷ new customers this period; lengthen the lag for long sales cycles.[^sacksm]
- **CAC ratio:** sales and marketing cost per $1 of new ARR.[^kboard] One survey splits a "new CAC ratio" (new-customer ARR only) from a "blended CAC ratio" (new plus expansion ARR); note this "blended" differs from the per-customer one above.[^bmk]
- **Window:** a month or a quarter, with spend lagged for the sales cycle.[^sacksm]
- **Expansion CAC ratio:** S&M spent on expansion per $1 of expansion ARR; fewer than half of companies that use a CAC ratio calculate it.[^bmkr]

## When and how it is measured

Quarterly on the board deck, often as the CAC ratio on the operating-metrics slide.[^kboard][^sacksb] Compute it by segment and channel as well as overall.[^skok]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| private B2B SaaS | Median $2.00 of S&M per $1.00 of new-customer ARR; bottom quartile $2.82 | 2025 | Benchmarkit[^bmk] | survey |
| private B2B SaaS | Expansion CAC ratio median $1.00 | 2025 report | Benchmarkit[^bmkr] | survey |
| same | New CAC ratio up 14% in a year while blended CAC ratio fell 10% as expansion grew | 2025 | Benchmarkit[^bmk] | survey |
| what one investor wants at Series A | New ACV should exceed CAC | 2021 | Craft Ventures[^sacksm] | practitioner |
| private B2B SaaS | S&M 47% of revenue for VC-backed, 33% for PE-backed | 2025 | Benchmarkit[^bmk] | survey |

## What good looks like

- Blended and paid CAC are both reported, with the definition stated.[^a16z16]
- Costs are fully loaded: salaries, commissions, tools and programs.[^skok][^a16z16]
- CAC is cut by segment and channel; one company found 1.5x LTV:CAC selling direct against 5x through resellers and moved reps.[^skok]
- **By company type:** Product-led companies acquire many customers organically, so blended CAC flatters paid channels; report paid separately.[^a16z16] Sales-led enterprise companies have higher CAC ratios because CAC rises with contract value.[^bmk] Scaled companies get cheaper blended ratios as expansion grows.[^bmk]

## Pitfalls

- **Blended CAC hides losing paid channels.**[^a16z16]
- **Leaving out headcount** to make CAC look low.[^skok]
- **Misclassified costs:** a high burn multiple with a low CAC can mean S&M costs sit elsewhere in the P&L.[^sacksm]
- **No lag:** dividing this quarter's spend by this quarter's customers ignores the sales cycle.[^sacksm]

[^a16z16]: a16z, "16 Startup Metrics", 2015-08-21.
[^kboard]: Kellogg, "The First Three Slides of a SaaS Board Deck", 2020-05-10.
[^skok]: Skok, "SaaS Metrics 2.0", For Entrepreneurs, 2013, updated.
[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.
[^bmk]: Benchmarkit, 2025 B2B SaaS benchmarks web report (2024 data), 2025.
[^sacksb]: Sacks, "The SaaS Board Meeting", 2021-03-04.
[^bmkr]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks" (full report), 2025.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
