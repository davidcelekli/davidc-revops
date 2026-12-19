---
type: Metric
title: "Runway"
description: "Months until cash runs out at the current net burn."
status: stable
tags: [finance, board, early-stage]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.runway
x-revops-synonyms: ["cash runway"]
x-revops-hint: "Cash at the as-of date / average monthly net burn (spend minus cash in), not gross spend; state the averaging window and whether undrawn financing is counted."
x-revops-spec: { kind: duration, unit: months, aggregation: formula, clock: calendar, window: point_in_time, cohort: none, grain: company, inputs: [], direction: higher_better }
sources:
  - { id: sacksb, resource: /sources/sacks-board-meeting-2021.md }
  - { id: pg, resource: /sources/pg-default-alive-2015.md }
  - { id: yesware, resource: /sources/firstround-yesware-transparency-2015.md }
  - { id: carta, resource: /sources/saastr-carta-q3-2026.md }
  - { id: bvpx, resource: /sources/bvp-rule-of-x-2024.md }
  - { id: cjs1, resource: /sources/cj-anthropic-s1-2026.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# Runway

## Definition

How long the company can operate on the cash it has at its current rate of net burn.[^sacksb] A related test asks whether the company reaches profit on the money it has at current growth and expenses ("default alive").[^pg]

## Formula

- **Runway (months) = cash ÷ average monthly net burn.**[^sacksb][^yesware]
- **Example:** spending $400K a month more than comes in, with $8M in the bank, gives 20 months.[^yesware]
- **Default alive test:** project revenue growth and costs forward; does the company reach profit before cash runs out?[^pg]
- **Window and exclusions:** the sources read set no averaging window for burn; state the window used and whether committed but undrawn financing is excluded.

## When and how it is measured

First in the board deck's context-setting KPIs: cash, monthly burn and runway.[^sacksb] Shared with all employees at some companies.[^yesware]

## Benchmarks

No runway benchmark from a primary source was found. The closest figure is how long companies took to raise their next round:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Carta companies that closed rounds (secondary) | Median 664 days from seed to Series A (peak 869 in early 2025); about one in three Series A rounds is a bridge | 2026-Q3 | Carta via SaaStr[^carta] | practitioner |

## What good looks like

- Runway is the first number in the board deck, not buried.[^sacksb]
- The founders know whether they are default alive or default dead; half of those Graham talked to did not.[^pg]
- Runway is read against how long the next round takes; in one dataset the median gap from seed to Series A was 664 days.[^carta]
- **By company type:** Early-stage founders should ask the default-alive question early, not late.[^pg] Scaled companies near breakeven are judged on growth plus free-cash-flow margin instead.[^bvpx] AI labs and infrastructure companies with large compute commitments have spending cycles more like infrastructure businesses.[^cjs1]

## Pitfalls

- **Bad news last:** learning at the end of a board meeting that cash is short changes the whole discussion.[^sacksb]
- **Asking too late** whether the company is default alive.[^pg]

[^sacksb]: Sacks, "The SaaS Board Meeting", 2021-03-04.
[^pg]: Graham, "Default Alive or Default Dead?", 2015-10.
[^yesware]: First Round Review, Yesware on radical transparency, 2015-06-29.
[^carta]: Lemkin, SaaStr, on Carta Q3 2026 data (secondary), 2026-11-22.
[^bvpx]: Deeter and Bondy, "The Rule of X", Bessemer, 2024-01-02.
[^cjs1]: Ball, "Anthropic: Benchmarking the S-1 Data", Clouded Judgement, 2026-10-26.

