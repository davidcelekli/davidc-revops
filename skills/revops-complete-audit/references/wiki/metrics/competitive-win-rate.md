---
type: Metric
title: "Competitive win rate"
description: "Win rate on closed opportunities where a named competitor was present, reported by competitor, using the same definition as opportunity win rate."
status: stable
tags: [enablement, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.competitive_win_rate
x-revops-synonyms: ["win rate by competitor"]
x-revops-hint: "Per competitor: won / closed deals with that competitor recorded, over a rolling two to four quarters; keep no-decision deals in the broad rate, say narrow or broad, and show the deal count."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: stated, cohort: closed_in_period, grain: opportunity, excludes: [never_real_deals], splits: [competitor, segment], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: crayon24, resource: /sources/crayon-ci-2024.md }
  - { id: crayon26, resource: /sources/crayon-market-intelligence-2026.md }
  - { id: clozd, resource: /sources/clozd-crm-loss-reasons.md }
  - { id: cv, resource: /sources/corporate-visions-win-loss-feedback.md }
  - { id: cvg, resource: /sources/corporate-visions-win-loss-guide.md }
  - { id: gongwr, resource: /sources/gong-win-rate-definition.md }
  - { id: kderail, resource: /sources/kellblog-win-rates-derails.md }
  - { id: dream, resource: /sources/dreamdata-win-rate.md }
  - { id: crayon25, resource: /sources/crayon-state-of-ci-2025.md }
  - { id: ebsta25, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
x-revops-relations:
  - { rel: measures, to: /connective/enablement-playbooks.md }
  - { rel: owned_by, to: /roles/enablement-manager.md, note: "at the operator's company enablement tracked it by competitor" }
---

# Competitive win rate

## Definition

Of closed opportunities where a named competitor was recorded, the share won, reported for each
competitor. It is a slice of [Opportunity win rate](opportunity-win-rate.md) and uses the same
definition.[^unsourced] Whether no-decision deals count must be stated, because the narrow and broad
rates differ widely.[^kderail][^dream]

## Formula

- **Per competitor:** won opportunities with competitor X recorded ÷ closed opportunities with
  competitor X recorded (won + lost, plus no decision for the broad rate), for deals closed in the
  period.[^gongwr][^kderail]
- **All competitive deals:** the same across every deal with any competitor recorded.
- **Window:** a rolling two to four quarters, because per-competitor counts are small.[^unsourced]
- **Exclusions:** as for opportunity win rate. Leave out only records that were never real deals; don't
  drop no-decision deals to flatter the rate.[^dream]
- Show the number of deals behind each rate; one tool's win-loss report needs at least 100 closed deals.[^gongwr]

## When and how it is measured

Quarterly, by competitor and segment, from the CRM competitor field on closed deals. Check a sample of
deals against buyer feedback first, because the field is often wrong; one guide calls the match rate a
"truth rate".[^clozd][^cvg] At the operator's company, enablement tracked win rate by competitor
alongside battlecard use.[^operator]

## Benchmarks

No published benchmark for the rate itself was found. Related figures, all from vendor surveys or
datasets:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Teams tracking competitive-intelligence measures vs teams that don't | 66% vs 24% report a rising competitive win rate (correlation) | 2026; sample not stated | Crayon[^crayon26] | vendor survey |
| Competitive-intelligence teams | 35% track competitive win rate | 2024; sample not stated | Crayon[^crayon24] | vendor survey |
| Competitive-intelligence teams | 51% track competitive win rate | 2025; 400+ responses, Dec 2024–Feb 2025 | Crayon[^crayon25] | vendor survey |
| Share of opportunities that are competitive | 65% (respondents' estimate) | 2024; sample not stated | Crayon[^crayon24] | vendor survey |
| Share of deals that are competitive | 68%; 55% face more competitive deals than a year earlier | 2025; 400+ responses | Crayon[^crayon25] | vendor survey |
| Teams with CRM visibility of competitors in deals | 44% lack it | 2025; 400+ responses | Crayon[^crayon25] | vendor survey |
| Self-rated competitive selling effectiveness | 3.8 out of 10 | 2025; 400+ responses | Crayon[^crayon25] | vendor survey |
| Revenue lost in winnable competitive deals | $2–10 million a year for the average enterprise (vendor estimate) | 2025; 400+ responses | Crayon[^crayon25] | vendor survey |
| Programmes with a sales-executive sponsor | 48% have one; they report 76% higher effectiveness (correlation) | 2025; 400+ responses | Crayon[^crayon25] | vendor survey |
| Dedicated compete platform; AI in competitive intelligence | linked with 79% higher effectiveness; AI adoption up 76% in a year, AI users report 82% higher effectiveness (correlations) | 2025; 400+ responses | Crayon[^crayon25] | vendor survey |
| Baseline: new-business and expansion win rate | 19% and 45% | 2025; 655,000 opportunities, 387 companies | Ebsta and Pavilion[^ebsta25] | vendor dataset |

## What good looks like

- The rate uses the written opportunity win rate definition and states whether no decision is included.[^gongwr][^kderail]
- Each rate shows the deals behind it; one tool's report needs at least 100 closed deals.[^gongwr]
- The competitor field is required on competitive deals and checked against buyer feedback each quarter.[^clozd][^cvg]
- Changes in the rate are read as correlation, not credited to battlecards alone.[^crayon26]
- Each competitor's rate sits next to the overall new-business win rate,[^unsourced] which was 19% in one vendor dataset.[^ebsta25]
- **By company type:** the fewer deals a team closes per competitor, the harder it is to reach the 100 closed deals one tool needs for a report.[^gongwr]

## Pitfalls

- **Wrong competitor data:** one vendor found the CRM competitor wrong in nearly 7 of 10 lost deals.[^clozd]
- **No decision recorded as a competitive loss:** in vendor data, 24% of "lost to competitor" deals were, to the buyer, no decision.[^cv]
- **Small samples:** one tool's win-loss report needs at least 100 closed deals.[^gongwr]
- **Correlation read as cause:** a rising rate after a battlecard launch may come from other changes.[^crayon26]
- **Competitor recorded only on losses:** if reps fill the field mainly when they lose, the rate is biased down.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^crayon24]: Crayon, "State of competitive intelligence", 2024.
[^crayon26]: Crayon, "State of market intelligence", 2026.
[^clozd]: Clozd, "5 lies your CRM is telling you about your buyers", 2023-04-21.
[^cv]: Corporate Visions, "Using customer feedback to find and fix seller blind spots", 2026-03-16.
[^cvg]: Rius, "How to conduct win-loss analysis", Corporate Visions, updated 2026-07-30.
[^gongwr]: Gong, win rate definition and win/loss analytics help, undated.
[^kderail]: Kellogg, "Win rates, close rates and milestone vs. cohort analysis", Kellblog, 2017-11-09.
[^dream]: Dean, "Win rate: how to calculate and improve your B2B win rate", Dreamdata, 2026-10-30.
[^crayon25]: Crayon, "2025 State of CI report", 2025 (400+ responses; vendor).
[^ebsta25]: Ebsta and Pavilion, "GTM Benchmarks 2025" (655K opportunities, 387 companies; vendor).
