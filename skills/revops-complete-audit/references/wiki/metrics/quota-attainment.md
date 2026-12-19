---
type: Metric
title: "Quota attainment"
description: "Each seller's closed, credited result as a share of quota, and the share of sellers at or above quota."
status: stable
tags: [planning, compensation, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.quota_attainment
x-revops-synonyms: ["attainment"]
x-revops-hint: "Per seller credited result / quota; report the share at or above 100%, the median and the 25th-75th spread, not the mean, for ramped sellers in seat all period; ramping reps go separately."
x-revops-spec: { kind: ratio, unit: percent, aggregation: percentile, stats: [share_meeting_target, median, p25, p75], window: period, cohort: start_of_window, grain: seller, excludes: [ramping_sellers], direction: higher_better }
sources:
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: rre, resource: /sources/kellblog-ramped-rep-equivalents-2018.md }
  - { id: agquota, resource: /sources/alexander-group-quota-practices.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: ebsta25, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: tunmed, resource: /sources/tunguz-median-attainment-2021.md }
  - { id: poly, resource: /sources/polychrome-efficient-growth-sales-2023.md }
  - { id: rimpact, resource: /sources/revops-impact-capacity-planning-2025.md }
x-revops-relations:
  - { rel: measures, to: /connective/gtm-planning-quotas.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "with the compensation analyst where crediting is disputed" }
---

# Quota attainment

## Definition

Credited bookings (or other quota measure) a seller closed in a period, divided by that seller's
quota for the period. Reported per seller and as a distribution: the share at or above 100%, the
median and the spread, because a mean hides a weak middle.[^tunmed]

## Formula

- **Per seller:** credited result in the period ÷ quota for the period.
- **Team:** share of sellers at 100% or more; also the median and the spread (for example 25th and 75th percentiles).[^tunmed]
- **Include** only sellers fully ramped and in seat for the whole period; report ramping reps separately, against their ramp quota.[^rre]
- **State** the credit rules used (new, expansion, renewal; split deals), and keep double crediting small.[^agquota]

## When and how it is measured

Monthly or quarterly during the year, and at year end for the plan review. Track year to date as
well as the period: mid-year review triggers are set on year-to-date attainment.[^cichelli]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| AEs | 48% at quota (51% in 2024) | 2026; 158 B2B companies | Bridge Group[^bridgeae] | survey |
| AEs by AI engagement | 57% at quota in the most AI-engaged third, 39% in the least (observational) | 2026; same | Bridge Group[^bridgeae] | survey |
| Ramped AEs | 61% at quota at high AI adopters, 56% at others | 2025; B2B software | ICONIQ via SaaStr[^iconiq25] | investor survey, secondary |
| SDRs | 60% at quota, the lowest in the study's history | 2025; 351 companies | Bridge Group[^bridgesdr] | survey |
| All sellers in CRM data | 78% missed quota (69% prior); 14% of sellers generated 80% of revenue | 2025; 655K opportunities, 387 companies | Ebsta and Pavilion[^ebsta25] | vendor dataset |
| Same | 69% missed although quotas were 19% smaller; 79% would have missed at constant quotas; 15% of teams had over half their reps at 80%+ | 2024; 4.2M opportunities | Ebsta and Pavilion[^ebsta24] | vendor dataset |
| SaaS reps | 58% of quota on average | 2023 citation of a vendor figure | Polychrome, citing Xactly[^poly] | practitioner, second-hand |
| Planning assumption | 60–75% typical expected attainment | 2021 | Tunguz[^tunmed] | practitioner |
| Planning assumption | 70%, described as an old rule of thumb | 2025 | RevOps Impact[^rimpact] | practitioner |
| Review trigger | under 30% of reps on track, or over 80% above quota, year to date | 2022 | Cichelli[^cichelli] | practitioner |

The sources disagree by a wide margin: surveys of leaders put about half of AEs at quota, CRM-based
vendor data about a fifth. They count different people (ramped AEs against all sellers with
opportunities), so compare like with like.[^bridgeae][^ebsta25] No source gives a "healthy"
distribution.

## What good looks like

- Attainment is reported as the share at quota, the median and the spread; capacity is planned on the median.[^tunmed]
- Ramping reps are reported against their ramp quota, not full quota.[^rre]
- Credit rules are written down, and double crediting is limited (10% or less as a starting point).[^agquota]
- Sellers can see their quota performance during the period, not only at the end.[^agquota]
- The share of ramped AEs at quota sits near the survey range of about 48–61%; well below that, check quota and capacity before blaming sellers.[^bridgeae][^iconiq25]
- Revenue concentration is reported too, since 14% of sellers producing 80% of revenue is hidden by an average.[^ebsta25]
- A written rule triggers a quota review, and relief is rare.[^cichelli]
- **By company type:** for major accounts, quotas come from account plans and credit on large, lumpy orders is capped; where forecasts are unreliable, shorter or rolling quota periods make attainment fairer.[^cichelli]

## Pitfalls

- A company average hides whether misses come from a few reps or all of them; two teams with the same mean can have medians of 80% and 50%.[^tunmed]
- Counting ramping reps against full quota makes attainment look worse than performance is.[^rre]
- Quota relief granted after the fact makes attainment look better than it was.[^cichelli]

[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^rre]: Kellogg, "The use of ramped rep equivalents (RREs) in sales analytics and modeling", Kellblog, 2018-07-17.
[^agquota]: Alexander Group, "Five best sales quotas practices", about 2015.
[^iconiq25]: SaaStr, "GTM in the age of AI: top 10 learnings from ICONIQ's 2025 B2B SaaS report", undated (secondary write-up of an investor survey).
[^ebsta25]: Ebsta and Pavilion, "GTM Benchmarks 2025" (655K opportunities, 387 companies; vendor).
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024" (4.2 million opportunities; vendor), 2024-02.
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^tunmed]: Tunguz, "Sales planning using median, not mean", 2021-02-01 (investor).
[^poly]: Polychrome Capital, "Efficient growth deep dive: sales", 2023-09-12 (investor blog; attainment figure second-hand).
[^rimpact]: RevOps Impact, "Sales capacity planning", 2025-07-06 (practitioner).
