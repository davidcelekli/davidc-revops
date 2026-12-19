---
type: Metric
title: "Bookings, billings and revenue"
description: "Three different numbers: contract value signed, amounts invoiced, and revenue recognised as the service is delivered."
status: stable
tags: [finance, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.bookings_billings_revenue
x-revops-synonyms: []
x-revops-hint: "Three different numbers over the same period: bookings = contract value signed (say total or annual), billings = revenue + change in deferred revenue, revenue = recognised as delivered; LOIs and verbal deals are not bookings."
x-revops-spec: { kind: amount, unit: currency, aggregation: sum, window: period, cohort: none, grain: company, excludes: [unsigned_commitments], direction: context }
sources:
  - { id: a16z16, resource: /sources/a16z-16-metrics-2015.md }
  - { id: kbb, resource: /sources/kellblog-bookings-billings-2018.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: fortune, resource: /sources/fortune-arr-creative-accounting-2025.md }
  - { id: contrary, resource: /sources/contrary-cutting-edges-2026.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: okta, resource: /sources/okta-10k-fy2022.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
  - { rel: input_to, to: /metrics/remaining-performance-obligations.md, note: "deferred revenue is part of RPO" }
---

# Bookings, billings and revenue

## Definition

- **Bookings:** the value of contracts signed with customers in a period. Letters of intent and verbal agreements are not bookings.[^a16z16]
- **Billings:** what was invoiced in the period.[^kbb]
- **Revenue:** what is recognised under the accounting rules as the service is delivered; for subscriptions, spread over the term; for consumption contracts, as the customer consumes.[^kbb][^snowflake]

## Formula

- **Billings = revenue + change in deferred revenue** for the period.[^kbb] One filer also subtracts the change in unbilled receivables.[^okta]
- **Bookings:** contract value signed in the period; state whether it is total or annual value.[^a16z16]
- **Window:** the same period (month or quarter) for all three.[^kbb]
- **Excluded:** letters of intent and verbal agreements from bookings.[^a16z16]

## When and how it is measured

Finance reports all three monthly; public-company analysts use billings to infer sales from outside because few companies publish ARR.[^kbb] Board decks of private SaaS companies lead with ARR rather than billings.[^kboard][^kbb]

## Benchmarks

These are definitions, not ratios, so there is no benchmark. One worked example shows how billings timing distorts growth:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| one public company billing annually in advance | Billings grew 76%, or 60% without a change that billed customers earlier | fiscal 2022 | Okta 10-K[^okta] | filing |

## What good looks like

- The deck labels which of the three each chart shows.[^a16z16]
- New and renewal bookings are reported separately.[^kbb]
- Signed-not-live contracts are bookings, not ARR.[^fortune][^contrary]
- **By company type:** Annual-prepay subscription companies see billings swing with contract length; usage-priced companies recognise revenue as customers consume, so revenue can lag or exceed the commitment.[^kbb][^snowflake] Services-heavy companies keep services bookings out of ARR.[^sacksm]

## Pitfalls

- **Using bookings and revenue interchangeably.**[^a16z16]
- **Billings mixes new and renewal**, so a weak sales quarter and a strong renewals quarter look the same.[^kbb]
- **Billings depends on prepay length:** a three-year prepay looks like three one-year customers; orders can also be held back at quarter end.[^kbb]

[^a16z16]: a16z, "16 Startup Metrics", 2015-08-21.
[^kbb]: Kellogg, "Bookings vs. Billings in a SaaS Company", 2018-05-10.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^kboard]: Kellogg, "The First Three Slides of a SaaS Board Deck", 2020-05-10.
[^fortune]: Garfinkle, "Founders are using creative accounting to boost lofty ARR", Fortune, 2025-09-28.
[^contrary]: Contrary Research, "Cutting Edges 2026", trend 1, 2026-11.
[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.
[^okta]: Okta, 10-K for fiscal 2022, 2022.
