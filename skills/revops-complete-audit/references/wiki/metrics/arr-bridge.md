---
type: Metric
title: "ARR bridge"
description: "How annual recurring revenue moved from the start to the end of a period: new, expansion, contraction and churn."
status: stable
tags: [finance, board, retention]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.arr_bridge
x-revops-synonyms: ["ARR waterfall", "leaky bucket", "MRR bridge"]
x-revops-hint: "Classify each customer's change once: new (no ARR at start), expansion, contraction, churn (ARR to zero); the lines must add from starting to ending ARR, with one-off fees and not-yet-live bookings left out."
x-revops-spec: { kind: amount, unit: currency, aggregation: sum, window: period, cohort: none, grain: account, excludes: [one_off_revenue, bookings_amounts], splits: [product, region], direction: context }
sources:
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: a16z16, resource: /sources/a16z-16-metrics-2015.md }
  - { id: contrary, resource: /sources/contrary-cutting-edges-2026.md }
  - { id: sacksb, resource: /sources/sacks-board-meeting-2021.md }
  - { id: cjcomps, resource: /sources/cj-public-comps-2026-10.md }
  - { id: kbb, resource: /sources/kellblog-bookings-billings-2018.md }
  - { id: bmk, resource: /sources/benchmarkit-2025-site.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: fortune, resource: /sources/fortune-arr-creative-accounting-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: bmkr, resource: /sources/benchmarkit-2025.md }
  - { id: nsbridge, resource: /sources/netsuite-recurring-revenue-bridge.md }
  - { id: stripe, resource: /sources/stripe-billing-analytics.md }
  - { id: bvplaws, resource: /sources/bvp-10-laws-of-cloud-2019.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: input_to, to: /metrics/net-new-arr.md }
  - { rel: input_to, to: /metrics/saas-quick-ratio.md }
  - { rel: input_to, to: /metrics/net-revenue-retention.md, note: "expansion, contraction and churn lines" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "built with finance for the board deck" }
---

# ARR bridge

## Definition

The ARR bridge (also called the ARR waterfall or "leaky bucket") explains the change in annual recurring revenue over a period, line by line: what came from new customers, what existing customers added or cut, and what was lost when customers left.[^kboard][^sacksm] ARR counts recurring contract revenue only; one-off fees, services and pilots are left out.[^sacksm][^a16z16]

## Formula

- **Short form:** starting ARR + new ARR − churned ARR = ending ARR.[^kboard]
- **Full form:** starting ARR + new + expansion + resurrected − contraction − churned = ending ARR. One investor lists six MRR components: retained, expansion, new, resurrected, contraction and churned.[^sacksm]
- **ARR from MRR:** ARR = 12 × MRR; use ARR if most contracts are annual, MRR if most are monthly.[^sacksm]
- **Window:** a month or a quarter, shown for several trailing periods with a percent-of-plan column.[^kboard]
- **Excluded:** services, set-up fees, pilots and other non-recurring revenue; bookings that are not yet live.[^sacksm][^a16z16][^contrary]

## When and how it is measured

Built monthly from billing and contract data, and shown at the top of the board deck's key-metrics slide.[^kboard] It is drawn as a waterfall from opening to closing ARR, cut by customer, product and region; vendor tools build it as standard.[^nsbridge][^stripe] One investor wants a single chart of how new sales, expansion and churn contribute to the top line, near the start of every board meeting.[^sacksb] Public companies rarely publish the bridge; analysts infer net new ARR from subscription revenue instead.[^cjcomps][^kbb]

## Benchmarks

No source read gives a benchmark for the bridge as a whole; the rows below cover its lines.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| private SaaS above $50M ARR | Expansion is over 50% of total new ARR | 2025 | Benchmarkit[^bmk] | survey |
| private B2B SaaS, all sizes | Expansion a median 40% of total new ARR, up 5 points | 2025 report, 2024 data | Benchmarkit[^bmkr] | survey |
| private software, median $22M ARR (secondary write-up, small sample) | Median company lost 10% of revenue in a year: 7 points full churn, 3 points downsell | 2026 | KeyBanc via SaaStr[^keybanc] | practitioner |
| VCs quoted by a journalist | SaaS-era norm: 80–90% of contracted ARR (signed, not live) converted to live ARR | 2025 | Fortune[^fortune] | practitioner |

## What good looks like

- Every line of the bridge is reported separately and the lines add up to the change in ending ARR.[^kboard][^sacksm]
- New, expansion, contraction and churn sit on separate lines, because net new ARR alone flags a problem without explaining it.[^kboard]
- ARR counts only live, paying contracts; signed-not-live deals are shown on a separate line, not in ARR.[^contrary][^fortune]
- The bridge ties to a per-customer log of every change, so any line can be traced to accounts.[^stripe]
- Contracted-but-not-live ARR, if shown, is its own line; one investor calls committed ARR the most important metric.[^bvplaws][^nsbridge]
- **By company type:** Above $50M ARR, expansion can outweigh new-customer ARR, so it needs its own line.[^bmk] Usage-priced companies recognise revenue as customers consume, so expansion and contraction move with usage, not renewals.[^snowflake] AI-native companies separate pilots and signed-not-live contracts from ARR.[^contrary]

## Pitfalls

- **Counting what isn't recurring:** pilots, one-off deals, unactivated contracts and contracts with opt-out clauses counted as ARR. One startup annualised a single day's revenue × 365.[^fortune][^contrary] See [Usage forecast booked as committed revenue](../failure-modes/usage-forecast-as-bookings.md).
- **Bookings in the bridge:** bookings are not revenue; letters of intent are neither.[^a16z16]
- **Net figure only:** showing only the change in ARR hides which team caused it.[^kboard]
- **Billing tools leave usage out:** one tool's MRR excludes metered usage, so usage needs its own line.[^stripe] See also [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md).

[^kboard]: Kellogg, "The First Three Slides of a SaaS Board Deck", 2020-05-10.
[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.
[^a16z16]: a16z, "16 Startup Metrics", 2015-08-21.
[^contrary]: Contrary Research, "Cutting Edges 2026", trend 1, 2026-11.
[^sacksb]: Sacks, "The SaaS Board Meeting", 2021-03-04.
[^cjcomps]: Ball, Clouded Judgement weekly comps, 2026-10-30.
[^kbb]: Kellogg, "Bookings vs. Billings in a SaaS Company", 2018-05-10.
[^bmk]: Benchmarkit, 2025 B2B SaaS benchmarks web report (2024 data), 2025.
[^keybanc]: Lemkin, SaaStr, on KeyBanc's 2026 software survey (secondary), 2026-11-19.
[^fortune]: Garfinkle, "Founders are using creative accounting to boost lofty ARR", Fortune, 2025-09-28.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^bmkr]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks" (full report), 2025.
[^nsbridge]: Oracle NetSuite, "Viewing recurring revenue bridge charts", undated (vendor documentation).
[^stripe]: Stripe Docs, "Billing analytics", undated (vendor documentation).
[^bvplaws]: Bessemer, "10 laws of cloud", 2019-06-19.
