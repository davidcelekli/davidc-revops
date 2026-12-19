---
type: Metric
title: "Sales velocity"
description: "Revenue a sales team closes per day, from the number of qualified deals, win rate, average deal size and sales cycle."
status: stable
tags: [pipeline, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.sales_velocity
x-revops-synonyms: ["pipeline velocity", "deal velocity"]
x-revops-hint: "Qualified open deals x win rate x average deal / cycle days, computed separately for new business and expansion, with the same win-rate and cycle definitions as their pages."
x-revops-spec: { kind: composite, unit: currency_per_day, aggregation: formula, window: period, cohort: none, grain: opportunity, excludes: [unqualified_opportunities], splits: [deal_type, segment], inputs: [opportunity-win-rate, sales-cycle-length], direction: higher_better }
sources:
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: sacks, resource: /sources/sacks-pipeline-metrics-2024.md }
  - { id: tunguz, resource: /sources/tunguz-pipeline-analysis-2022.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/sales.md }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "quarterly business review by segment and source" }
  - { rel: owned_by, to: /roles/revops-analyst.md }
---

# Sales velocity

## Definition

How much revenue the pipeline turns into per day. It combines four levers: how many qualified deals there are, how many are won, how big they are, and how long they take. One vendor uses it to compare top performers with the average.[^ebstagtm]

## Formula

- **Sales velocity** = (qualified opportunities × win rate × average deal size) ÷ average sales cycle in days.[^unsourced] Without the division, pipeline created × win rate gives expected ARR.[^sacks]
- **Source efficiency**, a per-deal version one vendor uses to compare channels: (win rate × average deal size) ÷ cycle, indexed so the average is 1.[^ebstagtm]
- Use the same win-rate definition as [Opportunity win rate](opportunity-win-rate.md) and the same cycle start as [Sales cycle length](sales-cycle-length.md), and compute new business and expansion separately.[^ebstagtm]

## When and how it is measured

Quarterly, by segment, source and seller, from closed opportunities, with the four inputs shown beside the result. Watch cycle and close rate together: if cycles double while conversion holds, this quarter's pipeline may close about half a year later.[^tunguz]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Top performers vs average | about 11 times the sales velocity, as the vendor states it, from 42% shorter cycles, 43% higher win rates, 76% higher ACV and 2.64 times as many deals | 2025; 655,000 opportunities across 387 companies | [^ebstagtm] | vendor |
| Source efficiency index | partner referral 1.3, organic inbound 1.2, outbound 1.05, events 0.78, paid 0.68 | same | [^ebstagtm] | vendor |
| New business vs expansion | win rate 19% vs 45%; cycle 91 vs 52 days | same | [^ebstagtm] | vendor |
| B2B software | cycles about six weeks shorter year on year (chart: 25 to 19 weeks) | ICONIQ survey, 2026 | [^iconiq26] | practitioner (investor survey) |

## What good looks like

- Velocity is reported with its four inputs, so a change can be traced to the lever that moved.[^unsourced]
- New business and expansion are reported apart, since expansion wins more often and closes faster in vendor data.[^ebstagtm]
- Velocity by source decides where seller time goes; in one vendor's data, partner referral and organic inbound beat paid channels.[^ebstagtm]
- Pipeline is segmented by source, product, motion and customer segment, tracked over time.[^tunguz]

## Pitfalls

- A few large deals swing deal size and hide a falling win rate.[^unsourced]
- The vendor figures are relative changes among the vendor's own users; they show direction, not a target.[^ebstagtm]

[^ebstagtm]: Ebsta and Pavilion, GTM Benchmarks 2025, 655,000 opportunities across 387 companies (vendor; relative percentages).
[^sacks]: Sacks, "The pipeline metrics that matter", 2024-10-29.
[^tunguz]: Tunguz, "Pipeline analysis playbook", 2022-08-18.
[^iconiq26]: ICONIQ, State of Go-to-Market 2026, undated page (investor survey).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
