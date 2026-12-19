---
type: Metric
title: "Net new ARR"
description: "Ending ARR minus starting ARR for a period: new plus expansion, less contraction and churn."
status: stable
tags: [finance, board, growth]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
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
  - { id: scgrowth, resource: /sources/saas-capital-growth-2026.md }
  - { id: bmk, resource: /sources/benchmarkit-2025-site.md }
  - { id: poyar, resource: /sources/poyar-saas-benchmarks-2025.md }
  - { id: a16zapps, resource: /sources/a16z-ai-app-revenue-2025.md }
  - { id: bvpai, resource: /sources/bvp-state-of-ai-2025.md }
  - { id: contrary, resource: /sources/contrary-cutting-edges-2026.md }
  - { id: fortune03, resource: /sources/fortune-ai-revenue-2025-03.md }
  - { id: fortune, resource: /sources/fortune-arr-creative-accounting-2025.md }
  - { id: bmkr, resource: /sources/benchmarkit-2025.md }
  - { id: cj25, resource: /sources/clouded-judgement-2025-12-26.md }
  - { id: pacesetter, resource: /sources/saastr-iconiq-pacesetter-2026.md }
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

Net new ARR is usually judged as growth in ending ARR:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| private B2B SaaS, 1,000+ companies | Median ARR growth 22%; bootstrapped 20%, equity-backed 25% | 2026 | SaaS Capital[^scgrowth] | survey |
| private B2B SaaS | Median growth 26%; top quartile 50% | 2025 | Benchmarkit[^bmk] | survey |
| private B2B SaaS by backing and pricing | VC-backed 30%, PE-backed 13%; usage-based 44% against subscription 25% | 2025 report, 2024 growth | Benchmarkit[^bmkr] | survey |
| public cloud software | Median next-twelve-month growth 12% | 2025-12-26 | Clouded Judgement[^cj25] | practitioner |
| what one investor wants at Series A | Compound monthly growth ≥15% below $1M ARR, ≥10% above | 2021 | Craft Ventures[^sacksm] | practitioner |
| 800 B2B SaaS companies | Top quartile 300% a year below $1M ARR | 2025 | Poyar[^poyar] | survey |
| same survey | AI-native median growth 110% against 40% for other SaaS at $1–5M ARR | 2025 | Poyar[^poyar] | survey |
| companies a16z saw | Median enterprise AI app above $2M ARR in its first year (old best-in-class: $1M) | 2025 | a16z[^a16zapps] | practitioner |
| ten fastest AI startups ("Supernovas") | About $40M ARR in year one, $125M in year two | 2025 | Bessemer[^bvpai] | practitioner |
| public cloud companies | Median LTM revenue growth 16% | 2026-10 | Clouded Judgement[^cjcomps] | practitioner |
| ICONIQ's fastest-growing cohort ("Pacesetters") | About 900% growth below $10M ARR, 115% above $100M | 2026, secondary write-up of a gated report | SaaStr on ICONIQ[^pacesetter] | practitioner |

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
[^scgrowth]: SaaS Capital, "2026 Private B2B SaaS Company Growth Rate Benchmarks", 2026.
[^bmk]: Benchmarkit, 2025 B2B SaaS benchmarks web report (2024 data), 2025.
[^poyar]: Poyar, "The 2025 SaaS Benchmarks report", Growth Unhinged, 2025-11-12.
[^a16zapps]: Moore and Andrusko, "What Working Means in the Era of AI Apps", a16z, 2025-06-06.
[^bvpai]: Bessemer, "The State of AI 2025", 2025-08-13.
[^contrary]: Contrary Research, "Cutting Edges 2026", trend 1, 2026-11.
[^fortune03]: Garfinkle, "AI revenue comes in hot. But can it stick?", Fortune, 2025-03-21.
[^fortune]: Garfinkle, "Founders are using creative accounting to boost lofty ARR", Fortune, 2025-09-28.
[^bmkr]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks" (full report), 2025.
[^cj25]: Ball, "Clouded Judgement 12.26.25", 2025-12-26 (public cloud medians).
[^pacesetter]: Lemkin, SaaStr, on ICONIQ's Pacesetter Index (secondary), 2026-09-18.
