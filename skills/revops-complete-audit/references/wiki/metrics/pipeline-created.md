---
type: Metric
title: "Pipeline created"
description: "Value and number of qualified new and expansion opportunities created in a period, dated by when they were created."
status: draft
tags: [pipeline, marketing, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.marketing-demand.pipeline_created
x-revops-synonyms: ["pipeline generated", "new pipeline", "pipeline generation"]
x-revops-hint: "Sum and count of qualified new and expansion opportunities, dated by created date, in the period; leave out renewals, duplicates and never-qualified deals, and freeze each period's figure at close."
x-revops-spec: { kind: amount, unit: currency, aggregation: sum, window: period, cohort: created_in_period, grain: opportunity, excludes: [renewals, unqualified_opportunities, duplicates], splits: [source, segment, deal_type], direction: higher_better }
sources:
  - { id: sacks, resource: /sources/sacks-pipeline-metrics-2024.md }
  - { id: kzero, resource: /sources/kellblog-zero-dollar-opportunities-2022.md }
  - { id: kfour, resource: /sources/kellblog-four-sources-pipeline-2021.md }
  - { id: ktri17, resource: /sources/kellblog-conversion-triangulation-2017.md }
  - { id: ktogo, resource: /sources/kellblog-to-go-coverage-2021.md }
  - { id: gitlabstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitlabsdr, resource: /sources/gitlab-sales-development-handbook.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: hockey, resource: /sources/hockeystack-acv-2025.md }
  - { id: iconiq, resource: /sources/iconiq-gtm-2026.md }
  - { id: kprog, resource: /sources/kellblog-pipeline-progression-2022.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "owns the definition and the frozen period figures; marketing operations maintains the source fields" }
  - { rel: input_to, to: /metrics/sourced-pipeline-share.md, note: "its denominator: all pipeline created in the period" }
  - { rel: leading_indicator_of, to: /metrics/net-new-arr.md, note: "lags by about one sales cycle; in one practitioner's data stage-2 ARR kept converting into the following quarter" }
---

# Pipeline created

## Definition

The value and number of new sales opportunities created in a period that met the company's qualification bar, before any of them is won or lost. One investor calls pipeline generation the usual rate-limiting factor on growth and tracks it as ARR created.[^sacks] It is the input end of the funnel: pipeline created × win rate gives the ARR to expect from it.[^sacks]

## Formula

- **Value:** sum of the annualised value of qualified new-business and expansion opportunities whose created date falls in the period.[^sacks]
- **Count:** number of the same opportunities, reported next to value.[^kzero]
- **Date:** the opportunity's created date. GitLab also stamps the date an opportunity becomes sales qualified and snapshots its value then; use that stamped value, not today's amount.[^gitlabstages]
- **Window:** month or quarter. An opportunity created in March and qualified in April belongs to March, so freeze each period's figure at a set day after close.[^unsourced]
- **Excluded:** renewals; opportunities that never pass the qualified or accepted stage; duplicates. GitLab keeps unqualified and duplicate as their own end stages and leaves duplicates out of accepted counts.[^gitlabstages]
- **Splits:** by source (marketing, SDR, alliances, sales), segment and deal type.[^kfour]

## When and how it is measured

Weekly against a pace line and monthly for the period. One RevOps leader ran a daily pipeline-pacing report by source against pace.[^workato] GitLab anchors SDR goals to sales-accepted opportunities created and the value of stage-1 opportunities.[^gitlabsdr] Set goals for each source as a number of opportunities, adding a buffer when a source is new.[^kfour] Read it with [Sourced pipeline share](sourced-pipeline-share.md) for the source mix and [Pipeline coverage](pipeline-coverage.md) for whether the open pipeline is enough for the quarter.

Pipeline created leads [net new ARR](net-new-arr.md) by about one [sales cycle](sales-cycle-length.md).[^unsourced] Track creation cohorts and cycle length to see when pipeline will close.[^sacks] In one practitioner's data about 8% of stage-2 ARR converted in the current quarter and about 9% more in the next, with the rate depending on the week it is measured.[^kzero]

## Benchmarks

Open data on pipeline created is thin; most published figures are conversion rates that turn it into a required multiple.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Stage-2 opportunity to close | 10–25% typical (16% in his worked funnel), so about $4–10 of stage-2 pipeline per $1 won (multiple computed here) | 2022, one practitioner's experience | Kellogg[^kzero] | practitioner |
| Timing of conversion (illustration) | Kellogg's example of what a consistent stage-2 definition lets you say: 8% of stage-2 ARR converts in the current quarter, 9% more in the next; varies by week of quarter | 2022, illustrative example, no dataset | Kellogg[^kzero] | practitioner |
| Deals created inside the quarter | 5 of 56 deals closed in one quarter were created after its week 3; 25 more were pulled in from later quarters | 2017, one company | Kellogg[^ktri17] | practitioner |
| Pipeline per SDR | median $4.6M a year ($384K a month) | published 2025-12, 54 B2B SaaS companies | HockeyStack[^hockey] | vendor |
| Target-setting buffer | goals adding to 110 opportunities against a need of 100 when relying on a new source | 2021, one practitioner | Kellogg[^kfour] | practitioner |

Pipeline per SDR from other surveys is on [Pipeline per SDR](pipeline-per-sdr.md); win-rate heuristics are on [Opportunity win rate](opportunity-win-rate.md); the warning that pipeline generation rose while revenue fell is on [Pipeline coverage](pipeline-coverage.md).

## What good looks like

- Value and count are reported together by source, segment and deal type, so one large deal can't hide a fall in volume.[^kzero][^kfour]
- Opportunities are created at $0 and get a value only once it has been discussed with the customer.[^kzero]
- Each period's figure is dated by created date, and the qualified-stage value is stamped, as GitLab does.[^gitlabstages]
- A pace line by source is watched through the period, not only at the end.[^workato]
- **By company type:** velocity businesses with cycles near 25 days track pipeline by month rather than quarter;[^kprog] enterprise cycles average 19 weeks and reach 24 weeks for $100K+ deals,[^iconiq] so pipeline created this quarter mostly supports next quarter's bookings.[^unsourced] Expansion and renewal pipeline is reported apart from new business.[^gitlabstages]

## Pitfalls

- **Created date against qualified date.** Counting by qualified date moves pipeline into later periods; counting by created date includes opportunities that never qualify unless they are filtered. Say which, and keep it.[^gitlabstages][^unsourced]
- **Placeholder and inflated values.** Default amounts such as $25K or $100K create "air bubbles" that inflate pipeline and coverage early in the quarter and distort pipeline-to-spend comparisons.[^kzero][^ktogo]
- **Restated history.** Re-dated or back-dated opportunities change past periods; freeze period figures and read the CRM's field history before trusting a revised trend.[^unsourced]
- **Renewals and duplicates.** Renewals add value no one generated, and duplicates count one deal twice; GitLab closes duplicates through their own stage.[^gitlabstages]
- **Hidden stage filters.** A dashboard that silently drops early stages reports a different figure from one that doesn't.[^ktogo]
- **Percentage goals by source.** A source can beat its share while total creation falls short; set goals as counts.[^kfour]

[^sacks]: Sacks, "The pipeline metrics that matter", 2024-10-29.
[^kzero]: Kellogg, "Why you should always create sales opportunities at zero dollar value", Kellblog, 2022-02-13.
[^kfour]: Kellogg, "The four sources of pipeline and the balance across them", Kellblog, 2021-10-21.
[^ktri17]: Kellogg, "Using pipeline conversion rates as triangulation forecasts", Kellblog, 2017-11-14.
[^ktogo]: Kellogg, "Using to-go coverage to understand pipeline", Kellblog, 2021-04-30.
[^gitlabstages]: GitLab Handbook, "Go-to-market resources", modified 2026-12-01.
[^gitlabsdr]: GitLab Handbook, "Sales Development", modified 2026-12-01.
[^workato]: RevOps FM, "Scaling from $100M to $1B ARR as a RevOps leader" (episode 36), 2024-06-10.
[^hockey]: HockeyStack, "ACV, sales cycles and sales reps", 2025-12-15 (vendor).
[^iconiq]: ICONIQ, "State of go-to-market 2026", undated (investor report).
[^kprog]: Kellogg, "The pipeline progression chart", Kellblog, 2022-05-14.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
