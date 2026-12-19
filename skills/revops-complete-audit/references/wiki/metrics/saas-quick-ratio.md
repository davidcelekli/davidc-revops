---
type: Metric
title: "SaaS quick ratio"
description: "Recurring revenue gained (new plus expansion) divided by recurring revenue lost (churn plus contraction) in a period."
status: stable
tags: [growth, retention, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.saas_quick_ratio
x-revops-synonyms: ["quick ratio"]
x-revops-hint: "(New MRR + expansion MRR) / (churned MRR + contraction MRR) in the same month, from the MRR walk lines; not the accounting quick ratio."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: ratio_of_sums, window: month, cohort: none, grain: company, excludes: [one_off_revenue], direction: higher_better }
sources:
  - { id: tunguzqr, resource: /sources/tunguz-quick-ratio-2015.md }
  - { id: chartmogul, resource: /sources/chartmogul-quick-ratio.md }
  - { id: stripe, resource: /sources/stripe-billing-analytics.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
  - { rel: leading_indicator_of, to: /metrics/net-revenue-retention.md, note: "reacts within a month; NRR moves over a year (vendor claim)" }
---

# SaaS quick ratio

## Definition

How many dollars of recurring revenue a company adds for each dollar it loses in the same period.[^tunguzqr] Mamoon Hamid created it.[^tunguzqr] It is not the accounting quick ratio.[^chartmogul]

## Formula

- **Quick ratio = (new MRR + expansion MRR) ÷ (churned MRR + contraction MRR).**[^tunguzqr][^chartmogul]
- **Window:** usually monthly.[^chartmogul]
- **Inputs:** the lines of the MRR walk or [ARR bridge](arr-bridge.md), which billing tools build as standard.[^stripe]
- **Excluded:** whatever MRR excludes; one billing tool leaves out taxes, free plans and metered usage.[^stripe]

## When and how it is measured

Monthly from billing data. A vendor says it reacts to a churn spike within a month, faster than trailing-12-month [net revenue retention](net-revenue-retention.md); that is a vendor claim.[^chartmogul]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| rule of thumb credited to Hamid | 4 or more is the common healthy target | 2015; 2026 | Tunguz[^tunguzqr]; ChartMogul[^chartmogul] | practitioner, vendor |
| worked example | A ratio of 4 at 15% monthly growth still allows 5% monthly churn (46% a year) | 2015 | Tunguz[^tunguzqr] | practitioner |

## What good looks like

- It is read together with the churn rate behind it.[^tunguzqr]
- It is tracked monthly as an early warning beside trailing-12-month NRR.[^chartmogul]
- **By company type:** Early-stage companies growing fast can show a high ratio with heavy churn, so it suits them least alone.[^tunguzqr] Mid-market companies with low churn show much higher ratios (Tunguz computed 8.7 to 34.3 at 7–15% annual churn).[^tunguzqr]

## Pitfalls

- **Growth hides churn:** a ratio of 4 is compatible with losing almost half of revenue a year.[^tunguzqr]

[^tunguzqr]: Tunguz, "What is the Optimal Quick Ratio for Your SaaS Startup?", 2015-11-03.
[^chartmogul]: ChartMogul, "SaaS Quick Ratio" (vendor), updated 2026-09-08.
[^stripe]: Stripe Docs, "Billing analytics", undated (vendor documentation).
