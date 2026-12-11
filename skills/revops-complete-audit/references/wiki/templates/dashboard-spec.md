---
type: Template
title: "Dashboard spec"
description: "A one-page spec to write before building any dashboard: the question, audience, metric definitions, filters, chart choices, refresh, owner and retirement rule."
status: stable
tags: [template, reporting, dashboards]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: gitlabkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: gitcsdash, resource: /sources/gitlab-cs-monthly-metrics-dashboard.md }
  - { id: dbtsl, resource: /sources/dbt-semantic-layer-docs.md }
  - { id: few, resource: /sources/few-bullet-graph-spec-2013.md }
  - { id: ft, resource: /sources/ft-visual-vocabulary.md }
  - { id: sfdash, resource: /sources/salesforce-sales-management-dashboards.md }
  - { id: battery, resource: /sources/battery-dashboards-board-2023.md }
x-revops-relations:
  - { rel: implements, to: /connective/reporting-dashboards.md }
  - { rel: implements, to: /failure-modes/conflicting-metric-definitions.md }
  - { rel: implements, to: /failure-modes/decks-built-by-hand.md }
  - { rel: implements, to: /metrics/metric-definition-coverage.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "an analytics engineer owns the models underneath in warehouse-based set-ups" }
---

# Dashboard spec

## Purpose

Most dashboards that go unused were built without a question. This spec makes the builder write down the question, the audience and the exact metric definitions before building. The catalogue of dashboards by team, and the rules on one definition per metric, live on [Reporting and dashboards](../connective/reporting-dashboards.md); this page is the form to fill for each one.

## Template

### 1. Header

| Item | Value |
|---|---|
| Dashboard name | |
| Question it answers (one sentence) | for example "Do we have enough pipeline to hit next quarter's new ARR target?" |
| Decision it supports | for example "whether to add an outbound campaign" |
| Primary audience | role and meeting where it is used |
| Meeting or cadence | for example the weekly forecast call, the monthly CS review |
| Owner (builds and fixes it) | |
| Business owner (signs off the definitions) | |
| Looks forward or back | weekly dashboards look forward; board reporting looks back[^battery] |
| Actuals, forecast or both | keep actuals and forecast distinct and compare them |

A published example: GitLab's CS monthly metrics dashboard was built for CS leaders' monthly business reviews, reports actuals only, keeps forecasts on a separate dashboard, and is not used for compensation.[^gitcsdash]

### 2. Metrics

One row per metric. The definition is a link, never a copy.

| Metric | Definition link | Grain | Window | Comparison | Source table or report | Owner |
|---|---|---|---|---|---|---|
| | metrics page or semantic-layer name | account, opportunity, month | QTD, trailing 12 months | target, last period, last year | | |

Rules:

- Every metric names its canonical source and formula, and the team that owns it. GitLab requires this for every KPI.[^gitlabkpi]
- Where a warehouse is used, define metrics once in a semantic layer so changes reach every tool; dbt's semantic layer is one example.[^dbtsl]
- SQL for common revenue metrics is in [Revenue metrics in SQL](revenue-metrics-sql.md).

### 3. Filters and cuts

| Filter | Values | Default |
|---|---|---|
| Period | | current quarter |
| Segment | | all |
| Region or territory | | all |
| Team or manager | | viewer's own team |
| Opportunity type | new business, expansion, renewal | all, shown separately |

### 4. Layout and charts

| Position | Element | Chart type | Why |
|---|---|---|---|
| Top left | headline number against target | bullet graph or single number with target | one measure against one or two comparisons, with three qualitative ranges[^few] |
| Top row | 3–5 key numbers | numbers with change since last period | |
| Middle | trend | line chart | lines are the standard for change over time[^ft] |
| Middle | movement | waterfall | for part-to-whole with negative parts, such as an ARR bridge[^ft] |
| Bottom | detail | table with drill-down to records | so people can act on named deals or accounts |

Columns showing magnitude start at zero.[^ft] Avoid gauges; bullet graphs read faster and take less space.[^few]

### 5. Operations

| Item | Value |
|---|---|
| Refresh | for example hourly, daily at 06:00, or live |
| Data freshness shown on the dashboard | yes; show the "data as of" time |
| Data quality checks behind it | for example opportunities missing amount or close date |
| Access | who can view, who can edit |
| Review date | every ___ months, or when the definitions change |
| Retirement rule | archive if not viewed for ___ days |

### 6. Sign-off

- [ ] Business owner agrees the definitions.
- [ ] Numbers reconciled to one other source (finance close, CRM report) for one past period.
- [ ] Listed in the dashboard catalogue.

## How to adapt

- **CRM-only reporting:** start from a standard set. One vendor's list covers state of the business, pipeline generation, activity, open pipeline, forecast, a CRM hygiene view and a rep report card.[^sfdash] Write a spec for each anyway.
- **Warehouse and BI tool:** the definition link points to the model or semantic layer, and the owner of the model is named.
- **Board and all-hands decks:** build the deck from one dashboard, not by hand. See the [board and all-hands deck outline](board-and-all-hands-deck-outline.md).
- **Small company:** one page with ten numbers and their definitions beats ten dashboards.

## Pitfalls

- A dashboard per request, each with its own version of pipeline or ARR. See [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md).
- No owner, so broken filters stay broken and trust drains away.
- Forecast and actuals mixed on one chart without labels.
- No "data as of" time, so people argue about stale numbers.
- Without a hygiene view, every other dashboard is unreliable; one vendor calls it the dashboard the others depend on.[^sfdash]

[^gitlabkpi]: GitLab Handbook, company KPIs.
[^gitcsdash]: GitLab Handbook, Customer Success Monthly Metrics Dashboard.
[^dbtsl]: dbt Labs, dbt Semantic Layer documentation.
[^few]: Stephen Few, bullet graph design specification, 2013.
[^ft]: Financial Times, Visual Vocabulary.
[^sfdash]: Salesforce, 7 sales management dashboards.
[^battery]: Battery Ventures, must-have dashboards and board slides for Series B companies, 2023.
