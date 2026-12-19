---
type: Metric
title: "Metric definition coverage"
description: "Share of the metrics shown on leadership dashboards and decks that have one written definition with a formula, a source and a named owner."
status: stable
tags: [reporting, operations]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.revops-operating-system.metric_definition_coverage
x-revops-synonyms: []
x-revops-hint: "Distinct metrics in the latest cycle's leadership and board decks with a full dictionary entry (formula, inclusions, exclusions, source, owner) / distinct metrics shown; one metric under two names counts twice."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: quarter, cohort: none, grain: metric, excludes: [], direction: higher_better }
sources:
  - { id: gitlabkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: a16z, resource: /sources/a16z-16-metrics-2015.md }
  - { id: dbtsl, resource: /sources/dbt-semantic-layer-docs.md }
  - { id: kderail, resource: /sources/kellblog-win-rates-derails.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: benchmarkit, resource: /sources/benchmarkit-2025.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "keeps the metric dictionary; analytics engineer where a semantic layer exists" }
---

# Metric definition coverage

## Definition

Of the metrics that appear on leadership dashboards, all-hands decks and board decks, the share
that have one written definition naming the formula, what is included and excluded, the source
system and an owner. This metric is the wiki's own proposal; no source read measures it.[^unsourced]
It turns one public company's rule into a number: each KPI definition names its source and
formula and sits with the team that owns it.[^gitlabkpi]

## Formula

- **Numerator:** distinct metrics shown in the period's leadership dashboards and decks that have a
  dictionary entry with formula, inclusions and exclusions, source and owner.
- **Denominator:** distinct metrics shown in those dashboards and decks.
- **Window:** the latest board or quarterly cycle.
- **Exclusions:** none. A metric shown under two names counts twice until the names are merged.

## When and how it is measured

Each quarter, before the board deck is finalised: list every metric in the decks and check it
against the dictionary. Where metrics are defined once in a semantic layer that every tool queries,
the dictionary and the code are the same thing, so coverage can be read from the project.[^dbtsl]

## Benchmarks

None found. No source read reports how many companies keep a metric dictionary or how complete it is.

## What good looks like

- Every metric in the board and all-hands decks has an entry with formula, source and owner.[^gitlabkpi]
- Variants have their own names and entries, such as narrow and broad win rate.[^kderail]
- Bookings, ARR and revenue have separate entries.[^a16z]
- Dashboards and AI tools read the governed definition, not raw tables.[^dbtsl]

## Pitfalls

- **Same name, different formula outside the company:** two retention surveys report different
  median gross retention (91% and 88%) from different samples, and one vendor benchmark doesn't
  define win rate at all, so a matching name doesn't mean a comparable number.[^saascap][^benchmarkit][^ebsta]
- **An entry nobody uses:** coverage can be complete while reports still compute their own
  numbers. See [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md).

[^gitlabkpi]: GitLab Handbook, "Company KPIs", modified 2026-09-24.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks", 2025.
[^a16z]: a16z, "16 startup metrics", 2015-08-21.
[^dbtsl]: dbt Labs, "dbt Semantic Layer" documentation, 2026-09-29 (vendor documentation).
[^kderail]: Kellogg, "Win rates, close rates and milestone vs. cohort analysis", Kellblog, 2017-11-09.
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09.
[^benchmarkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
