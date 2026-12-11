---
type: Role
title: Data scientist
description: "Where a data scientist sits relative to RevOps, what GTM models they build, and when one belongs inside the RevOps team."
status: stable
tags: [role, analytics, data]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
  - { id: oai, resource: /sources/openai-gtm-postings-2026.md }
  - { id: ramp, resource: /sources/ramp-postings-2026.md }
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: claygtm, resource: /sources/clay-gtm-engineering-2026.md }
  - { id: baincops, resource: /sources/bain-commercial-operations-2019.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: a16zrevops, resource: /sources/a16z-how-much-invest-revops-2025.md }
  - { id: iconiq, resource: /sources/iconiq-modern-gtm-org-2026.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "inside RevOps mainly at large companies; at the software and AI companies checked, data scientists sit in a central data org that RevOps partners with" }
  - { rel: applies_to, to: /segments/enterprise.md }
---

# Data scientist

## Summary

A data scientist builds models for the revenue team: scoring, propensity, forecasting and segmentation. Whether the role sits **inside** RevOps depends on company size.[^alex][^oai]

- **Large companies:** 81% have a dedicated data scientist in RevOps, in a survey of 130+ companies across 9+ industries, mostly over $1B revenue.[^alex]
- **Software and AI companies checked:** at OpenAI every data scientist title sits in the Data Science department, none in go-to-market or revenue operations; at Ramp, data scientists sit in Data.[^oai][^ramp] One AI lab puts a data engineer (not a scientist) inside its GTM systems team.[^anth]
- **Overlap:** one vendor says GTM engineers also do data modelling such as propensity and ICP scores.[^claygtm]
- **Verdict on the maintainer's hypothesis: conditional.** Plan to partner with a central data team unless the company is large; see [the hypothesis check](../connective/revops-team-design.md#the-hypothesis-check).
- Bain counts advanced analytics and data mining among commercial operations capabilities.[^baincops]

## Responsibilities

- **Lead and account scoring:** in the operator's team RevOps owned the scoring model, sometimes with data scientists or engineers, and recalibrated it against closed-won deals.[^operator] See [Marketing](../areas/marketing.md) and [Stale scoring model](../failure-modes/stale-scoring-model.md).
- **Health scores:** checking scores and weights against actual churn, as the operator's teams did.[^operator] See [Health score churn lift](../metrics/health-score-churn-lift.md).
- **Forecast models** alongside the judgement forecast; see [Revenue forecasting](../connective/revenue-forecasting.md).[^unsourced]
- **AI-generated attributes:** one AI lab's GTM data role builds entity resolution, a canonical attribute layer and AI-generated scores, with Sales Strategy and Ops, Finance, Data Science and central data engineering.[^anth]

## Skills and tools

- Statistics and machine learning; SQL and Python; working with a warehouse and the CRM.[^unsourced]
- Enough GTM knowledge to know when a score changes a rep's behaviour.[^unsourced]

## When to hire

- **Inside RevOps:** mainly at large companies.[^alex] One investor framework names an analytics and data director as a first critical hire at 51–150 AEs (no sample).[^a16zrevops]
- **Before that:** borrow from a central data team, as at OpenAI and Ramp.[^oai][^ramp]
- **Data first:** a scientist without clean data has nothing to model; fund data foundations first, as one AI lab does in its GTM systems team.[^anth]
- A predictive score needs enough closed deals to learn from; in the operator's view, simple fit tiers come first.[^operator]

## How the role is measured

- Whether scores separate outcomes: [Health score churn lift](../metrics/health-score-churn-lift.md) and conversion by score band.[^operator]
- [Forecast accuracy](../metrics/forecast-accuracy.md) of model forecasts against the judgement call.[^unsourced]

## Variations by company type

- **Large, multi-industry:** dedicated inside RevOps (81%).[^alex]
- **Software and AI:** in a central data org that GTM partners with.[^oai][^ramp]
- **Early stage:** no opened source shows the role inside RevOps; scoring stays rules-based.[^operator]
- **Usage-based:** consumption data makes usage models more valuable; about 30% of RevOps time goes on data and reporting at consumption-priced companies.[^iconiq]

[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
[^oai]: OpenAI careers, GTM operations postings, read 2026-12-11. Postings expire; presence only.
[^ramp]: Ramp careers, postings, read 2026-12-11. Presence only.
[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
[^claygtm]: Clay, "GTM engineering", 2026-04-21. Vendor.
[^baincops]: Bain & Company, "Sales operations is dead. Long live commercial operations", 2019-05-03.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^a16zrevops]: a16z, "How much should I invest in RevOps?", 2025-02-18. Investor framework; no sample given.
[^iconiq]: ICONIQ, "Building the modern GTM org", 2026. Survey of 150+ B2B software GTM leaders.
