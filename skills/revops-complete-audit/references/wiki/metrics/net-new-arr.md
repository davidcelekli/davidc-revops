---
type: Metric
title: "Net new ARR"
description: "Ending ARR minus starting ARR for a period: new plus expansion, less contraction and churn."
status: stable
tags: [finance, board, growth]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.net_new_arr
x-revops-synonyms: ["net ARR", "NNARR"]
x-revops-hint: "Ending ARR minus starting ARR for the period, equal to new + expansion - contraction - churn; recurring revenue only, and use the same window as any ratio built on it."
x-revops-spec: { kind: amount, unit: currency, aggregation: formula, window: period, cohort: none, grain: company, excludes: [one_off_revenue], inputs: [arr-bridge], direction: higher_better }
sources:
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: sacksbm, resource: /sources/sacks-burn-multiple-2020.md }
  - { id: gitlabkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: cjcomps, resource: /sources/cj-public-comps-2026-10.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: bmk, resource: /sources/benchmarkit-2025-site.md }
  - { id: poyar, resource: /sources/poyar-saas-benchmarks-2025.md }
  - { id: contrary, resource: /sources/contrary-cutting-edges-2026.md }
  - { id: fortune03, resource: /sources/fortune-ai-revenue-2025-03.md }
  - { id: fortune, resource: /sources/fortune-arr-creative-accounting-2025.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: input_to, to: /metrics/magic-number.md }
  - { rel: input_to, to: /metrics/burn-multiple.md }
  - { rel: input_to, to: /metrics/cac-payback-period.md, note: "net-new-ARR version of payback" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance" }
---

# Net new ARR

## Definition

The net change in ARR over a period, after new business, expansion, contraction and churn.[^kboard][^sacksbm] GitLab calls net ARR its most important KPI.[^gitlabkpi]

## Formula

- **From the bridge:** new ARR + expansion ARR − contraction ARR − churned ARR, which equals ending ARR − starting ARR. See [ARR bridge](arr-bridge.md).[^kboard]
- **Public-company estimate:** implied ARR = quarterly subscription revenue × 4; net new ARR = this quarter's implied ARR − last quarter's.[^cjcomps]
- **Window:** month, quarter or year; ratios built on it (magic number, burn multiple) use the same window.[^sacksbm][^sacksm]
- **Excluded:** non-recurring revenue.[^sacksm]

## When and how it is measured

Quarterly on the board deck's operating metrics slide, next to its parts.[^kboard] It feeds [Magic number](magic-number.md), [Burn multiple](burn-multiple.md) and one version of [CAC payback period](cac-payback-period.md).[^sacksm][^sacksbm][^cjcomps]

## Benchmarks

Net new ARR is judged as growth in ending ARR. The growth benchmarks, by ARR band, backing, pricing and company type, are on [ARR growth rate](arr-growth-rate.md), so they have one home. Divide net new ARR for the last 12 months by ARR 12 months earlier to compare with them.

## What good looks like

- Net new ARR is never shown alone; its four parts sit beside it.[^kboard]
- It is compared with plan and with the same quarter last year.[^kboard]
- It counts only live, paying contracts.[^contrary]
- **By company type:** Early-stage companies are judged on compound monthly growth.[^sacksm] Scaled companies get a growing share from expansion.[^bmk] AI-native companies are expected to grow several times faster than SaaS peers, but investors ask whether the revenue lasts; one VC described companies that reached about $30M and then flatlined.[^poyar][^fortune03]

## Pitfalls

- **Compound metric:** it tells you there is a problem, not where; one operator dislikes it for that reason.[^kboard]
- **"Vibe revenue":** a VC's phrase for AI-era ARR that includes pilots and contracts customers can exit.[^fortune]
- **Lumpy months:** month-on-month growth is noisy; use compound monthly growth over the year.[^sacksm]

[^kboard]: Kellogg, "The First Three Slides of a SaaS Board Deck", 2020-05-10.
[^sacksbm]: Sacks, "The Burn Multiple", 2020-04-23.
[^gitlabkpi]: GitLab Handbook, "KPIs", 2026.
[^cjcomps]: Ball, Clouded Judgement weekly comps, 2026-10-30.
[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.
[^bmk]: Benchmarkit, 2025 B2B SaaS benchmarks web report (2024 data), 2025.
[^poyar]: Poyar, "The 2025 SaaS Benchmarks report", Growth Unhinged, 2025-11-12.
[^contrary]: Contrary Research, "Cutting Edges 2026", trend 1, 2026-11.
[^fortune03]: Garfinkle, "AI revenue comes in hot. But can it stick?", Fortune, 2025-03-21.
[^fortune]: Garfinkle, "Founders are using creative accounting to boost lofty ARR", Fortune, 2025-09-28.
