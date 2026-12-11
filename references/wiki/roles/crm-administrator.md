---
type: Role
title: CRM administrator
description: "What a CRM or Salesforce administrator owns, when to hire one, how the role splits at scale and how it is measured."
status: stable
tags: [role, systems]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: glfam, resource: /sources/gitlab-sales-job-families.md }
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
  - { id: glsys, resource: /sources/gitlab-sales-systems.md }
  - { id: coopgtme, resource: /sources/revopscoop-podcast-gtm-engineer-2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: glsops, resource: /sources/gitlab-sales-operations-job-family.md }
  - { id: glmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: santa, resource: /sources/usergems-santa-elena-revops.md }
  - { id: rcoopstate, resource: /sources/revops-coop-state-2025.md }
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "or to a manager of sales or business systems at scale; at one public company systems sit apart from sales operations" }
---

# CRM administrator

## Summary

The CRM administrator (Salesforce or HubSpot admin, business systems administrator) configures and maintains the CRM and its connected tools: objects, fields, automations, permissions and integrations.[^glfam][^alex]

- **Prevalence:** 76% of large companies have a dedicated tools admin, whose duties are software ownership, functionality, reporting and data integrity (survey, mostly over $1B revenue).[^alex]
- **At scale the role splits:** one public company runs separate business systems administrator, business systems engineer and architect, and sales systems manager families, all distinct from sales operations.[^glfam]
- **Change control:** every CRM change starts as a ticket, is tested in a sandbox and signed off by the business owner, and ships in a weekly release at that company.[^glsys]
- **Evolving into GTM engineering:** one practitioner describes the GTM engineer as an evolution of the Salesforce or HubSpot admin that adds business requirements and strategy.[^coopgtme]
- In the maintainer's hypothesis this role is **supported** by the evidence; see [the hypothesis check](../connective/revops-team-design.md#the-hypothesis-check).

## Responsibilities

- **Configuration:** objects, fields, page layouts, validation rules and permissions; packages and integrations.[^glfam] Field and object design is on [Data model](../connective/data-model.md).
- **Automations:** in the operator's team RevOps built routing, conditional fields, renewal creation and delivery records on closed won, tested each with a small canary group and then in full, and documented each one.[^operator] Change control is on [Systems](../connective/systems.md); see also [Automation changes made without testing](../failure-modes/untested-automation-changes.md).
- **Validation tiers:** hard blocks for stage entry and exit criteria, warnings for analytics fields, reports for patterns, in the operator's practice.[^operator]
- **Data quality:** with RevOps, a regular review of missing fields and duplicates.[^operator] See [Duplicate record rate](../metrics/duplicate-record-rate.md).
- **Access and licences:** user access requests and tool vendors, at analyst level in one public company's sales operations family.[^glsops]
- **Audit records:** under financial-control (SOX) rules, any change to a production automation needs a change record first, at one public company's marketing operations.[^glmops] Its sales systems label urgent out-of-cycle changes as emergencies for later compliance review.[^glsys]

## Skills and tools

- Admin certification-level knowledge of the CRM; declarative automation (flows, workflows).[^glfam]
- Engineers and architects at scale add code (Apex, Visualforce at one company).[^glfam]
- Testing discipline: sandbox, test as each user type, sign-off, release notes.[^glsys]
- Documentation: a searchable record of every automation and field, as in the operator's team.[^operator] See [Undocumented CRM fields](../failure-modes/undocumented-crm-fields.md).

## When to hire

- No source gives a threshold for the first dedicated admin. Early on, CRM setup is often the first RevOps need and is held by the first generalist.[^santa]
- Technology investment is the top factor large companies use to size RevOps (79%).[^alex]
- One RevOps leader with a finance and analytics background hired a systems person first, to cover his own gaps.[^coopgtme]
- Add an engineer or architect once automation moves to code, or audit controls apply.[^glfam][^glsys]

## How the role is measured

- [Automation failure rate](../metrics/automation-failure-rate.md): runs that error, and automations failing or idle.
- [Duplicate record rate](../metrics/duplicate-record-rate.md) and [Stage field completeness](../metrics/stage-field-completeness.md).
- Release cadence held, and every change matched to a ticket and sign-off.[^glsys]
- 99% of teams in one practitioner survey report technical data issues, so data quality is rarely "done".[^rcoopstate]

## Variations by company type

- **Early stage:** part of one generalist's job.[^santa]
- **Public, sales-led:** admin, engineer, architect and manager families.[^glfam]
- **AI labs:** one lab's GTM systems team runs a production Salesforce org plus custom apps and agents, with business systems analysts, software and integration engineers.[^anth]
- **Audited companies:** weekly releases and recorded emergency changes.[^glsys]
- **Product-led companies** carry more product and usage data in the CRM; no opened source describes their admin roles.

[^glfam]: GitLab Handbook, "Sales job families", 2026-03-04.
[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
[^glsys]: GitLab Handbook, "Sales systems change management", 2026-11-04.
[^coopgtme]: RevOps Co-op podcast, GTM engineer and RevOps hiring, 2026-08-06. Practitioner; show notes.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^glsops]: GitLab Handbook, "Sales Operations" job family, 2026-10-30.
[^glmops]: GitLab Handbook, "Marketing operations" (automation change management), 2026-11-04.
[^santa]: UserGems podcast, Rosalyn Santa Elena on the first 100 days of RevOps, undated. Practitioner.
[^rcoopstate]: RevOps Co-op, "The 2025 state of RevOps survey", 2025.
[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
