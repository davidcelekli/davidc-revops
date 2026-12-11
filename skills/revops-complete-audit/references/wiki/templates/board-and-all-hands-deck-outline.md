---
type: Template
title: "Board deck outline and all-hands revenue slide set"
description: "A fill-in skeleton for the revenue section of a board deck and an all-hands deck, each slide tied to a dashboard and a metric definition."
status: stable
tags: [template, reporting, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: battery, resource: /sources/battery-board-slides-2021.md }
  - { id: batterydash, resource: /sources/battery-dashboards-board-2023.md }
  - { id: sacksboard, resource: /sources/sacks-board-meeting-2021.md }
  - { id: sequoia, resource: /sources/sequoia-board-deck.md }
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: gitkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: gitallco, resource: /sources/gitlab-all-company-meetings.md }
x-revops-relations:
  - { rel: implements, to: /connective/reporting-dashboards.md }
  - { rel: implements, to: /failure-modes/decks-built-by-hand.md }
  - { rel: implements, to: /failure-modes/conflicting-metric-definitions.md }
  - { rel: implements, to: /metrics/arr-bridge.md }
  - { rel: implements, to: /metrics/net-new-arr.md }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "with finance" }
---

# Board deck outline and all-hands revenue slide set

## Purpose

A skeleton to fill in each quarter, not advice on what to show. What goes in a board deck, an investor update and an all-hands deck, and why, is on [Reporting and dashboards](../connective/reporting-dashboards.md). This page only gives the slide list, with a slot for the dashboard and metric definition behind each number. Every number should come from one dashboard; see [Decks built by hand](../failure-modes/decks-built-by-hand.md).

## Template

### 1. Board deck: revenue section

| # | Slide | Fill in | Source dashboard | Metric definition |
|---|---|---|---|---|
| 1 | Summary: good, bad, ugly | 3 of each, roughly equal | ___ | n/a |
| 2 | Headline results against plan | ending ARR, net new ARR, % of plan, retention, cash | ___ | [ARR bridge](../metrics/arr-bridge.md) |
| 3 | ARR bridge, five trailing quarters | starting, new, expansion, contraction, churn, ending | ___ | [Net new ARR](../metrics/net-new-arr.md) |
| 4 | Segment, region, new vs expansion | table | ___ | ___ |
| 5 | Retention | gross and net retention, logo churn, churn reasons | ___ | [Gross revenue retention](../metrics/gross-revenue-retention.md), [Net revenue retention](../metrics/net-revenue-retention.md) |
| 6 | Pipeline and forecast | current-quarter forecast, coverage, pipeline created | ___ | [Pipeline coverage](../metrics/pipeline-coverage.md) |
| 7 | Wins and losses | top wins, loss reasons | ___ | ___ |
| 8 | Sales team health | reps at quota, ramped reps, hiring against plan | ___ | [Quota attainment](../metrics/quota-attainment.md) |
| 9 | Efficiency | CAC payback, magic number or CAC ratio, burn multiple | ___ | [CAC payback period](../metrics/cac-payback-period.md), [Magic number](../metrics/magic-number.md) |
| 10 | Asks | decisions or help needed from the board | n/a | n/a |

Where the slide list comes from:

- One investor's five slides: headline results against plan with retention and cash; five-quarter detail; segment, region and new vs expansion; pipeline conversion; sales-team health.[^battery] The same firm calls the current-quarter forecast slide the most critical.[^batterydash]
- Another practitioner opens with a good, bad and ugly summary carrying roughly equal numbers of each, shows trailing quarters with a percent-of-plan column, and prefers tables to charts.[^kboard]
- An investor's sales section adds wins and losses with reasons, weighted pipeline, coverage, rep attainment and a forecast waterfall.[^sacksboard]
- Reuse the weekly management reports rather than building new ones; a memo can replace slides.[^sequoia]
- GitLab reviews about ten top KPIs at each quarterly board meeting, including net ARR, pipeline coverage, share of ramped reps at quota, and net and gross retention.[^gitkpi]

### 2. All-hands revenue slide set (4 to 6 slides)

| # | Slide | Fill in | Source dashboard |
|---|---|---|---|
| 1 | The quarter in one line | ARR, net new ARR against goal | ___ |
| 2 | Customers won | count, notable logos the company may name, why they chose us | ___ |
| 3 | Customers kept and grown | retention, expansion stories, churn reasons in plain words | ___ |
| 4 | Pipeline for next quarter | coverage against target | ___ |
| 5 | By team | one number per team against its goal (marketing, SDR, sales, CS, support) | ___ |
| 6 | Thanks and asks | named contributions; what the revenue team needs from others | n/a |

GitLab, as one example, holds a company kickoff at the start of the fiscal year and a quarterly all-company meeting.[^gitallco]

### 3. Checks before sending

- Every number traced to a dashboard and a written definition.
- Board and all-hands numbers match each other and last quarter's restated figures.
- Any definition change since last quarter is footnoted on the slide.
- Materials sent ___ days before the meeting.

## How to adapt

- **Early stage:** a one-page memo with the bridge, pipeline and cash can replace slides.[^sequoia]
- **Usage-based revenue:** add committed against consumed revenue and the consumption trend to slides 2 and 3.
- **Public or late stage:** align definitions with what finance reports externally.
- **All-hands audience:** drop efficiency metrics; keep the story and the thanks.

## Pitfalls

- Numbers copied into slides by hand each quarter.
- Board and all-hands decks built from different dashboards.
- Only good news; no bad or ugly slide.
- Charts with no plan or prior-period comparison.
- Definitions that change without a note, so trends break.

[^battery]: Battery Ventures, the five must-have board slides, 2021.
[^batterydash]: Battery Ventures, must-have dashboards and board slides for Series B companies, 2023.
[^sacksboard]: David Sacks, the SaaS board meeting, 2021.
[^sequoia]: Sequoia, preparing a board deck.
[^kboard]: Dave Kellogg, the first three slides of a SaaS board deck, 2020.
[^gitkpi]: GitLab Handbook, company KPIs.
[^gitallco]: GitLab, all-company meetings.
