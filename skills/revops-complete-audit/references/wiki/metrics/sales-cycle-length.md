---
type: Metric
title: "Sales cycle length"
description: "Days from opportunity acceptance to close, for won deals and separately for lost ones."
status: stable
tags: [pipeline, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.sales_cycle_length
x-revops-synonyms: ["deal cycle length", "time to close"]
x-revops-hint: "Median days from opportunity acceptance (e.g. SQO date), not creation, to close; compute won and lost deals separately and split new business from expansion."
x-revops-spec: { kind: duration, unit: days, aggregation: median, clock: calendar, window: period, cohort: closed_in_period, grain: opportunity, splits: [outcome, segment, deal_size, deal_type], direction: lower_better }
sources:
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: sloft, resource: /sources/salesloft-pipeline-coverage.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: k30, resource: /sources/kellblog-coverage-short-cycles.md }
  - { id: revspire, resource: /sources/revspire-pipeline-hygiene.md }
  - { id: tunguz, resource: /sources/tunguz-pipeline-analysis-2022.md }
  - { id: sacks, resource: /sources/sacks-pipeline-metrics-2024.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: input_to, to: /metrics/sales-velocity.md }
  - { rel: owned_by, to: /roles/revops-analyst.md }
---

# Sales cycle length

## Definition

The number of days from the opportunity's acceptance date (for example the date it becomes sales qualified, which GitLab stamps) to its close date.[^gitlab]

## Formula

- Median days from acceptance to close for won deals, and separately for lost deals.[^unsourced]
- Split by segment, deal size and opportunity type: new business and expansion differ widely.[^ebstagtm]

## When and how it is measured

Quarterly, from closed opportunities. Read it with cohort win rates: if conversion holds but cycles double, pipeline expected this quarter may close about half a year later.[^tunguz][^sacks]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| New business, mixed B2B | 91 days average | 2025; 655,000 opportunities, 387 companies | [^ebstagtm] | vendor |
| Expansion, mixed B2B | 52 days average | same | [^ebstagtm] | vendor |
| Top performers vs average | 42% shorter | same | [^ebstagtm] | vendor |
| All deals, 2023 against 2022 | +16% | 2024; 4.2 million opportunities | [^ebsta24] | vendor |
| B2B software, average | about six weeks shorter year on year; the chart reads 19 weeks, down from 25 (chart figure, not in page text) | ICONIQ survey, 2026 | [^iconiq26] | practitioner (investor survey) |
| $100K+ ACV | up to 24 weeks (chart figure) | same | [^iconiq26] | practitioner (investor survey) |
| By sector, three survey periods | fintech 21 to 33 weeks; vertical SaaS 23, 27, 23; horizontal 19, 20, 23; infrastructure 20, 20, 22 | ICONIQ 2025 via SaaStr (secondary) | [^iconiq25] | practitioner (investor survey) |
| High vs other AI adopters | 20 against 25 weeks | same | [^iconiq25] | practitioner (investor survey) |
| Early-stage enterprise deals | usually 6–12 months, sometimes 90 days; regulated industries 20–30% longer; procurement can add 3–4 months | 2024, one consultant's clients | [^abel] | practitioner |
| One small software company | 40–60 days | 2026 interview | [^operator] | operator |

The sources disagree on direction: ICONIQ 2026 shows cycles shortening, while Ebsta's 2024 data and ICONIQ's 2025 sector cut show them lengthening. Samples and definitions differ, so compare your own trend.[^iconiq26][^ebsta24][^iconiq25]

## What good looks like

- The clock starts at a stamped acceptance date.[^gitlab]
- Won and lost cycles are reported separately, by segment, deal size and opportunity type.[^ebstagtm]
- A stalled deal is closed lost, and a new opportunity is opened if the buyer returns, so old deals don't silently restart.[^gitlab]
- The team's own cycle sets its staleness rules, for example flagging deals in a stage longer than the 75th percentile for won deals.[^revspire]
- **By company type:** long enterprise cycles need a two-quarter coverage view.[^sloft] With cycles of about 30 days, most of a quarter's deals don't exist when it starts, so coverage and forecasts work monthly.[^k30]

## Pitfalls

- Measuring from opportunity creation rather than acceptance includes time before qualification.[^gitlab]
- Re-opened or recreated opportunities reset the clock; requiring a new opportunity when a stalled buyer returns keeps it honest.[^gitlab]
- Averages hide a long tail of slow deals; use the median.[^unsourced]

[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^sloft]: Salesloft, "Pipeline coverage ratio", 2026-06-19 (vendor).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^k30]: Kellogg, "What do pipeline coverage and forecast mean when your sales cycle is 30 days?", Kellblog, 2023-07-26.
[^revspire]: Revspire, "Pipeline hygiene: rules, weekly checklist and metrics", updated 2026-10-27.
[^tunguz]: Tunguz, "Pipeline analysis playbook", 2022-08-18.
[^sacks]: Sacks, "The pipeline metrics that matter", 2024-10-29.
[^abel]: Lenny's Podcast, "The ultimate guide to founder-led sales", with Jen Abel, 2024-11-24 (self-reported from client work).
[^ebstagtm]: Ebsta and Pavilion, "GTM Benchmarks 2025", 655,000 opportunities across 387 companies, 2025 (vendor).
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^iconiq26]: ICONIQ, "State of Go-to-Market 2026", survey of GTM leaders, undated page (investor).
[^iconiq25]: SaaStr, "Top 10 learnings from ICONIQ's 2025 B2B SaaS report", undated (secondary summary of an investor survey).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
