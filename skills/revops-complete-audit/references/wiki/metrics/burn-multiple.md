---
type: Metric
title: "Burn multiple"
description: "Net cash burned in a period divided by net new ARR added in the same period."
status: stable
tags: [finance, efficiency, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.burn_multiple
x-revops-synonyms: []
x-revops-hint: "Net burn / net new ARR over the same quarter or year; not defined when net new ARR is zero or negative, so report it as undefined rather than a number."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: formula, window: period, cohort: none, grain: company, excludes: [undefined_periods], inputs: [net-new-arr], direction: lower_better }
sources:
  - { id: sacksbm, resource: /sources/sacks-burn-multiple-2020.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: sacksb, resource: /sources/sacks-board-meeting-2021.md }
  - { id: bmk, resource: /sources/benchmarkit-2025-site.md }
  - { id: pacesetter, resource: /sources/saastr-iconiq-pacesetter-2026.md }
  - { id: contrary, resource: /sources/contrary-cutting-edges-2026.md }
  - { id: siconiq, resource: /sources/saastr-iconiq-state-of-software-2025.md }
  - { id: bvprx, resource: /sources/bvp-rule-of-x-2024.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# Burn multiple

## Definition

How many dollars a company burns to add one dollar of net new ARR.[^sacksbm] David Sacks named it in 2020 as the inverse of Bessemer's efficiency score.[^sacksbm] It catches gross-margin, sales-efficiency, churn and cost-control problems in one number.[^sacksbm]

## Formula

- **Burn multiple = net burn ÷ [net new ARR](net-new-arr.md)**, same period (quarter or year).[^sacksbm][^sacksm]
- **Efficiency score (Bessemer):** net new ARR ÷ net burn, the inverse.[^sacksbm]
- **Hype ratio:** capital raised (or burned) to date ÷ ARR; it never forgets sunk costs, which is why Sacks prefers the burn multiple.[^sacksbm]
- **Window:** quarter or year; use the same period for burn and ARR.[^sacksm]
- **Excluded:** periods before revenue, or when net new ARR is zero or negative, where it is not defined.[^sacksbm]

## When and how it is measured

Quarterly in the board deck's context-setting KPIs.[^sacksb] Example: $2M burned to add $1M net new ARR in a quarter is 2x.[^sacksbm]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| fast-growing SaaS | Under 1 amazing, under 2 quite good | 2021 | Craft Ventures[^sacksm] | practitioner |
| venture-stage startups | 2x reasonable early; 3x+ a warning; 5x terrible | 2020 | Sacks[^sacksbm] | practitioner |
| by stage | About 3 at seed, about 2 after Series A, lower after Series B, toward 0 | 2020 | Sacks[^sacksbm] | practitioner |
| private B2B SaaS | Goal below 1.0 by $25–50M ARR, eventually negative | 2025 | Benchmarkit[^bmk] | survey |
| ICONIQ's fastest-growing AI cohort (secondary) | 1.3x under $10M, 1.8x at $10–25M, 0.9x at $25–100M, 0.3x above $100M | 2026 | ICONIQ via SaaStr[^pacesetter] | practitioner |
| AI against non-AI companies | 0.4x against 1.8x | Q2 2025, 127 companies, secondary write-up | SaaStr on ICONIQ[^siconiq] | practitioner |
| early-stage companies with negative cash flow | About 1–1.5x suggested | 2024 | Bessemer[^bvprx] | practitioner |

## What good looks like

- It falls as the company matures.[^sacksbm][^bmk]
- It is reported beside CAC and gross margin so a worsening number can be traced.[^sacksbm][^sacksb]
- **By company type:** Pre-revenue and seed companies are exempt or loosely held to it.[^sacksbm] The $10–25M ARR band is the expensive one even for top performers.[^pacesetter] In one investor dataset AI companies ran far lower multiples than non-AI ones.[^siconiq]

## Pitfalls

- **Churn worsens it** through the denominator.[^sacksbm]
- **Low CAC but high burn multiple** can mean S&M costs are miscategorised.[^sacksm]
- **Inflated ARR** flatters it.[^contrary]

[^sacksbm]: Sacks, "The Burn Multiple", 2020-04-23.
[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.
[^sacksb]: Sacks, "The SaaS Board Meeting", 2021-03-04.
[^bmk]: Benchmarkit, 2025 B2B SaaS benchmarks web report (2024 data), 2025.
[^pacesetter]: Lemkin, SaaStr, on ICONIQ's Pacesetter Index (secondary), 2026-09-18.
[^contrary]: Contrary Research, "Cutting Edges 2026", trend 1, 2026-11.
[^siconiq]: SaaStr, on ICONIQ's "State of software 2025", undated (secondary; 127 companies).
[^bvprx]: Bessemer, "The rule of X", 2024-01-02.
