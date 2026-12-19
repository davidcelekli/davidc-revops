---
type: Metric
title: "Remaining performance obligations (RPO and cRPO)"
description: "Contracted revenue not yet recognised; cRPO is the part expected within 12 months."
status: stable
tags: [finance, board, public-company]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.contract-to-cash.remaining_performance_obligations
x-revops-synonyms: ["RPO", "cRPO", "contracted backlog"]
x-revops-hint: "Deferred revenue plus unbilled non-cancellable contract value at a date; cRPO is the part due as revenue in the next 12 months."
x-revops-spec: { kind: amount, unit: currency, aggregation: sum, window: point_in_time, cohort: active_at_date, grain: contract, excludes: [cancellable_amounts, billed_in_arrears], direction: context }
sources:
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: crm, resource: /sources/salesforce-10k-fy2026.md }
  - { id: fortune, resource: /sources/fortune-arr-creative-accounting-2025.md }
  - { id: now, resource: /sources/servicenow-10k-fy2025.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# Remaining performance obligations (RPO and cRPO)

## Definition

Remaining performance obligations (RPO) are contracted future revenue not yet recognised: deferred revenue plus non-cancellable contracted amounts that will be invoiced later.[^snowflake] Current RPO (cRPO) is the part expected to be recognised in the next 12 months.[^crm] It excludes contracts billed in arrears at one filer.[^now]

## Formula

- **RPO:** deferred revenue + unbilled non-cancellable contract value, at a point in time.[^snowflake]
- **cRPO:** the portion of RPO expected as revenue in the next 12 months.[^crm]
- **Excluded:** cancellable amounts and, at one filer, contracts billed in arrears.[^snowflake][^now]

## When and how it is measured

At each quarter end, in the filing, with RPO and cRPO growth rates.[^crm][^now]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| one large seat-subscription company | cRPO $35.1B, up 16% year on year (3 points from currency) | 2026-01-31 | Salesforce 10-K[^crm] | filing |
| one consumption-priced company | RPO about $9.8B, about 46% expected within 12 months on historical consumption | 2026-01-31 | Snowflake 10-K[^snowflake] | filing |
| one enterprise subscription company, three-year terms | RPO $28.2B, 46% current; RPO up 27% and cRPO up 25% | 2025-12-31 | ServiceNow 10-K[^now] | filing |

These are single companies, not norms.

## What good looks like

- RPO and cRPO are shown with growth rates and with the currency effect called out.[^crm]
- The split between current and non-current is explained when contract length changes.[^crm]
- **By company type:** Consumption-priced companies estimate the 12-month share from past consumption, so it can be wrong if customers slow down.[^snowflake] Enterprise subscription companies that sign most new and expansion deals in the fourth quarter see RPO swing with that season.[^now] Private companies can show contracted-not-live ARR as its own line in the [ARR bridge](arr-bridge.md) instead.[^fortune]

## Pitfalls

- **Contract length moves RPO:** longer contracts inflate RPO without more annual revenue.[^crm]
- **Seasonality:** RPO growth can be highest in the fiscal fourth quarter.[^snowflake]
- **Consumption timing:** customers control when they consume, so revenue from RPO is less certain.[^snowflake]

[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^crm]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^fortune]: Garfinkle, "Founders are using creative accounting to boost lofty ARR", Fortune, 2025-09-28.
[^now]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
