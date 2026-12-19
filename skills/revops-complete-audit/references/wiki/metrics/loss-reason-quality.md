---
type: Metric
title: "Loss reason quality"
description: "Share of lost opportunities with a cause-level loss reason, required detail, and, for a sample, buyer confirmation."
status: stable
tags: [pipeline, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.loss_reason_quality
x-revops-synonyms: []
x-revops-hint: "Three ratios with different bases: lost with a reason / lost; reason names a cause, not an outcome like chose a competitor / lost with a reason; buyer-confirmed match / sampled buyer interviews."
x-revops-spec: { kind: composite, unit: percent, aggregation: formula, window: period, cohort: closed_in_period, grain: opportunity, inputs: [], direction: higher_better }
sources:
  - { id: clozd, resource: /sources/clozd-crm-loss-reasons.md }
  - { id: cv, resource: /sources/corporate-visions-win-loss-feedback.md }
  - { id: cvg, resource: /sources/corporate-visions-win-loss-guide.md }
  - { id: clozdg, resource: /sources/clozd-win-loss-guide.md }
  - { id: klue, resource: /sources/klue-win-loss-program.md }
  - { id: jolt, resource: /sources/hbr-dixon-mckenna-indecision-2022.md }
  - { id: dixonpod, resource: /sources/lenny-dixon-jolt-2024.md }
  - { id: grosser, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/revops-analyst.md }
---

# Loss reason quality

## Definition

Of opportunities closed lost in a period, the share with a loss reason that names a cause rather than an outcome, the required detail filled in, and, for a sample, the reason confirmed by the buyer.[^clozd][^cvg]

## Formula

- **Reason recorded:** lost with a reason ÷ lost.[^gitlab]
- **Cause, not outcome:** lost whose reason isn't an outcome such as "chose a competitor" or "went dark" ÷ lost with a reason.[^clozd]
- **Truth rate:** in a sample of buyer interviews or surveys, the share where the buyer's main reason matches the CRM's, as one vendor tracks it.[^cvg] Measuring it needs the rep's reason kept when a buyer-confirmed reason is added.[^unsourced]

## When and how it is measured

Quarterly, with buyer feedback on a sample of deals closed in the last 90 days.[^cvg]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One win/loss vendor's programmes | CRM reason matched the buyer's account 15% of the time; 44% of reasons named an outcome, not a cause | 2023 | [^clozd] | vendor |
| Another vendor | seller and buyer reasons differ 50–70% of the time | 2026 | [^cv] | vendor |
| Deals lost to no decision | 40–60% of deals | 2022 | [^jolt] | practitioner |
| No-decision losses, by cause | 44% status-quo preference, 56% buyer indecision | 2024; analysis of 2.5 million recorded conversations | [^dixonpod] | practitioner |
| Buyer interview acceptance | 15–30% accept an interview, against 3–5% for surveys; 25–30 interviews per segment show the pattern | 2026 | [^clozdg] | vendor |

Only win/loss vendors have measured rep reasons against buyer reasons.

## What good looks like

- Picklist reasons name causes, with no decision as its own reason.[^clozd][^cv]
- A loss can carry more than one reason, because buyers usually name 4 or 5 factors.[^clozd]
- Each quarter a sample of deals gets buyer feedback within 30 days through a neutral party, and the truth rate is tracked.[^cvg]
- The reason is built from the rep's notes and call transcripts, then categorised and corrected after a buyer interview.[^operator]
- **By company type:** strategic deals get human interviews; small, high-volume deals get AI-led interviews or surveys.[^klue] One company runs agents over calls and email to find causes such as never reaching the economic buyer.[^grosser]

## Pitfalls

- A single picklist reason can't capture the several factors buyers name.[^clozd]
- Overwriting the rep's reason after an interview destroys the truth rate.[^unsourced]

[^clozd]: Clozd, "5 lies your CRM is telling you about your buyers", 2023-04-21 (vendor).
[^cv]: Corporate Visions, "Using customer feedback to find and fix seller blind spots", 2026-03-16 (vendor).
[^cvg]: Rius, "How to conduct win-loss analysis", Corporate Visions, updated 2026-07-30 (vendor).
[^clozdg]: Kaestner, "Win-loss analysis guide", Clozd, updated 2026-08 (vendor).
[^klue]: McQueen, "What is win-loss analysis, and how do you build a program?", Klue, 2026-07-20 (vendor).
[^jolt]: Dixon and McKenna, "Stop losing sales to customer indecision", Harvard Business Review, 2022-06-24.
[^dixonpod]: Lenny's Podcast, "The surprising truth about what closes deals", with Matt Dixon, 2024-05-30.
[^grosser]: Lenny's Podcast, "What world-class GTM looks like in 2026", with Jeanne DeWitt Grosser, 2025-11-30 (self-reported).
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
