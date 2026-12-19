---
type: Metric
title: "Commitment burn rate"
description: "How fast a customer is using up a prepaid credit balance or dollar commitment, against how much of the term has passed, with the projected date it runs out."
status: stable
tags: [renewals, usage-based, expansion]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
x-revops-id: revops.renewal-expansion.commitment_burn_rate
x-revops-synonyms: ["burn ratio"]
x-revops-hint: "Share of the commitment consumed divided by share of the term elapsed, against the current year's grant on multi-year deals granted yearly; leave out overage billed on demand and free credits."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: latest, window: point_in_time, cohort: active_at_date, grain: contract, excludes: [usage_above_commitment, free_or_promotional], direction: band }
sources:
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snowcall, resource: /sources/snowflake-q1-fy2026-call.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: posthogcontracts, resource: /sources/posthog-managing-contracts.md }
  - { id: poyar, resource: /sources/poyar-usage-comp-2021.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: degnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: snow10q, resource: /sources/snowflake-10q-q3-fy27.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "the account owner reviews it; RevOps or finance builds the usage join" }
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: applies_to, to: /segments/usage-based.md }
  - { rel: applies_to, to: /segments/hybrid-pricing.md }
  - { rel: leading_indicator_of, to: /metrics/net-revenue-retention.md, note: "fast burn-down precedes early, larger renewals (operator view)" }
---

# Commitment burn rate

## Definition

For a customer with prepaid credits or a dollar commitment, the share of the commitment consumed so far compared with the share of the term that has passed. Above 1, the customer will run out before the term ends; below 1, they will reach term end with commitment unused. This definition and the formulas below are the wiki's own; no source read defines the metric.[^unsourced] It applies to capacity contracts, where customers commit to an amount of consumption, control when they use it, and may use more than they committed.[^snowflake]

## Formula

- **Burn ratio:** (consumed to date ÷ committed amount) ÷ (days elapsed ÷ days in term).
- **Projected run-out date:** today + (committed amount − consumed to date) ÷ average daily consumption over the last 30–90 days. The window matters: MongoDB annualises 90 days of usage for direct customers and 30 days for self-serve.[^mongodb]
- **Window and exclusions:** recalculated at least monthly; leave out overage already billed on demand and free credits unless the contract counts them.[^unsourced]
- **Annual grants:** where credit is granted a year at a time on a multi-year deal, measure against the current year's grant. One product-led company grants multi-year credit for the full term only if paid upfront, otherwise 12 months at a time.[^posthogcontracts]

## When and how it is measured

From metered usage, joined to the contract's commitment and term in the CRM or billing system, and reviewed by the account owner. It feeds the committed and expected-consumption streams of a usage forecast.[^revengine]

## Benchmarks

No benchmark was found in the sources read. The nearest evidence:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Operator's usage-priced companies | faster burn, overage and higher consumption made an early renewal with a bigger commitment more likely | 2026; three companies, anonymised | operator[^operator] | operator |
| One consumption-priced public company | consumption usually accelerates over the term and often exceeds the commitment; weighted-average remaining contract life 2.4 years (October 2026) | fiscal 2026 and Q3 fiscal 2027 filings | Snowflake[^snowflake][^snow10q] | filing |

## What good looks like

- Every usage-priced contract has its commitment, term and credit grants in a system that can be joined to metered usage.[^revengine]
- The burn ratio and projected run-out date sit on the renewal record.[^operator]
- A ratio well above 1 opens an early-renewal or expansion conversation before the customer runs out; one public company noted large customers buying capacity as they consumed it.[^snowcall][^operator]
- Rollover terms for unused commitment are modelled before contracts and pay plans ship: at early Snowflake, rollover on a one-dollar renewal made renewal quotas unreachable.[^degnan]
- **By company type:** capacity and prepaid-credit contracts need it most.[^snowflake] Pay-as-you-go products, charged after use, have no commitment to burn; watch consumption trend instead.[^posthogcontracts]

## Pitfalls

- **Overselling.** Paying sellers on bookings can push commitments above expected use, which shows up later as low burn and a smaller renewal.[^poyar]
- **Customers control timing.** Consumption can slow without warning; public usage-priced companies say their visibility of timing is limited.[^mongodb]
- **Short windows.** A 30-day window swings more than a 90-day one on the same usage.[^mongodb]
- **Rollover hides shortfall.** Unused capacity carried into a renewal makes the next term's burn look better than real demand.[^snowflake][^unsourced]

[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^snow10q]: Snowflake, 10-Q for the quarter ended 2026-10-31, filed 2026-12-04.
[^snowcall]: Snowflake, first-quarter fiscal 2026 earnings call, 2025-05-21.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^posthogcontracts]: PostHog Handbook, "Managing contracts", undated.
[^poyar]: Poyar, "How to overcome the challenges of switching to usage-based pricing", TechCrunch, 2021-02-23.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^degnan]: First Round Review, Chris Degnan on scaling Snowflake's sales, 2026-02-26.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
