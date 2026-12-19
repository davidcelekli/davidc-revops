---
type: Metric
title: "LTV to CAC ratio"
description: "Customer lifetime value divided by customer acquisition cost."
status: stable
tags: [efficiency, finance]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.ltv_to_cac_ratio
x-revops-synonyms: ["LTV:CAC", "LTV/CAC"]
x-revops-hint: "LTV / CAC for the same customer group, segment and period; LTV over lifetime or a fixed 12- or 24-month horizon, and state whether LTV is gross profit, contribution or net profit."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: formula, window: stated, cohort: none, grain: company, excludes: [unattributed_customers], splits: [segment, channel], inputs: [customer-lifetime-value, customer-acquisition-cost], direction: higher_better }
sources:
  - { id: skok, resource: /sources/skok-saas-metrics-2.md }
  - { id: a16z16, resource: /sources/a16z-16-metrics-2015.md }
  - { id: cohen, resource: /sources/asmartbear-ltv-2013.md }
  - { id: tunguzltv, resource: /sources/tunguz-ltv-cac-2017.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# LTV to CAC ratio

## Definition

How many dollars of lifetime value a customer returns per dollar spent to acquire it.[^skok] David Skok popularised it with the guideline that it should be above 3.[^skok]

## Formula

- **LTV:CAC = [customer lifetime value](customer-lifetime-value.md) ÷ [customer acquisition cost](customer-acquisition-cost.md).**[^skok]
- Use the same customer group, segment and period for both.[^skok]
- **Window:** LTV over the customers' lifetime, or a fixed 12- or 24-month horizon for young companies.[^a16z16]
- **Excluded:** customers not acquired by the spend in CAC, such as organic ones when using paid CAC.[^a16z16]
- State whether LTV is gross profit, contribution or net profit.[^a16z16][^cohen]

## When and how it is measured

Quarterly, by segment and channel.[^skok] Several investors prefer payback for early-stage companies.[^tunguzltv][^cohen]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| SaaS guideline | Above 3; best SaaS 3 up to 7 or 8 | 2013 | Skok[^skok] | practitioner |
| one company (HubSpot) | 1.5 selling direct vs 5 through resellers, very small businesses | 2013 | Skok[^skok] | practitioner |
| what one investor wants at Series A | LTV at least 3x CAC over time | 2021 | Craft Ventures[^sacksm] | practitioner |

## What good looks like

- It is used to compare segments and channels, not as a single company score.[^skok]
- It is shown with [CAC payback period](cac-payback-period.md).[^skok][^tunguzltv]
- **By company type:** Early-stage companies use payback instead, because lifetime can't be measured yet.[^tunguzltv] Scaled companies with long cohort histories can use it for allocation between segments.[^skok]

## Pitfalls

- **Untrustworthy input:** if LTV can't be trusted, neither can a 3:1 rule.[^cohen]
- **Spend trigger:** using "above 3x means spend more" early on is risky.[^tunguzltv]
- **Spin:** excluding bad customers or headcount costs.[^skok]

[^skok]: Skok, "SaaS Metrics 2.0", For Entrepreneurs, 2013, updated.
[^a16z16]: a16z, "16 Startup Metrics", 2015-08-21.
[^cohen]: Cohen, "Why I don't like the LTV metric", 2013-10-07.
[^tunguzltv]: Tunguz, "The False Confidence of the LTV/CAC Ratio", 2017-11-09.
[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.

