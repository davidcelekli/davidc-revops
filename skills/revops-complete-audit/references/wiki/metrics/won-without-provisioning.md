---
type: Metric
title: "Won without provisioning"
description: "Share of closed-won deals past their provisioning service level that have no provisioning or delivery record."
status: stable
tags: [closed-won, provisioning]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.contract-to-cash.won_without_provisioning
x-revops-synonyms: ["unprovisioned won deals"]
x-revops-hint: "Over deals won in the last 90 days, count only those whose provisioning service level (from the later of won date and start date) has passed; leave out future starts, self-serve and reversed deals."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: stated, cohort: closed_in_period, grain: opportunity, excludes: [items_inside_window, self_serve, reversed_deals], direction: lower_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
x-revops-relations:
  - { rel: measures, to: /areas/closed-won-handoff.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "RevOps or sales operations owns the report; the delivery team clears it" }
---

# Won without provisioning

## Definition

Of deals marked closed won, the share with no record that the customer was provisioned or the product delivered, once the provisioning service level has passed. The operator watched this as one of a small set of handoff checks, alongside quotes with no opportunity and won deals with no quote.[^operator]

## Formula

This wiki's suggested definition:[^unsourced]

- Numerator: closed-won deals whose provisioning service level (from the later of the won date and the start date) has passed, with no matching provisioning or delivery record.
- Denominator: closed-won deals in the same window whose service level has passed.
- Window: deals won in the last 90 days, recalculated daily.
- Excluded: future start dates not yet reached; self-serve purchases the product provisions itself; deals reversed by the booking check.
- Report the list as well as the rate, because each deal on it needs action.

Where the customer committed to a site or milestone start date, also measure sites due in the window that met their documented go-live or acceptance criteria by their signed date divided by all sites due. Keep future starts and missing dates visible separately. Shipment, activation, validation, and customer acceptance may represent different events. A falling unprovisioned backlog can coexist with missed start dates.[^unsourced]

## When and how it is measured

Daily, by matching won opportunities to provisioning records in the product or delivery system on a shared account or contract ID. RevOps owns the report; the delivery team owns clearing it.[^operator]

## Benchmarks

No published benchmark was found, so the table (Cohort | Value | Date and sample | Source | Evidence type) has no rows yet. Research on revenue leakage names handoffs between systems that people bridge by hand as a cause, without a rate for this step.[^mgi]

## What good looks like

- The report runs daily and lists each unprovisioned deal with its owner.[^operator][^unsourced]
- **By company type:** usage and credit deals also check that metering is live, because usage revenue arrives only as customers consume.[^snowflake] Data products check that the first delivery happened, not only that an account exists.[^operator][^unsourced]

## Pitfalls

- With no shared ID between the CRM and the product, matching is guesswork; fix the ID first.[^unsourced]
- Future start dates inflate the rate unless excluded; deals never provisioned also drop out of [Time to provision](time-to-provision.md), so read the two together.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
