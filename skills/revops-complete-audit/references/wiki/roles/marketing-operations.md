---
type: Role
title: Marketing operations
description: "What marketing operations owns, how it relates to RevOps, when to hire it and how it is measured. Thin evidence on staffing."
status: stable
tags: [role, marketing]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: glmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "in a unified RevOps team; standalone marketing ops usually reports to the head of marketing" }
---

# Marketing operations

## Summary

Marketing operations runs the systems, data and processes behind demand generation: the marketing automation platform, lead capture and imports, and the change control around them, as at one public company.[^glmops]

- **Often still standalone:** 53% of large companies run standalone marketing, sales and service ops rather than one cross-functional RevOps team.[^alex]
- **In a unified team:** one scaled company ran marketing ops as a sub-team of about 5 inside about 35 GTM operations staff.[^workato]
- **Ownership split:** in the operator's experience marketing and RevOps built the scoring model together, RevOps tested and recalibrated it, and RevOps built the dashboards for every team, including marketing.[^operator]
- **Change control applies:** under financial controls, any production marketing automation change needs a change record first, at one public company.[^glmops]
- **Evidence gap:** no opened source covers marketing ops staffing or ratios in software companies.

## Responsibilities

- **Marketing automation and lead capture:** forms, imports, enrichment, required fields such as lead source; one public company enforces lead source with a validation rule on import.[^glmops]
- **Lifecycle and scoring inputs:** the fit and engagement data behind the MAL and MQL stages; in the operator's experience RevOps tested and recalibrated the scoring model.[^operator] The stage model is on [Lead lifecycle](../connective/lead-lifecycle.md).
- **Attribution and channel reporting:** pipeline and wins by source and channel; in the operator's team RevOps built these dashboards.[^operator] See [Reporting and dashboards](../connective/reporting-dashboards.md) and [Sourced pipeline share](../metrics/sourced-pipeline-share.md).
- **Routing handoffs** to SDRs and AEs; in the operator's team RevOps built lead routing.[^operator] The SLA lives on [Lead lifecycle](../connective/lead-lifecycle.md).
- The area is on [Marketing](../areas/marketing.md).

## Skills and tools

- A marketing automation platform and the CRM; data imports and enrichment.[^glmops]
- Change control for automations, as for the CRM.[^glmops]
- Digital and analytics skills: 81% of large companies have a dedicated digital marketing or social media analyst.[^alex]

## When to hire

- No source gives a threshold. Reasoning: when marketing runs enough programmes that lead capture, scoring and attribution need a full-time owner; before that, the first RevOps generalist holds it.[^unsourced]

## How the role is measured

- [MQL acceptance rate](../metrics/mql-acceptance-rate.md): in the operator's experience sales should accept roughly 70% or more of MQLs.[^operator]
- [Duplicate record rate](../metrics/duplicate-record-rate.md) from forms and imports, and [Unassigned lead rate](../metrics/unassigned-lead-rate.md).
- See [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md).

## Variations by company type

- **Large companies:** often standalone (53%).[^alex]
- **Scaled private:** a sub-team inside GTM operations.[^workato]
- **Audited:** recorded changes to production automations.[^glmops]
- **Product-led and usage-based:** product signals feed the CRM; at one usage-priced company the product team reported self-serve revenue separately while usage signals still reached the rep.[^operator]

[^glmops]: GitLab Handbook, "Marketing operations" (automation change management), 2026-11-04.
[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
[^workato]: RevOps FM ep. 36, Cody Guymon (Workato), 2024-06-10. One company, self-reported.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
