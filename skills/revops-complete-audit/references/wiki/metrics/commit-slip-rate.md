---
type: Metric
title: "Commit slip rate"
description: "Share of the value or deals in the commit forecast category at a fixed point in the period that didn't close won in that period."
status: stable
tags: [pipeline, sales, forecasting]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.commit_slip_rate
x-revops-synonyms: ["slip rate", "commit slippage"]
x-revops-hint: "Take commit deals (or value) from a stored snapshot on a fixed day, e.g. week 3, and count those not closed won by period end; do not rebuild commit later. Split slipped deals into pushed and lost."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: snapshot_in_period, grain: opportunity, splits: [outcome, owner, segment], direction: lower_better }
sources:
  - { id: sslip, resource: /sources/salesloft-deal-slippage.md }
  - { id: sfcat, resource: /sources/salesloft-forecast-categories.md }
  - { id: revspire, resource: /sources/revspire-pipeline-hygiene.md }
  - { id: kupside, resource: /sources/kellblog-upside-unlikely-2018.md }
  - { id: kvp, resource: /sources/kellblog-vp-forecast-2017.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: ktri17, resource: /sources/kellblog-conversion-triangulation-2017.md }
  - { id: frdegnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: xactly, resource: /sources/xactly-forecasting-benchmark-2024.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: reviewed_in, to: /connective/revenue-forecasting.md, note: "weekly forecast call" }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "stores the commit snapshot and reports slips by manager" }
---

# Commit slip rate

## Definition

Of the deals in commit at a fixed point in the period, the share that didn't close won by the end of it. One vendor defines slip rate this way.[^sslip] It is the complement of commit conversion on [Forecast category conversion](forecast-category-conversion.md).

## Formula

- Commit slip rate = commit deals (or value) at the snapshot not closed won by period end ÷ commit deals (or value) at the snapshot.[^sslip]
- Split slipped deals into pushed to a later period and lost, because the two need different fixes.[^unsourced]

## When and how it is measured

Snapshot commit on a fixed day, such as week 3 of the quarter, and check it at period end, by manager and segment.[^ktri] Store the snapshot: in one quarter at one company, 30 of 56 closed deals weren't in the week-3 pipeline at all, so a late view hides both slips and pull-ins.[^ktri17]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Best teams, vendor estimate | about 80% of commit closes (20% slip); about 60% at the lower end | 2020, no dataset | [^sslip] | vendor |
| Rule of thumb for reps | about 90% of commit closes | 2021, no dataset | [^sfcat] | vendor |
| Practitioner category weights | commit about 90% | 2017 and 2018, one practitioner | [^kvp][^kupside] | practitioner |
| One CRO's definition | commit is the worst-case number for the quarter | 2026, Snowflake (self-reported) | [^frdegnan] | practitioner |
| Mixed B2B, all deals | 44% of deals slipped at least once | 2024; 4.2 million opportunities | [^ebsta24] | vendor |
| North American sales and finance staff | 4 in 5 missed a quarterly forecast in the past year | 2024; 405 respondents | [^xactly] | vendor |

No dataset measures commit slip across companies; the 80–90% figures are experience, not data.[^sslip][^sfcat]

## What good looks like

- The commit snapshot is taken on the same fixed day every period and stored.[^ktri]
- Commit has written entry checks, such as a buyer with authority, a confirmed start date and a mutual action plan.[^sfcat]
- The rules in force are reported beside the rate, for example no early-stage deals in commit and no deal pushed more than twice without manager review.[^revspire][^operator]
- Commit converts at about 80% or more, the level one vendor puts the best teams at.[^sslip]
- A calendar gate keeps hope out of commit: at GitLab, by month 2 every current-quarter deal is best case or commit, or moves out.[^gitcmr]
- **By company type:** in usage-based pricing, commit holds only the committed amount, and consumption is forecast as a range.[^revengine]

## Pitfalls

- Without a fixed snapshot, deals added to commit late look like they never slipped.[^ktri17]
- Rules that limit commit change the rate; report it alongside the rules in force.[^revspire][^operator]

[^sslip]: Salesloft, "What is deal slippage", 2020-01-09 (vendor).
[^sfcat]: Salesloft, "Defining sales forecast categories", 2021-12-20 (vendor).
[^revspire]: Revspire, "Pipeline hygiene: rules, weekly checklist and metrics", updated 2026-10-27.
[^kupside]: Kellogg, "How to sales manage upside and unlikely deals", Kellblog, 2018-07-11.
[^kvp]: Kellogg, "How to train your VP of sales to think about the forecast", Kellblog, 2017-05-10.
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^ktri17]: Kellogg, "Using pipeline conversion rates as triangulation forecasts", Kellblog, 2017-11-14.
[^frdegnan]: First Round, "Snowflake's first sales hire on scaling from $0 to $3.5B", with Chris Degnan, 2026-02-26 (self-reported).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^xactly]: Xactly, "2024 sales forecasting benchmark report", survey of 405 North American sales and finance staff, 2024-07 (vendor).
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^gitcmr]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas summarised, no text reused).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
