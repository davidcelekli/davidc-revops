---
type: Metric
title: "Opportunity win rate"
description: "Closed-won opportunities as a share of closed opportunities, with the definition stated: count or value, and how no-decision is treated."
status: stable
tags: [pipeline, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.opportunity_win_rate
x-revops-synonyms: ["win rate"]
x-revops-hint: "Won / (won + lost) by count for deals closed in the period; keep pursued no-decision deals as losses (or report broad beside narrow), drop only never-real records, and split new, expansion and renewal."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: closed_in_period, grain: opportunity, excludes: [never_real_deals], splits: [deal_type, segment, source], direction: higher_better }
sources:
  - { id: cv, resource: /sources/corporate-visions-win-loss-feedback.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: gongwr, resource: /sources/gong-win-rate-definition.md }
  - { id: kderail, resource: /sources/kellblog-win-rates-derails.md }
  - { id: dream, resource: /sources/dreamdata-win-rate.md }
  - { id: sacks, resource: /sources/sacks-pipeline-metrics-2024.md }
  - { id: jolt, resource: /sources/hbr-dixon-mckenna-indecision-2022.md }
  - { id: kazanjy, resource: /sources/lenny-kazanjy-founder-led-2022.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: lenny, resource: /sources/lenny-poyar-free-to-paid-2023.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: input_to, to: /metrics/pipeline-coverage.md, note: "the coverage needed is roughly the inverse of the win rate" }
  - { rel: input_to, to: /metrics/sales-velocity.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "keeps the written definition and reports it by motion" }
---

# Opportunity win rate

## Definition

Won opportunities divided by closed opportunities, for a stated set: where counting starts, count or value, cohort or period, and whether no-decision deals count as losses. There is no standard definition, so every report has to say which one it uses.[^gongwr][^dream]

## Formula

- **Common form:** won ÷ (won + lost), by count, for deals closed in a period.[^gongwr]
- **Narrow and broad:** narrow = won ÷ (won + lost); broad = won ÷ (won + lost + no decision). Report both if no decision is a separate outcome.[^kderail]
- **Exclusions:** leave out only records that were never real deals (duplicates, vendors pitching you, junk), through end stages such as "unqualified" or "duplicate" rather than a loss reason.[^gitlab][^operator] Keep pursued deals that ended in no decision in lost: dropping them moved one example from 30% to 37.5% with no change in performance.[^dream]
- Report new business, expansion and renewal separately; the gap between them is wide.[^ebsta]

## When and how it is measured

Quarterly, by segment, deal size, source and type. Cohort win rates by creation period show when pipeline will close as well as how much.[^sacks]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| New business, mixed B2B | 19% (down 10% relative on the prior report) | 2025; 655,000 opportunities, 387 companies | [^ebsta] | vendor |
| Expansion, mixed B2B | 45% | same | [^ebsta] | vendor |
| Top performers vs average | 43% higher win rates, 42% shorter cycles, 76% higher ACV | same | [^ebstagtm] | vendor |
| All deals, 2023 against 2022 | −18% | 2024; 4.2 million opportunities | [^ebsta24] | vendor |
| Deals with close date moved more than three times | 77% lower | same | [^ebsta24] | vendor |
| Venture-backed SaaS, heuristic | about 20%, varying with how a qualified opportunity is defined | 2024, one investor | [^sacks] | practitioner |
| Founder-led sales that has done its job | about 15–25% of first meetings become customers, by motion | 2022, one author | [^kazanjy] | practitioner |
| Early-stage enterprise examples | 15–30% | 2024, one consultant's clients | [^abel] | practitioner |
| Deals lost to no decision | 40–60% of deals | 2022 | [^jolt] | practitioner |
| Trial or proof of concept to paid | about 50% (about 36% the year before); SQL and demo paths 30–40% | ICONIQ survey, 2026 | [^iconiq26] | practitioner (investor survey) |
| Trial to paid, $100M+ ARR | 56% AI-native against 32% traditional SaaS | ICONIQ 2025 via SaaStr (secondary) | [^iconiq25] | practitioner (investor survey) |
| SQL-to-won and demo-to-won, year on year | down 5–6 and 4–9 points | same | [^iconiq25] | practitioner (investor survey) |
| One operator's definition | won ÷ (won + lost); no decision and ghosted deals stay in lost | 2026 interview | [^operator] | operator |

None of the published figures states its full definition, so compare your trend with them, not your level.[^gongwr][^ebsta]

## What good looks like

- Every reported win rate states its definition: starting stage, count or value, cohort or period, and how no decision is treated.[^gongwr][^dream]
- No decision is a separate outcome, and narrow and broad rates are both reported.[^kderail]
- Exclusion rules are written down and applied the same way every period.[^dream]
- New business and expansion are reported separately: 19% against 45% in one vendor dataset.[^ebsta]
- Win rate is read by rep alongside cycle and deal size.[^ebstagtm]
- **By company type:** product-led companies keep free-to-paid conversion apart from the sales win rate.[^lenny] Trial-led motions report trial conversion apart from SQL and demo conversion.[^iconiq26] A founder-led company treats a steady 15–25% win rate from first meetings as the sign it can hire sellers.[^kazanjy]

## Pitfalls

- Published win rates can't be compared with each other or with yours unless the definitions match.[^gongwr][^ebsta]
- Deals that ended in no decision are often recorded as lost to a competitor, or left open.[^cv]

[^cv]: Corporate Visions, "Using customer feedback to find and fix seller blind spots", 2026-03-16 (vendor).
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks", 2025 (vendor).
[^gongwr]: Gong, win rate definition and win/loss analytics help, undated (vendor).
[^kderail]: Kellogg, "Win rates, close rates and milestone vs. cohort analysis", Kellblog, 2017-11-09.
[^dream]: Dean, "Win rate: how to calculate and improve your B2B win rate", Dreamdata, 2026-10-30 (vendor).
[^sacks]: Sacks, "The pipeline metrics that matter", 2024-10-29.
[^jolt]: Dixon and McKenna, "Stop losing sales to customer indecision", Harvard Business Review, 2022-06-24.
[^kazanjy]: Lenny's Podcast, "Founder-led sales", with Pete Kazanjy, 2022-12-15.
[^abel]: Lenny's Podcast, "The ultimate guide to founder-led sales", with Jen Abel, 2024-11-24 (self-reported from client work).
[^lenny]: Poyar and Rachitsky, "What is a good free-to-paid conversion rate?", Lenny's Newsletter, 2023-08-01.
[^ebstagtm]: Ebsta and Pavilion, "GTM Benchmarks 2025", 655,000 opportunities across 387 companies, 2025 (vendor).
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^iconiq26]: ICONIQ, "State of Go-to-Market 2026", survey of GTM leaders, undated page (investor).
[^iconiq25]: SaaStr, "Top 10 learnings from ICONIQ's 2025 B2B SaaS report", undated (secondary summary of an investor survey).
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
