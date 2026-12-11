---
type: Role
title: Sales operations
description: "What sales operations owns, when to make the first sales ops hire, and how the role is measured."
status: stable
tags: [role, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: saastrops, resource: /sources/saastr-first-sales-ops-hire.md }
  - { id: glsops, resource: /sources/gitlab-sales-operations-job-family.md }
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: santa, resource: /sources/usergems-santa-elena-revops.md }
  - { id: saastr100, resource: /sources/saastr-first-100-hires.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: rwiz, resource: /sources/revenue-wizards-revops-2025.md }
  - { id: glfam, resource: /sources/gitlab-sales-job-families.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "or to the CRO or head of sales where there is no RevOps leader; at one public company the senior director reports to the VP of field operations" }
---

# Sales operations

## Summary

Sales operations runs the sales team's process, data, territories and reporting, and is usually the first operations hire in a B2B company.[^saastrops][^glsops]

- **First hire:** with capital, at one sales manager plus 4 reps; at minimum by 8 reps, when the team splits into teams.[^saastrops]
- **Scope at one public company:** analysts keep Salesforce data clean, handle access, carve territories in annual planning, build dashboards and document policy; the senior director runs quote-to-cash, deal desk and forecasting.[^glsops]
- **Ratio:** in large companies, 1 sales ops person per 8.7 sellers in XaaS and 12.9 in manufacturing (survey, channel sellers included).[^alex]
- **Measured on** bookings against plan above 1 and win rate above 30% in that company's job family.[^glsops]
- In a cross-functional RevOps team, sales ops is one sub-team: 5 of about 35 at one scaled company.[^workato]

## Responsibilities

- **CRM data integrity and access** for the sales team.[^glsops] Data quality detail is on [Data model](../connective/data-model.md).
- **Territories and annual planning:** carving territories and supporting quota setting.[^glsops] See [ICP, segmentation and territories](../connective/icp-segmentation-territories.md) and [Planning and quotas](../connective/gtm-planning-quotas.md).
- **Dashboards and reporting** for sales leaders, and policy documentation.[^glsops] See [Reporting and dashboards](../connective/reporting-dashboards.md).
- **Forecasting and pipeline process** at senior level.[^glsops] See [Pipeline management](../connective/pipeline-management.md) and [Revenue forecasting](../connective/revenue-forecasting.md).
- **Quote-to-cash and deal desk** at senior level, at one public company.[^glsops] See [Deal desk](deal-desk.md).
- **Tool vendors:** senior analysts manage sales tool vendors, renewals and access.[^glsops]
- **Comp design** with sales strategy, Finance and HR, and the data governance model, at director level.[^glsops]
- **Channel and partner operations** as specialties.[^glsops]

## Skills and tools

- CRM administration and reporting; territory and capacity modelling in spreadsheets or planning tools.[^glsops]
- The habit of documenting policies so rules don't live in people's heads.[^glsops]
- At early stage the role overlaps with [CRM administrator](crm-administrator.md) and [RevOps analyst](revops-analyst.md); one person often holds all three.[^santa]

## When to hire

- With capital, at one manager plus 4 reps; at minimum by 8 reps.[^saastrops]
- An old rule: a director of sales ops once the company adds more than 1–2 reps a quarter.[^saastrops]
- At about $10M ARR, a VP or director of sales ops plus at least one analyst.[^saastr100]
- Ratios and sizing factors are on [RevOps team design](../connective/revops-team-design.md#hiring-order-and-triggers).

## How the role is measured

- Bookings against plan above 1 and win rate above 30%, at one public company's job family.[^glsops]
- [Forecast accuracy](../metrics/forecast-accuracy.md) and [Stage field completeness](../metrics/stage-field-completeness.md) for the processes it runs.[^unsourced]
- [Territory potential balance](../metrics/territory-potential-balance.md) after planning.[^unsourced]

## Variations by company type

- **Early stage:** one generalist; the title may be RevOps rather than sales ops.[^rwiz][^santa]
- **Scaled:** a sub-team inside unified GTM operations.[^workato]
- **Public, sales-led:** a job family from associate to senior director, with separate systems, analytics, deal desk, commissions and enablement families.[^glsops][^glfam]
- **Standalone or merged:** 53% of large companies still run standalone sales, marketing and service ops.[^alex]

[^saastrops]: SaaStr, "When should you make your first sales ops hire?", undated. Practitioner.
[^glsops]: GitLab Handbook, "Sales Operations" job family, 2026-10-30.
[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
[^workato]: RevOps FM ep. 36, Cody Guymon (Workato), 2024-06-10. One company, self-reported.
[^santa]: UserGems podcast, Rosalyn Santa Elena on the first 100 days of RevOps, undated. Practitioner.
[^saastr100]: SaaStr, "What your first 100 hires will look like", undated. Practitioner.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^rwiz]: Revenue Wizards, "RevOps in 2025", 2025-02-03. Self-selected survey of 180 RevOps professionals.
[^glfam]: GitLab Handbook, "Sales job families", 2026-03-04.
