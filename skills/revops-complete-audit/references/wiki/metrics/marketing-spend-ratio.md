---
type: Metric
title: "Marketing spend ratio"
description: "Marketing spend, and sales and marketing spend together, as a share of revenue or ARR."
status: stable
tags: [marketing, planning, efficiency]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.marketing-demand.marketing_spend_ratio
x-revops-synonyms: []
x-revops-hint: "Trailing 12 months of marketing expense / revenue (or ARR) for the same months; report the sales-and-marketing ratio too, and say which, and whether stock-based compensation is included."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: trailing_12m, cohort: none, grain: company, direction: context }
sources:
  - { id: gartner, resource: /sources/gartner-cmo-spend-2025-martech.md }
  - { id: saascap, resource: /sources/saas-capital-spending-2026.md }
  - { id: bvp, resource: /sources/bvp-scaling-to-100m.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: atlassian, resource: /sources/atlassian-10k-fy2026.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: figma, resource: /sources/figma-s1-2025.md }
  - { id: poyar25, resource: /sources/poyar-saas-benchmarks-2025.md }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: input_to, to: /metrics/cac-payback-period.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md }
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "tracks marketing spend; finance owns the S&M line" }
---

# Marketing spend ratio

## Definition

Marketing spend in a period divided by revenue (or ARR) for the same period. Public filings usually report sales and marketing (S&M) together, so report both ratios and say which.[^hubspot]

## Formula

- Numerator: marketing operating expense (people, programmes, paid media, tools, agencies), including stock-based compensation unless stated otherwise.
- Denominator: revenue for the same period, or ARR for private SaaS benchmarks that use it.[^saascap]
- Window: a trailing twelve months, to smooth event and campaign timing.
- Excluded: nothing by default; say whether stock-based compensation is included, because it can move the ratio by many points.[^figma]

## When and how it is measured

Quarterly in the board pack and annually in planning, next to CAC payback and growth, so the spend can be judged on what it buys; payback and net revenue retention were the strongest predictors of profitable growth in one 2025 survey.[^poyar25]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Large enterprises, all industries | Marketing 7.7% of revenue, flat; paid media 30.6% of the budget (2.4% of revenue); 59% say the budget is too small | Feb–Mar 2025, 402 leaders, mostly $1B+ revenue | [^gartner] | survey (via a secondary report) |
| Private B2B SaaS, median | Marketing 8% of ARR; selling 15% of ARR (up from 13%) | Mar 2026, 1,000+ companies | [^saascap] | survey |
| Private B2B SaaS, $3–5M ARR | Marketing 8%; selling 12% | same | [^saascap] | survey |
| Equity-backed vs bootstrapped private SaaS | 100% more on marketing, 70% more on sales; median growth 25% vs 20% | same | [^saascap] | survey |
| Bessemer portfolio, $100M+ ARR | S&M about 50% of revenue; about 55% at IPO | 2021 | [^bvp] | practitioner (investor) |
| Atlassian | S&M 24% of revenue ($1.54B of $6.57B; 22% prior year) | FY2026 | [^atlassian] | filing |
| Datadog | S&M 28% of revenue (28% in 2024, 29% in 2023) | 2025 | [^datadog] | filing |
| HubSpot | S&M 44% of revenue (46%, 49% in the two prior years) | 2025 | [^hubspot] | filing |
| Figma | S&M $472.1M on $749.0M revenue in 2024, inflated by $206.5M more stock compensation; Q1 2025 about 30% (derived) | 2025 S-1 | [^figma] | filing |

The populations differ: Gartner covers large cross-industry enterprises, SaaS Capital private software companies on ARR, and the filings report S&M combined on revenue.

## What good looks like

- The ratio is compared with a benchmark for the same stage, funding and model, with its date; for private B2B SaaS the 2026 median is 8% of ARR on marketing.[^saascap]
- Marketing and S&M ratios are both reported, and stock-based compensation is stated.[^figma]
- The ratio falls as the company scales, as HubSpot's S&M did from 49% to 44% of revenue over two years.[^hubspot]
- Spend changes are read with CAC payback and retention, not alone.[^poyar25]
- **By company type:** product-led hybrids run S&M near a quarter of revenue (Atlassian 24%, Datadog 28%);[^atlassian][^datadog] freemium-plus-sales platforms higher (HubSpot 44%);[^hubspot] venture-backed private companies spend about twice what bootstrapped ones do on marketing.[^saascap]

## Pitfalls

- Comparing a software company with a cross-industry enterprise figure: the Gartner sample is mostly companies over $1B revenue.[^gartner]
- One-off stock compensation can distort a year, as in Figma's 2024 S&M.[^figma]
- A low ratio isn't good if growth stalls: equity-backed companies spend far more for a few more points of growth, so read the ratio with growth.[^saascap]

[^gartner]: MarTech, report on Gartner's 2025 CMO Spend Survey, 2025-05 (survey; read through a secondary report).
[^saascap]: SaaS Capital, "2026 Spending Benchmarks for Private B2B SaaS Companies", 2026-06-10 (survey).
[^bvp]: Bessemer Venture Partners, "Scaling to $100 million", 2021-09-21.
[^hubspot]: HubSpot, Form 10-K for fiscal 2025, filed 2026-02-11.
[^atlassian]: Atlassian, Form 10-K for fiscal 2026, filed 2026-08-14.
[^datadog]: Datadog, Form 10-K for the year ended 2025-12-31.
[^figma]: Figma, Form S-1, 2025.
[^poyar25]: Poyar, "The 2025 SaaS Benchmarks report: five key takeaways", 2025-11-12 (survey).
