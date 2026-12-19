---
type: Metric
title: "Stakeholders per opportunity"
description: "How many buyer-side contacts are engaged on an open opportunity, and whether a decision-maker is among them by an early stage."
status: stable
tags: [pipeline, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.stakeholders_per_opportunity
x-revops-synonyms: ["buying group size"]
x-revops-hint: "Count only buyer contacts with a logged meeting or reply, not contacts merely added, per open opportunity by stage; the early decision-maker rate uses opportunities that reached stage 2 as its base."
x-revops-spec: { kind: count, unit: count, aggregation: mean, window: point_in_time, cohort: active_at_date, grain: opportunity, splits: [stage, deal_type], direction: higher_better }
sources:
  - { id: ebsta25, resource: /sources/ebsta-pavilion-2025.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: grosser, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/sales.md }
  - { rel: leading_indicator_of, to: /metrics/opportunity-win-rate.md, note: "decision-maker engagement in early stages goes with higher win rates in vendor data" }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "weekly deal reviews" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "builds the contact-role fields and report" }
---

# Stakeholders per opportunity

## Definition

The number of distinct buyer-side people engaged on an opportunity, and whether at least one of them is a decision-maker. "Engaged" means they attended a meeting or replied, not only that they were added as a contact.[^unsourced]

## Formula

- **Stakeholders per opportunity** = distinct buyer contacts with a logged meeting or reply ÷ open opportunities, by stage.[^unsourced]
- **Early decision-maker rate** = opportunities with a decision-maker engaged by the end of stage 2 ÷ opportunities that reached stage 2. The vendor data below uses the same two-stage cut.[^ebsta25]
- Report new business and expansion apart.[^ebsta25]

## When and how it is measured

Weekly in deal reviews for late-stage deals, and quarterly as a trend, from contact roles and activity capture.[^unsourced] At one operator's company, the value stage couldn't be left without an executive backer and an internal advocate linked as contacts.[^operator]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Mixed B2B, new business | about 8 stakeholders per deal | 2025 report, mostly 2024 data; 655,000 opportunities | [^ebsta25] | vendor |
| Mixed B2B, expansion | about 5 stakeholders per deal | same | [^ebsta25] | vendor |
| Decision-makers engaged in the first two stages | win rates about 55% higher | same | [^ebsta25] | vendor |
| Decision-maker relationship score above 40 (vendor's own score) | win rate up 400% (relative, as stated) | same | [^ebstagtm] | vendor |

All four are correlations in one vendor's customer data: large, healthy deals attract more stakeholders, so adding names alone may not lift win rates.[^ebsta25]

## What good looks like

- Every opportunity past the value stage has a decision-maker and a champion linked and engaged.[^operator][^ebsta25]
- Decision-makers are engaged in the first two stages, not first met at negotiation.[^ebsta25]
- Before procurement, the seller knows who signs: for example the CFO, legal, the business-unit head or procurement.[^abel]
- Technical deals also have the buyer's technical stakeholders, including security, engaged before the commercial offer.[^gitwin]
- Lost deals are checked for a missing economic buyer; one company runs agents over calls and email to find that cause.[^grosser]

## Pitfalls

- Counting contacts added in the CRM rather than people engaged inflates the number.[^unsourced]

[^ebsta25]: Ebsta and Pavilion, GTM Benchmarks 2025, 655,000 opportunities worth $48B plus 2,000+ sales leaders surveyed (vendor).
[^ebstagtm]: Ebsta and Pavilion, GTM Benchmarks 2025, same report (vendor; relative percentages).
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^abel]: Lenny's Podcast, "The ultimate guide to founder-led sales", with Jen Abel, 2024-11-24 (self-reported from client work).
[^grosser]: Lenny's Podcast, "What world-class GTM looks like in 2026", with Jeanne DeWitt Grosser, 2025-11-30 (self-reported).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
