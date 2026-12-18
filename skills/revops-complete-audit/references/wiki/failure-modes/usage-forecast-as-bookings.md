---
type: Failure Mode
title: "Usage revenue forecast like bookings"
description: "A usage-priced business forecasts revenue from signed deals and pipeline alone, so consumption shortfalls and overages surprise it."
status: stable
tags: [forecasting, usage-based]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snowcall, resource: /sources/snowflake-q1-fy2026-call.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: mdb10q, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: a16zpod, resource: /sources/a16z-usage-predictable-revenue.md }
  - { id: sfsos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /connective/revenue-forecasting.md }
  - { rel: occurs_in, to: /areas/finance-revenue-recognition.md }
  - { rel: signalled_by, to: /metrics/forecast-accuracy.md }
  - { rel: fix_verified_by, to: /metrics/forecast-accuracy.md }
  - { rel: applies_to, to: /segments/usage-based.md }
  - { rel: applies_to, to: /segments/hybrid-pricing.md }
---

# Usage revenue forecast like bookings

## What happens

In usage-priced businesses revenue is recognised as customers consume, and customers control the timing and can use more than they committed. A signed commitment isn't this quarter's revenue.[^snowflake] Companies in this model say their visibility of timing is limited.[^mongodb] A forecast that treats commitments as revenue, or leaves out consumption by existing customers, misses in both directions.[^revengine] In a 2026 vendor survey, 40% of sellers with usage pricing struggled to forecast revenue.[^sfsos]

## Signal

- One forecast number, built from opportunities, with no consumption model.[^revengine]
- Large gaps between committed and consumed amounts at renewal.[^snowflake]
- No stated look-back window for turning recent usage into a run rate.[^mdb10q][^cflt]

## How to check

Ask FCS-Q07. Split last year's revenue into committed, expected consumption from existing customers, and new or variable consumption, and see which part the forecast missed.[^revengine]

## Fix

- Forecast three streams: committed minimums; expected consumption from customers with enough history (for example six months); and variable consumption from new customers and overages, as a range.[^revengine]
- Base the consumption forecast on observed customer behaviour and revise it each quarter, as Snowflake says it does.[^snowcall]
- State the run-rate window and keep it fixed: MongoDB annualises 90 days of usage for direct customers and 30 days for self-serve; Confluent annualises the last three months.[^mdb10q][^cflt]
- Use pipeline coverage only for new committed business.[^revengine]
- Owner: finance with RevOps and customer success. Where revenue isn't locked at signature, some companies have RevOps report into finance: more often than elsewhere, but not most of them (a 2026 survey of 150+ B2B software leaders, run by an investor in its own network).[^iconiqorg]
- Common snag: there is no settled method yet; expect to iterate.[^a16zpod]

## How to verify the fix

Error on the consumption stream shrinks over several quarters and is reported apart from bookings error.[^revengine][^unsourced]

## What good looks like

- Revenue is forecast in three streams, each as a range, and pipeline is used only for new committed business.[^revengine]
- The consumption forecast is revised each quarter from observed behaviour.[^snowcall]
- One operator had CSMs call consumption every two weeks from health and client contact, then the head of CS and RevOps adjusted it with usage data.[^operator]

## Varies by segment

Applies to [usage-based](../segments/usage-based.md) and [hybrid pricing](../segments/hybrid-pricing.md); hybrid companies forecast the fixed part like bookings and the overage like usage.[^revengine] Seat subscriptions with fixed fees don't have this problem.[^unsourced]

[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^snowcall]: Snowflake, first-quarter fiscal 2026 earnings call, corrected transcript, 2025-05-21.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^mdb10q]: MongoDB, 10-Q for the quarter ended 2026-10-31.
[^cflt]: Confluent, 10-K for fiscal 2025, filed 2026-02-11.
[^a16zpod]: Andreessen Horowitz podcast, "Predictable revenue and usage-based pricing", 2024-06-10.
[^sfsos]: Salesforce, "State of Sales", 7th edition, 2026 (vendor survey).
[^iconiqorg]: ICONIQ, "Building the modern GTM org", survey of 150+ GTM leaders, 2026 (investor).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
