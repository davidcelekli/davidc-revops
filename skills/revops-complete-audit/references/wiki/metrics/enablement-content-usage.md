---
type: Metric
title: "Enablement content usage"
description: "How much of the enablement library reps actually use, and on which deals: opens of playbooks, SOPs and battlecards by rep, page and open opportunity."
status: stable
tags: [enablement, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.revops-operating-system.enablement_content_usage
x-revops-synonyms: ["content adoption"]
x-revops-hint: "Deal-level use: opportunities where a rep opened relevant content tied to the deal / opportunities with such content available; leave out opens by content owners and enablement staff, one open per person per day."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: none, grain: opportunity, excludes: [internal_activity], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: crayon24, resource: /sources/crayon-ci-2024.md }
  - { id: crayon26, resource: /sources/crayon-market-intelligence-2026.md }
  - { id: sfsos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: crayon25, resource: /sources/crayon-state-of-ci-2025.md }
  - { id: sfagent, resource: /sources/salesforce-agentforce-first-year-2025.md }
  - { id: sfsupport, resource: /sources/salesforce-agentforce-support-lessons-2025.md }
x-revops-relations:
  - { rel: measures, to: /connective/enablement-playbooks.md }
  - { rel: owned_by, to: /roles/enablement-manager.md, note: "at the operator's company enablement measured battlecard use" }
---

# Enablement content usage

## Definition

The share of enablement content that reps use, and the share of opportunities on which relevant
content was used. Content means playbooks, SOPs, situation guides, videos and battlecards, the kinds the
operator's team wrote down.[^operator]

## Formula

No source read defines this metric; the formulas and cadence below are this page's proposal.[^unsourced]

- **Deal-level use (preferred):** opportunities in the period where a rep opened a relevant page (for
  example, the battlecard for the competitor recorded on the deal) ÷ opportunities in the period with
  such a page available. This needs content opened from the opportunity or tagged to it; page views
  alone can't do it.
- **Library coverage:** pages opened at least once in the last two quarters ÷ live pages.
- **Rep reach:** reps who opened any content in the month ÷ active reps, split by tenure so new hires
  show separately.
- **Exclusions:** opens by content owners and enablement staff; repeat opens by one person in a day
  count once.
- **Cadence:** monthly for reach and coverage; quarterly for deal-level use, alongside
  [Competitive win rate](competitive-win-rate.md).

## When and how it is measured

At the operator's company, enablement measured
battlecard use alongside win rates by competitor.[^operator]

## Benchmarks

No benchmark for usage levels was found. Related figures, all from vendor surveys:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Competitive-intelligence teams giving sellers battlecards | 78%; 59% maintain at least 10 | 2024; sample not stated | Crayon[^crayon24] | vendor survey |
| How battlecards are updated | ad hoc is the most common pattern, 41% | 2024; sample not stated | Crayon[^crayon24] | vendor survey |
| Teams spending significant time updating battlecards | about a third | 2025; 400+ responses | Crayon[^crayon25] | vendor survey |
| Teams enabling sales daily on competitors | linked with 84% higher self-rated competitive effectiveness (correlation) | 2025; 400+ responses | Crayon[^crayon25] | vendor survey |
| Teams tracking competitive-intelligence measures | 60.5%, up from 30% in 2022 | 2026; sample not stated | Crayon[^crayon26] | vendor survey |
| Sales tools per team | eight on average; 34% use one all-in-one platform; 42% of reps overwhelmed by too many tools | 2026 | Salesforce[^sfsos] | vendor survey |

## What good looks like

- Use is read next to outcomes such as competitive win rate, as a correlation to question, not proof.[^crayon26]
- Missing content is found from questions nobody could answer; Salesforce reviews conversations its support agent hands to a human to find knowledge gaps.[^sfsupport]
- Unused and duplicate pages are retired, not left beside the current version; at Salesforce, conflicting sources made agents invent answers.[^sfagent]
- **By company type:** companies running AI agents on their content need one current version per topic, because conflicting sources made Salesforce's agents invent answers.[^sfagent]

## Pitfalls

- **Use that doesn't show as opens:** pasted copies, content in other tools and answers AI agents give from the content never register as page opens, so opens undercount use.[^unsourced]
- **Use read as proof:** teams that track measures report better results, but that is a correlation.[^crayon26]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^crayon24]: Crayon, "State of competitive intelligence", 2024.
[^crayon26]: Crayon, "State of market intelligence", 2026.
[^sfsos]: Salesforce, "State of Sales", 7th edition, 2026.
[^crayon25]: Crayon, "2025 State of CI report", 2025 (400+ responses; vendor).
[^sfagent]: Salesforce, "From pilot to playbook: what we learned from our first year using Agentforce", 2025-09-18 (company account).
[^sfsupport]: Salesforce, "Agentforce customer support lessons learned", 2025-04-22 (company account).
