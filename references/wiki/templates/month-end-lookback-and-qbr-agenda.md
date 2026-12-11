---
type: Template
title: "Month-end lookback and QBR agenda"
description: "Fill-in agendas for the monthly lookback and the internal quarterly business review, with sales and customer success versions."
status: stable
tags: [template, cadence, qbr]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: glrhythm, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: glcsdash, resource: /sources/gitlab-cs-monthly-metrics-dashboard.md }
  - { id: balderton, resource: /sources/balderton-founders-guide-2023.md }
  - { id: czforecast, resource: /sources/churnzero-renewal-forecast.md }
x-revops-relations:
  - { rel: implements, to: /connective/operating-cadences.md }
  - { rel: implements, to: /connective/reporting-dashboards.md }
  - { rel: implements, to: /failure-modes/reviews-without-actions.md }
  - { rel: implements, to: /metrics/forecast-accuracy.md }
  - { rel: implements, to: /metrics/gross-revenue-retention.md }
  - { rel: implements, to: /metrics/net-revenue-retention.md }
  - { rel: owned_by, to: /roles/revops-leader.md }
---

# Month-end lookback and QBR agenda

## Purpose

Two backward-looking meetings: a short monthly lookback and a fuller internal quarterly business review (QBR) per team. Both should end in a few actions with owners, and the next one should start by checking them. Timing and who attends are on [Operating cadences](../connective/operating-cadences.md). Metric definitions come from one place; see [Reporting and dashboards](../connective/reporting-dashboards.md) and [Revenue metrics in SQL](revenue-metrics-sql.md).

## Template

### 1. Month-end lookback (60 minutes, within the first ___ business days)

| Minutes | Item | Sales version | Customer success version |
|---|---|---|---|
| 5 | Last month's actions | done, late, dropped | done, late, dropped |
| 10 | Results against plan | bookings by segment and deal type | renewals closed against amount due; churn and downgrades |
| 10 | Forecast accuracy | commit and best case, each against actual | renewal forecast against actual |
| 10 | Pipeline | pipeline created by source; coverage for next month and quarter | expansion pipeline; at-risk renewals next 120 days |
| 10 | Wins and losses | top wins and losses, with reasons | churn reasons, avoidable vs unavoidable |
| 5 | Process signals | slipped deals, service-level breaches, deal desk turnaround | onboarding time, health score moves, overdue business reviews |
| 10 | Actions | 3 to 5, each with owner and date | 3 to 5, each with owner and date |

Output: a one-page written summary sent the same day.

At one public company, the deal desk has month-end close duties and produces a monthly bookings report, which can feed the sales version.[^gitdd] GitLab's CS leaders use a monthly dashboard that shows actuals only, with forecasts kept on a separate dashboard and compared, and adoption shown as ARR at risk.[^glcsdash]

### 2. Internal QBR, per team (90–120 minutes, first ___ weeks of the new quarter)

GitLab holds QBRs in the first two weeks of each quarter for the previous quarter, with preparation starting about two weeks before.[^glrhythm]

| Section | Prompt | Sales version | Customer success version |
|---|---|---|---|
| 1. Last quarter's commitments | What did we say we'd do, and did we? | list | list |
| 2. Results | Against plan and against forecast at quarter start | new ARR by segment and type; win rate; cycle; attainment by rep | gross and net retention; logo churn; expansion closed; renewal rate |
| 3. What worked | Two or three things, with evidence | | |
| 4. What didn't | Two or three things, with evidence | losses and loss reasons | churn and its reasons |
| 5. Trends | Five-quarter view of key metrics | pipeline created, coverage, cycle | health distribution, adoption, time to value |
| 6. Lessons | What we'd do differently | | |
| 7. Next quarter plan | Target, pipeline needed, top bets | coverage by segment; hiring and ramp | renewals due; at-risk list; expansion targets |
| 8. Asks | What we need from other teams or leadership | | |

Renewal and expansion forecasts in the CS version should be split into renewals, upsell, downsell and churn, so gross retention stays visible; net retention can hide churn behind expansion.[^czforecast]

### 3. Executive QBR

Each team's QBR rolls into one executive QBR, run in the same order. Its results section feeds the board deck; see the [Board deck and all-hands slide set](board-and-all-hands-deck-outline.md).

## How to adapt

- **Early stage:** one combined monthly meeting for the whole revenue team; skip team QBRs.
- **Other teams:** SDR, marketing, sales engineering and support follow the same eight sections with their own metrics.
- **Usage-based revenue:** add consumption against commit, and accounts burning credits early or late.
- **Enterprise with long cycles:** add a forward-looking out-quarter pipeline review. GitLab reviews the next quarter in month 2 and two quarters out in month 3.[^glrhythm]

## Pitfalls

- Each team uses its own metric definitions, so the executive QBR argues about numbers.
- All results, no lessons; the same problems repeat.
- Actions agreed and never checked at the next meeting.
- A month-end meeting so long it delays the next month's work.
- Mixing forward-looking forecast talk into a backward-looking review. Keep forecast for the forecast call.[^balderton]

[^glrhythm]: GitLab Handbook, commercial sales manager operating rhythm.
[^gitdd]: GitLab Handbook, Deal Desk.
[^glcsdash]: GitLab Handbook, Customer Success monthly metrics dashboard.
[^balderton]: Balderton, founder's guide to B2B sales, 2023.
[^czforecast]: ChurnZero, customer renewal forecast (vendor).
