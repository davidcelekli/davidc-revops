---
type: Case Study
title: "Public case: Datadog's land-and-expand model"
description: "How Datadog splits selling into self-service, inside sales, enterprise and customer success, and how its filings show revenue concentrating in large, multi-product customers."
status: stable
tags: [case, public, usage-based, plg, expansion]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: ddogs1, resource: /sources/datadog-s1-2019.md }
  - { id: ddog10k, resource: /sources/datadog-10k-2025.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/renewals-expansion.md }
  - { rel: illustrates, to: /connective/icp-segmentation-territories.md }
  - { rel: illustrates, to: /connective/revenue-forecasting.md }
  - { rel: illustrates, to: /failure-modes/self-serve-and-sales-split.md }
  - { rel: illustrates, to: /failure-modes/unclear-expansion-ownership.md }
  - { rel: illustrates, to: /metrics/net-revenue-retention.md }
  - { rel: illustrates, to: /metrics/product-adoption-depth.md }
---

# Public case: Datadog's land-and-expand model

This is a public case. Every fact comes from Datadog's own filings.

## Situation

At its 2019 listing, Datadog described a go-to-market in three tiers: self-service, a high-velocity inside sales team, and an enterprise sales force. Sales was split into enterprise, inside sales for new customers, customer success (renewals, upsell and cross-sell) and partners.[^ddogs1] The cost of its free tier and trials sits in sales and marketing expense.[^ddogs1]

Customers can expand on a self-service basis, and the company offers free trials and a free tier.[^ddog10k]

## What was wrong

The filings don't describe a failure. They name the risks the model carries:

- Revenue from drawdown contracts is uncertain in timing.[^ddog10k]
- More sales through cloud marketplaces could reduce direct customer relationships and margins.[^ddog10k]
- In the third quarter of 2026 the company reported reduced usage from its largest customer.[^ddog10q]

## What changed

The filings show how the model is set up rather than a single change:

- **Ownership by motion:** new customers go to inside or enterprise sales; customer success owns renewals, upsell and cross-sell.[^ddogs1]
- **Contracts:** three forms: committed usage spread evenly by month; committed usage recognised as used; and monthly usage-based subscriptions. Annual or multi-year commitments are usually billed in advance, and usage above the commitment is billed monthly in arrears.[^ddog10k]
- **Tracking large customers:** Datadog reports customers above $100,000 of annual run-rate revenue as a key measure.[^ddogs1]

## Results

- Customers above $100,000 of run-rate revenue made up about 48% of run-rate revenue at the end of 2016 and about 72% (about 590 customers) by mid-2019.[^ddogs1]
- By the end of 2025, 4,310 customers above $100,000 of ARR made up 90% of ARR, and 603 customers were above $1 million.[^ddog10k]
- Trailing 12-month net revenue retention was about 120% at the end of 2025, which the company attributed to more usage growth from existing customers.[^ddog10k] It was in the low 120s by the third quarter of 2026.[^ddog10q]
- In the third quarter of 2026, 86% of customers used two or more products, 61% four or more and 41% six or more. About 70% of the revenue increase came from existing customers.[^ddog10q]

## Lessons

- Land small, then expand: the filings show revenue concentrating in large customers year after year.[^ddogs1][^ddog10k]
- Give expansion a clear owner. Datadog names customer success for renewals, upsell and cross-sell.[^ddogs1] See [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md).
- Track product breadth as well as revenue. See [Product adoption depth](../metrics/product-adoption-depth.md).[^ddog10q]
- Watch concentration: one large customer reducing usage moves the numbers.[^ddog10q]
- Templates to reuse: [Customer health score spec](../templates/customer-health-score-spec.md) and [Lead and account routing rules spec](../templates/lead-account-routing-spec.md).

[^ddogs1]: Datadog, Form S-1, 2019.
[^ddog10k]: Datadog, Form 10-K, year ended 31 December 2025.
[^ddog10q]: Datadog, Form 10-Q, quarter ended 30 September 2026.
