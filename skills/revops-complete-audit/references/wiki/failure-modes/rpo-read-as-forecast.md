---
type: Failure Mode
title: "RPO read as a revenue forecast"
description: "Contracted revenue not yet recognised (RPO and cRPO) is used as the revenue forecast, although it leaves out pay-as-you-go and arrears-billed usage and depends on when customers consume."
status: stable
tags: [finance, forecasting, usage-based]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snowq, resource: /sources/snowflake-10q-q3-fy27.md }
  - { id: snowcall, resource: /sources/snowflake-q1-fy2026-call.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: salesforce, resource: /sources/salesforce-10k-fy2026.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: ifrs15, resource: /sources/ifrs15-standard-page.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/finance-revenue-recognition.md }
  - { rel: signalled_by, to: /metrics/forecast-accuracy.md }
  - { rel: fix_verified_by, to: /metrics/forecast-accuracy.md }
  - { rel: applies_to, to: /segments/usage-based.md }
  - { rel: applies_to, to: /segments/hybrid-pricing.md }
---

# RPO read as a revenue forecast

## What happens

A team plans next year's revenue from cRPO, the part of remaining performance obligations (contracted revenue not yet recognised) expected within 12 months. Revenue is recognised only as each obligation is satisfied,[^ifrs15] and for consumption businesses that depends on when customers use the product. RPO leaves out pay-as-you-go, on-demand and arrears-billed usage, and the 12-month share is itself an estimate from past consumption.[^snowflake][^cflt][^servicenow] Revenue then lands above or below plan for reasons the plan never modelled.[^revengine]

## Signal

- Next year's revenue plan is cRPO plus a growth factor, with no consumption model.[^unsourced]
- Forecast misses trace to on-demand or pay-as-you-go revenue, which RPO excludes.[^snowflake][^cflt]
- The 12-month share of RPO moves sharply between quarters; Snowflake's went from about 46% (Jan 2026) to about 55% (Oct 2026).[^snowflake][^snowq]
- [Forecast accuracy](../metrics/forecast-accuracy.md) on usage revenue is worse than on subscription revenue.[^unsourced]

## How to check

Ask FIN-Q05 and FIN-Q06. List what the company's RPO excludes, compare last year's cRPO with revenue actually recognised in the next 12 months, and split the gap into excluded revenue, timing and churn.[^servicenow]

## Fix

- Forecast revenue in streams: committed minimums, expected consumption from customers with six months or more of history, and variable consumption, as ranges.[^revengine]
- Show RPO as the committed floor next to the consumption forecast, with its exclusions stated, as ServiceNow, Snowflake and Confluent do.[^servicenow][^snowflake][^cflt]
- Base the consumption forecast on observed customer behaviour and revise it each quarter.[^snowcall]
- Owner: finance, with RevOps supplying usage and pipeline data.[^unsourced]
- Common snag: some companies give no cRPO split at all; Datadog says only that substantially all RPO is recognised within 24 months.[^datadog]

## How to verify the fix

Forecast accuracy on the usage stream improves over several quarters and is reported apart from subscription and bookings accuracy.[^revengine][^unsourced]

## What good looks like

- RPO and cRPO are always shown with what they exclude.[^servicenow][^cflt]
- The revenue forecast uses RPO as a floor and models consumption separately.[^snowflake][^revengine]
- Changes in the 12-month share are explained when they happen, as Snowflake explains its estimate.[^snowq]
- **By company type:** seat subscriptions billed annually report cRPO as a growth measure, as Salesforce does with currency effects;[^salesforce] [usage-based](../segments/usage-based.md) and [hybrid pricing](../segments/hybrid-pricing.md) companies can't lean on it.[^snowflake][^cflt]

## Varies by segment

Applies to [usage-based](../segments/usage-based.md) and [hybrid pricing](../segments/hybrid-pricing.md) companies, and to any company that bills in arrears, since ServiceNow excludes arrears-billed contracts from RPO.[^servicenow][^snowflake] Fixed-fee seat subscriptions billed in advance are less exposed.[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^snowq]: Snowflake, 10-Q for the quarter ended 2026-10-31, filed 2026-12-04.
[^snowcall]: Snowflake, first-quarter fiscal 2026 earnings call, corrected transcript, 2025-05-21.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^datadog]: Datadog, 10-K for the year ended 2025-12-31.
[^salesforce]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^ifrs15]: IFRS Foundation, "IFRS 15 Revenue from Contracts with Customers", issued 2014-05 (standard).
