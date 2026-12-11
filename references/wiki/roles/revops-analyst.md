---
type: Role
title: RevOps analyst
description: "What a RevOps or sales analytics analyst owns, when to hire one and how the role is measured."
status: stable
tags: [role, analytics]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
  - { id: saastr100, resource: /sources/saastr-first-100-hires.md }
  - { id: coopgtme, resource: /sources/revopscoop-podcast-gtm-engineer-2026.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: glfam, resource: /sources/gitlab-sales-job-families.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: bainrs, resource: /sources/bain-rosetta-stone-2019.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: iconiq, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: santa, resource: /sources/usergems-santa-elena-revops.md }
  - { id: rwiz, resource: /sources/revenue-wizards-revops-2025.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "or to the head of sales ops; some companies place a CS analyst under the VP of CS" }
---

# RevOps analyst

## Summary

The RevOps analyst turns CRM, billing and product data into the reports, forecasts and analyses the revenue team runs on. Of the six roles in the maintainer's hypothesis, it is the most consistently present in the evidence.[^alex][^saastr100]

- **Prevalence:** 86% of large companies with dedicated RevOps roles have a reporting and analytics specialist (survey, mostly over $1B revenue).[^alex]
- **When:** at about $10M ARR, a sales ops lead plus at least one analyst; customer success adds an analyst too.[^saastr100]
- **Practitioner advice:** hire a cross-functional analyst who can connect marketing, sales and CS metrics before functional specialists.[^coopgtme]
- **Scope:** analytics and reporting is owned by RevOps in 55% of large companies.[^alex] One scaled company ran a GTM analytics team of 3, growing to 4–5.[^workato]
- The maintainer's "business analyst" largely maps here or to [Business systems analyst](business-systems-analyst.md).[^anth][^glfam]

## Responsibilities

- **Dashboards for every team,** plus hygiene dashboards for missing fields and duplicates; in the operator's team RevOps built both.[^operator] See [Reporting and dashboards](../connective/reporting-dashboards.md).
- **Forecast support:** pipeline and forecast support is one of Bain's five table-stakes commercial capabilities.[^bainrs] See [Revenue forecasting](../connective/revenue-forecasting.md).
- **Metric definitions:** one owner for each number; see [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md).[^unsourced]
- **Planning analysis:** capacity, coverage and territory analysis for [Planning and quotas](../connective/gtm-planning-quotas.md); in the operator's team the headcount plan was built bottom-up from seller capacity.[^operator]
- **Ad hoc analysis** for leaders: win and loss, funnel conversion, cohort retention.[^unsourced]

## Skills and tools

- SQL and a BI tool; CRM reporting.[^unsourced]
- Business fluency across marketing, sales and CS metrics.[^coopgtme]
- At public-company scale the role splits into sales analytics, renewals operations analysts and data intelligence.[^glfam]

## When to hire

- At about $10M ARR, at least one analyst under the sales ops lead.[^saastr100]
- Before functional specialists, in one practitioner's view.[^coopgtme]
- Usage-priced companies spend about 30% of RevOps time on data and reporting, which argues for analytics earlier.[^iconiq]

## How the role is measured

No source sets targets for an analyst. Teams usually look at:[^unsourced]

- [Metric definition coverage](../metrics/metric-definition-coverage.md) and whether the reports are used.
- [Forecast accuracy](../metrics/forecast-accuracy.md), where the analyst builds the forecast model.
- Turnaround on analysis requests against the team's service levels.

## Variations by company type

- **Early stage:** combined with CRM admin and sales ops in one generalist.[^santa]
- **Scaled:** a GTM analytics and insights team.[^workato]
- **Public:** separate sales analytics and renewals operations analyst families.[^glfam]
- **Usage-based:** more time on usage and consumption data.[^iconiq]
- **AI-era:** 25% of RevOps teams use AI for reporting.[^rwiz]

[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
[^saastr100]: SaaStr, "What your first 100 hires will look like", undated. Practitioner.
[^coopgtme]: RevOps Co-op podcast, GTM engineer and RevOps hiring, 2026-08-06. Practitioner; show notes.
[^workato]: RevOps FM ep. 36, Cody Guymon (Workato), 2024-06-10. One company, self-reported.
[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
[^glfam]: GitLab Handbook, "Sales job families", 2026-03-04.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^bainrs]: Bain & Company, "The Rosetta Stone of commercial operations", 2019-11-13.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^iconiq]: ICONIQ, "Building the modern GTM org", 2026. Survey of 150+ B2B software GTM leaders.
[^santa]: UserGems podcast, Rosalyn Santa Elena on the first 100 days of RevOps, undated. Practitioner.
[^rwiz]: Revenue Wizards, "RevOps in 2025", 2025-02-03. Self-selected survey of 180 RevOps professionals.
