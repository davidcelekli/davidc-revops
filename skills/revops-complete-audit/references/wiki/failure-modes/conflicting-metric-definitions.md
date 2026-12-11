---
type: Failure Mode
title: "Conflicting metric definitions"
description: "The same metric name means different things in different teams, reports or decks, so the numbers disagree and meetings argue about whose number is right."
status: stable
tags: [reporting, operations]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: gitlabkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: gitlabsup, resource: /sources/gitlab-support-performance-indicators.md }
  - { id: a16z, resource: /sources/a16z-16-metrics-2015.md }
  - { id: a16zmore, resource: /sources/a16z-16-more-metrics-2015.md }
  - { id: gongwr, resource: /sources/gong-win-rate-definition.md }
  - { id: dream, resource: /sources/dreamdata-win-rate.md }
  - { id: kderail, resource: /sources/kellblog-win-rates-derails.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: benchmarkit, resource: /sources/benchmarkit-2025.md }
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: forr, resource: /sources/forrester-demand-waterfall-2018.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: stripe, resource: /sources/stripe-billing-analytics.md }
  - { id: dbtsl, resource: /sources/dbt-semantic-layer-docs.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: contrary, resource: /sources/contrary-cutting-edges-2026.md }
  - { id: visible, resource: /sources/visible-yc-investor-updates.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /connective/reporting-dashboards.md }
  - { rel: signalled_by, to: /metrics/metric-definition-coverage.md }
  - { rel: fix_verified_by, to: /metrics/metric-definition-coverage.md }
---

# Conflicting metric definitions

## What happens

Sales, marketing, customer success and finance each report a metric with the same name but
compute it differently, so meetings spend their time reconciling numbers instead of deciding.[^unsourced]
The differences are real, because reputable sources themselves disagree:

- **Win rate:** one vendor counts won ÷ (won + lost) and says nothing about no-decision deals;[^gongwr]
  another counts a no-decision close as a loss and asks that a rate dropping it be labelled
  narrower.[^dream] A practitioner's example gives 66% one way and 4% the other for the same
  deals.[^kderail] See [Win rate without a definition](undefined-win-rate.md).
- **Revenue:** bookings are not revenue, and ARR leaves out one-time, services and variable usage fees.[^a16z][^a16zmore]
- **Retention:** gross and net churn are separate metrics;[^a16z] one survey measures net retention
  on a one-year cohort,[^saascap] Snowflake over a trailing two-year window,[^snowflake] and one
  practitioner measures churn against ARR up for renewal.[^kboard]
- **Funnel stages:** marketing and sales need agreed definitions of an MQL and a sales-accepted lead.[^forr]
- **Same metric, two tools:** one public company logged a gap between its ticketing tool's SLA data
  and its BI data;[^gitlabsup] one billing tool's charts and reports use different time zones, so
  monthly totals may not match.[^stripe]

## Signal

- Two dashboards or decks show different values for the same metric and period.[^gitlabsup]
- Nobody can say where a metric's definition is written or who owns it, against the rule one
  public company sets that each KPI names its source, formula and owning team.[^gitlabkpi]
- A benchmark is compared with an internal number without checking the formula; one vendor
  benchmark doesn't define win rate at all.[^ebsta]
- [Metric definition coverage](../metrics/metric-definition-coverage.md) is low.

## How to check

Ask RPT-Q02 and RPT-Q03. Take the top ten metrics in the latest board or all-hands deck and ask for
each one's written formula, source system and owner.[^gitlabkpi] Then rebuild one from the CRM and
compare. Measure [metric definition coverage](../metrics/metric-definition-coverage.md).

## Fix

- **One entry per metric:** name, formula, inclusions and exclusions, window, source and owner, kept
  with the owning team.[^gitlabkpi] The [GTM data dictionary](../templates/gtm-data-dictionary.md)
  template holds this.
- **Name the variants:** "win rate, excluding no-decision" and "broad win rate" are two entries,
  not one name with two meanings.[^dream][^kderail]
- **Compute once:** define metrics in one layer that every dashboard and AI tool queries, so a change
  reaches all of them.[^dbtsl] See [Decks built by hand](decks-built-by-hand.md).
- **Same set every time:** send the same defined metrics to investors every month.[^visible]
- **Same definitions in every review:** common practice, as the operator described it, is to use
  the same definitions across teams in month-end and quarterly reviews.[^operator]
- **Owner and snag:** RevOps usually keeps the dictionary and finance signs off revenue and
  retention; teams tend to defend the version that flatters them, so agree a definition before its
  number is shown. Both are the wiki's reasoning.[^unsourced]

## How to verify the fix

Every metric in the board and all-hands decks links to one entry with a named owner, and the same
metric pulled from two dashboards for the same period gives the same value.[^gitlabkpi][^dbtsl]

## What good looks like

- A metric dictionary exists, and each entry names a formula, a source and an owner.[^gitlabkpi]
- Variants carry different names, such as narrow and broad win rate.[^kderail]
- Bookings, ARR and revenue are separate numbers.[^a16z]
- Gross and net retention are both shown, each with its cohort rule.[^a16z][^saascap]
- **By company type:** Usage-based companies state how consumption counts, since revenue follows
  consumption, not contract timing.[^snowflake] AI-native companies keep live, paying ARR apart from
  signed-not-live contracts and pilots.[^contrary]

## Varies by segment

Benchmarks differ by sample: two retention surveys report median gross retention of 91% and 88%.[^saascap][^benchmarkit]
Usage-priced and AI-native companies are most exposed, for the reasons above.[^snowflake][^contrary]

[^gitlabkpi]: GitLab Handbook, "Company KPIs", modified 2026-09-24.
[^gitlabsup]: GitLab Handbook, "Customer Support Department Performance Indicators", modified 2023-12-15.
[^a16z]: a16z, "16 startup metrics", 2015-08-21.
[^a16zmore]: a16z, "16 more startup metrics", 2015-09-23.
[^gongwr]: Gong, "Win rates and win/loss analytics", undated.
[^dream]: Dreamdata, "How to calculate and improve your B2B win rate", 2026-10-30.
[^kderail]: Kellogg, "Win rates, close rates and milestone vs. cohort analysis", Kellblog, 2017-11-09.
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09.
[^benchmarkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^kboard]: Kellogg, "The first three slides of a SaaS board deck", Kellblog, 2020-05-10.
[^forr]: Forrester, "The Demand Waterfall: what sales operations needs to know", 2018-05-17.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks", 2025.
[^stripe]: Stripe Docs, "Billing analytics", undated (vendor documentation).
[^dbtsl]: dbt Labs, "dbt Semantic Layer" documentation, 2026-09-29 (vendor documentation).
[^snowflake]: Snowflake, 10-K for fiscal 2026, 2026-03-20.
[^contrary]: Contrary Research, "Cutting edges 2026", 2026-11.
[^visible]: Visible.vc (vendor), summarising YC's Aaron Harris on investor updates, 2019, updated 2025.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
