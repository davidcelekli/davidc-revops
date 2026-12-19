---
type: Metric
title: "Opportunity stage conversion"
description: "Share of opportunities entering a stage that reach the next stage, and eventually close won, tracked by cohort."
status: stable
tags: [pipeline, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.opportunity_stage_conversion
x-revops-synonyms: ["stage-to-stage conversion"]
x-revops-hint: "Take opportunities that entered stage N in a period and follow them to close; counting stage moves within the period mixes cohorts. Report by count and by value."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: cohort_life, cohort: entered_in_period, grain: opportunity, splits: [stage, deal_type, segment], direction: higher_better }
sources:
  - { id: kdemo, resource: /sources/kellblog-demo-not-a-stage.md }
  - { id: kderail, resource: /sources/kellblog-win-rates-derails.md }
  - { id: pointnine, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: firstround, resource: /sources/firstround-gtm-questions-2023.md }
  - { id: kazanjy, resource: /sources/lenny-kazanjy-founder-led-2022.md }
  - { id: hsrules, resource: /sources/hubspot-pipeline-rules.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: consensus, resource: /sources/consensus-se-report-2026.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/revops-analyst.md }
---

# Opportunity stage conversion

## Definition

For opportunities that entered a stage in a period, the share that later reached the next stage, and the share that closed won. Practitioners advise defining each stage strictly and measuring conversion at every stage.[^pointnine][^firstround]

## Formula

- **Cohort view (preferred):** take opportunities that entered stage N in a period and follow them until they close. Share reaching N+1 = entered N+1 ÷ entered N.[^kderail]
- **Period view:** count stage moves within a period. It is quicker but mixes cohorts, so it misleads when volumes change.[^unsourced]
- Count by number and by value, and by opportunity type and segment.[^pointnine]

## When and how it is measured

Monthly or quarterly, from stage history with entry dates; a cohort needs a full sales cycle to complete.[^unsourced] HubSpot can block skipped and backward moves, which keeps the history clean.[^hsrules]

## Benchmarks

Stage conversion compares only within one company, because stage definitions differ. Related figures:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Mixed B2B | 29% of opportunities skipped a stage, and those were 46% less likely to close | 2024; 4.2 million opportunities | [^ebsta24] | vendor |
| Same | weekly-updated opportunities 17% more likely to close | same | [^ebsta24] | vendor |
| B2B software | trial or proof of concept to paid about 50%; SQL and demo paths 30–40% | ICONIQ survey, 2026 | [^iconiq26] | practitioner (investor survey) |
| New sellers in month 2, founder-led company | 10–20 first meetings, about 50% progressing to a second meeting | 2022, one author's example | [^kazanjy] | practitioner |
| Presales teams | about 37% of demos go to unqualified or under-qualified leads | 2026; 423 presales staff | [^consensus] | vendor |

## What good looks like

- Every stage has written exit criteria that describe buyer progress, applied the same way by every seller.[^kdemo][^firstround]
- Stage history with entry dates is kept, and skipped or backward moves are blocked or logged.[^hsrules]
- Conversion is reported by cohort, by count and value, and by type and segment.[^kderail][^pointnine]
- Stage weights in the forecast come from this history.[^ktri]
- If exceptions to the stage rules become common, the stages are redesigned.[^pointnine]
- **By company type:** a basic early-stage funnel has five stages (meeting set, meeting held, qualified, an optional trial or pilot, closed won), tracked from day one.[^firstround] Enterprise and complex deals add buyer-verified stages such as a technical win.[^gitlab][^gitwin] Product-led companies open an opportunity only when usage or billing crosses a threshold.[^posthog]

## Pitfalls

- Skipped stages and backward moves distort conversion.[^ebsta24]
- If stages describe seller activities, conversion measures rep activity, not buyer progress.[^kdemo]

[^kdemo]: Kellogg, "Sorry, but demo is not a sales cycle stage", Kellblog, 2021-12-15.
[^kderail]: Kellogg, "Win rates, close rates and milestone vs. cohort analysis", Kellblog, 2017-11-09.
[^pointnine]: Point Nine, "Sales forecasts and pipeline reviews", 2020-12.
[^firstround]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^kazanjy]: Lenny's Podcast, "Founder-led sales", with Pete Kazanjy, 2022-12-15.
[^hsrules]: HubSpot Knowledge Base, "Set up pipeline rules", updated 2026-09-09.
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^iconiq26]: ICONIQ, "State of Go-to-Market 2026", survey of GTM leaders, undated page (investor).
[^consensus]: Consensus, "2026 sales engineering compensation and workload report", 2026-04-29 (vendor survey).
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
