---
type: Role
title: Analytics engineer
description: "What an analytics or GTM data engineer does for RevOps: warehouse models, metric definitions and data foundations. Thin evidence."
status: stable
tags: [role, analytics, data]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: dbtsl, resource: /sources/dbt-semantic-layer-docs.md }
  - { id: a16zrevops, resource: /sources/a16z-how-much-invest-revops-2025.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: iconiq, resource: /sources/iconiq-modern-gtm-org-2026.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "or to a central data team; one AI lab places a GTM data engineer inside GTM systems" }
---

# Analytics engineer

## Summary

An analytics engineer (or GTM data engineer) builds the tested data models in the warehouse that RevOps reports and models read from: clean accounts, one definition per metric, and joins between CRM, billing and product data.[^anth][^dbtsl]

- **Evidence is thin.** The only opened GTM example is one AI lab's "Data Foundations" engineer on its GTM systems team, building entity resolution, a canonical attribute layer and AI-generated scores.[^anth]
- **Why it matters:** a semantic layer defines each metric once and every downstream tool, including AI tools, reads the same definition.[^dbtsl] That is the fix for [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md).
- **Related:** one investor framework names an analytics and data director as a first critical hire at 51–150 AEs (no sample).[^a16zrevops]
- No opened source measures how common the role is inside RevOps.

## Responsibilities

- **Entity resolution and a canonical attribute layer** for accounts and contacts.[^anth] See [Data model](../connective/data-model.md).
- **Metric definitions in code,** queried by BI and AI tools.[^dbtsl] See [Reporting and dashboards](../connective/reporting-dashboards.md).
- **Joins across systems:** CRM, billing, product usage and support, so revenue and retention reconcile.[^unsourced]
- **Tests and change control** for models, like CRM changes on [Systems](../connective/systems.md).[^unsourced]

## Skills and tools

- SQL, a transformation tool such as dbt, version control and tests.[^dbtsl]
- Partnering with central data engineering, data science, Finance and sales strategy.[^anth]

## When to hire

- No source gives a trigger. Reasoning: when reports across CRM, billing and product disagree, or AI tools need governed data, and the central data team can't prioritise GTM.[^unsourced]
- Usage-priced companies spend about 30% of RevOps time on data and reporting, which argues for earlier data roles.[^iconiq]

## How the role is measured

- [Metric definition coverage](../metrics/metric-definition-coverage.md) and [Duplicate record rate](../metrics/duplicate-record-rate.md).
- Model test failures and freshness; no published benchmark.[^unsourced]

## Variations by company type

- **AI labs:** inside GTM systems at one lab.[^anth]
- **Software companies at scale:** no opened source shows where the role sits beyond the one lab.
- **Early stage:** the RevOps analyst or a contractor covers it.[^unsourced]

[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
[^dbtsl]: dbt Labs, "dbt Semantic Layer" documentation, undated.
[^a16zrevops]: a16z, "How much should I invest in RevOps?", 2025-02-18. Investor framework; no sample given.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^iconiq]: ICONIQ, "Building the modern GTM org", 2026. Survey of 150+ B2B software GTM leaders.
