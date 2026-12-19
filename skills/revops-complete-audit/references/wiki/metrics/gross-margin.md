---
type: Metric
title: "Gross margin"
description: "Revenue minus cost of goods sold, as a share of revenue."
status: stable
tags: [finance, board, ai]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.gross_margin
x-revops-synonyms: ["GM", "subscription gross margin"]
x-revops-hint: "(Revenue - COGS) / revenue over a quarter or trailing 12 months; COGS excludes sales, marketing, R&D and G&A, and state whether subscription, services or total margin is shown."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: stated, cohort: none, grain: company, splits: [revenue_type], direction: higher_better }
sources:
  - { id: bvp100, resource: /sources/bvp-scaling-to-100m.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: a16zai, resource: /sources/a16z-new-business-of-ai-2020.md }
  - { id: cjcomps, resource: /sources/cj-public-comps-2026-10.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: bvpai, resource: /sources/bvp-state-of-ai-2025.md }
  - { id: pacesetter, resource: /sources/saastr-iconiq-pacesetter-2026.md }
  - { id: poyar, resource: /sources/poyar-saas-benchmarks-2025.md }
  - { id: cjs1, resource: /sources/cj-anthropic-s1-2026.md }
  - { id: a16zmargin, resource: /sources/a16z-ai-margins-2025.md }
  - { id: sacksbm, resource: /sources/sacks-burn-multiple-2020.md }
  - { id: bmkr, resource: /sources/benchmarkit-2025.md }
  - { id: cj25, resource: /sources/clouded-judgement-2025-12-26.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
  - { rel: input_to, to: /metrics/cac-payback-period.md }
  - { rel: input_to, to: /metrics/customer-lifetime-value.md }
---

# Gross margin

## Definition

The share of revenue left after the cost of delivering the product.[^bvp100] For SaaS, cost of goods sold usually covers hosting, data or software the product needs and front-line operations.[^sacksm] For AI companies it includes model inference and humans in the loop.[^a16zai]

## Formula

- **Gross margin = (revenue − COGS) ÷ revenue.**[^bvp100]
- **Subscription gross margin** excludes services; one survey reports subscription, total and services margins separately, so state which is shown.[^bmkr]
- **Window:** quarter or trailing 12 months.[^cjcomps]
- **Excluded:** costs outside COGS as defined above (sales and marketing, R&D, G&A).[^sacksm]

## When and how it is measured

Quarterly on the financials slide; it feeds [CAC payback period](cac-payback-period.md) and [customer lifetime value](customer-lifetime-value.md).[^sacksm][^cjcomps]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| investor observation | Software 60–80%+; services 30–50%; AI companies seen often 50–60% | 2020 | a16z[^a16zai] | practitioner |
| SaaS, investor's bar | At least 75% long term | 2021 | Craft Ventures[^sacksm] | practitioner |
| Bessemer cloud portfolio | Averages 65–70% by ARR band | 2021 | Bessemer[^bvp100] | practitioner |
| public cloud | Median 76% | 2026-10 | Clouded Judgement[^cjcomps] | practitioner |
| public cloud | Median 76% | 2025-12-26 | Clouded Judgement[^cj25] | practitioner |
| private B2B SaaS | Subscription 81%, total 77%, services 30% | 2025 report | Benchmarkit[^bmkr] | survey |
| private software (secondary) | 66% when AI spend exceeds 5% of revenue, 78% for light spenders | 2026 | KeyBanc via SaaStr[^keybanc] | practitioner |
| AI startups | About 25% (often negative) for the fastest AI startups; about 60% for "Shooting Stars" | 2025 | Bessemer[^bvpai] | practitioner |
| ICONIQ's fastest AI cohort (secondary) | 55% under $10M ARR, 60% at $10–25M, 80% at $25–100M, 75% above $100M | 2026 | ICONIQ via SaaStr[^pacesetter] | practitioner |
| 800 B2B SaaS companies | About 5 points lower for AI-native companies | 2025 | Poyar[^poyar] | survey |
| one AI lab | 85% for six months to mid-2026, as read from its filing | 2026 | Clouded Judgement[^cjs1] | practitioner |

## What good looks like

- COGS includes hosting, inference and front-line operations; for AI, humans in the loop too.[^sacksm][^a16zai]
- Margin is trended quarterly with a plan for where it ends up.[^pacesetter]
- **By company type:** Cloud and seat SaaS averages run 65–70% by ARR band in one portfolio, with a 76% public median.[^bvp100][^cjcomps] AI-native apps start lower and improve with routing to cheaper models, rate limits on heavy users and pricing; inference prices for the same capability fell 10–100x in 18 months, says one investor.[^a16zmargin] Services-heavy companies report blended margin far below software.[^a16zai]

## Pitfalls

- **Humans doing the product's work** keep margins low; one investor calls it a "Mechanical Turk" problem.[^sacksm][^a16zai]
- **Growth capital hides low margins** for a while.[^a16zai]
- **Low margin worsens everything downstream:** payback, LTV and burn multiple.[^sacksbm][^sacksm]

[^bvp100]: Bessemer, "Scaling to $100 Million", 2021-09-21.
[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.
[^a16zai]: Casado and Bornstein, "The New Business of AI", a16z, 2020-02-16.
[^cjcomps]: Ball, Clouded Judgement weekly comps, 2026-10-30.
[^keybanc]: Lemkin, SaaStr, on KeyBanc's 2026 software survey (secondary), 2026-11-19.
[^bvpai]: Bessemer, "The State of AI 2025", 2025-08-13.
[^pacesetter]: Lemkin, SaaStr, on ICONIQ's Pacesetter Index (secondary), 2026-09-18.
[^poyar]: Poyar, "The 2025 SaaS Benchmarks report", Growth Unhinged, 2025-11-12.
[^cjs1]: Ball, "Anthropic: Benchmarking the S-1 Data", Clouded Judgement, 2026-10-26.
[^a16zmargin]: a16z, "Questioning Margins Is a Boring Cliché", 2025-08-21.
[^sacksbm]: Sacks, "The Burn Multiple", 2020-04-23.
[^bmkr]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks" (full report), 2025.
[^cj25]: Ball, "Clouded Judgement 12.26.25", 2025-12-26 (public cloud medians).
