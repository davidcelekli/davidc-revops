---
type: Template
title: "GTM data dictionary"
description: "A fill-in data dictionary for the go-to-market objects (account and hierarchy, contact, lead, opportunity, line items, contract, subscription and usage, renewal, case) with key fields, types, owners, stage requirements and source of truth."
status: stable
tags: [template, data-model, crm]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: hsobj, resource: /sources/hubspot-understand-objects.md }
  - { id: ldv, resource: /sources/trailhead-ldv-data-model.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: gitlabkpi, resource: /sources/gitlab-company-kpis.md }
  - { id: posthog, resource: /sources/posthog-crm-handbook.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: a16z16, resource: /sources/a16z-16-metrics-2015.md }
  - { id: contrary, resource: /sources/contrary-cutting-edges-2026.md }
  - { id: trailheadval, resource: /sources/salesforce-trailhead-validation-practices.md }
  - { id: hightouch, resource: /sources/hightouch-dear-crm-2022.md }
  - { id: sfterr, resource: /sources/salesforce-territory-management-tips.md }
x-revops-relations:
  - { rel: implements, to: /connective/data-model.md }
  - { rel: implements, to: /connective/systems.md }
  - { rel: implements, to: /failure-modes/undocumented-crm-fields.md }
  - { rel: implements, to: /failure-modes/account-hierarchy-missing.md }
  - { rel: implements, to: /failure-modes/stage-and-status-mixed.md }
  - { rel: implements, to: /metrics/stage-field-completeness.md }
  - { rel: implements, to: /metrics/duplicate-record-rate.md }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "RevOps or business systems owns the dictionary; each field group names a business owner" }
  - { rel: owned_by, to: /roles/business-systems-analyst.md, note: "in larger companies, where the dictionary spans CRM, billing and warehouse" }
---

# GTM data dictionary

## Purpose

A data dictionary lists every field that matters: what it means, its type and allowed values, who fills it in, when it is required, and which system holds the true value. It stops the same word meaning different things in sales, finance and the warehouse. It is the field-level companion to the model on [Data model](../connective/data-model.md). Metric definitions built from these fields live in [Revenue metrics in SQL](revenue-metrics-sql.md).

GitLab's rule for metrics is a good model for fields too: every definition names its canonical source and sits with the team that owns it.[^gitlabkpi]

## Template

Object and field names below are generic. Where a Salesforce API name is shown in brackets, it is only one common example; HubSpot, Dynamics and others use other names. HubSpot's standard set, for example, has contacts, companies, deals, tickets, leads, products, quotes, invoices and subscriptions.[^hsobj]

### How to fill in each row

| Column | What to write |
|---|---|
| Field | business name, then the system's API name |
| Type | text, number, currency, date, picklist (list the values), lookup (to which object), checkbox, formula |
| Meaning | one sentence a new hire can follow |
| Written by | the one team or automation that may set it |
| Business owner | the person who decides what it means and approves changes |
| Required at | the stage or event where it becomes required; "never" for analytics-only fields |
| Control | hard block, warning, or report (see [Validation rule catalogue](validation-rule-catalogue.md)) |
| Source of truth | the system that wins when two disagree (CRM, CPQ, billing, product, warehouse) |
| Used by | reports, automations, integrations and metrics that read it |

### Account (with hierarchy)

| Field | Type | Meaning | Written by | Required at | Source of truth |
|---|---|---|---|---|---|
| Account name | text | legal or trading name | sales, enrichment | creation | CRM |
| Domain | text | primary web domain, used to match leads | enrichment | creation | CRM |
| Parent account (ParentId) | lookup to account | the next level up | RevOps | before first opportunity, for groups | CRM |
| Ultimate parent | lookup to account | top of the tree; segment is taken from here by default | RevOps or formula | before first opportunity | CRM |
| Account record type | picklist: prospect, customer, partner, competitor, non-target | what kind of company this is | RevOps | creation | CRM |
| Segment | picklist: SMB, mid-market, enterprise (your bands) | size band, from the ultimate parent | RevOps automation | creation | CRM |
| Territory | lookup or picklist | territory assignment; not the same as owner[^sfterr] | routing | creation | CRM |
| Account owner (OwnerId) | user | who works the account | routing | creation | CRM |
| CSM | user | who owns the customer after sale | CS ops | closed won | CRM |
| Customer since | date | first live, paid contract | billing sync | closed won | billing |
| Current ARR | currency, roll-up | sum of live subscriptions | billing sync or warehouse | never typed | billing or warehouse |
| Health score | number and band | see [Customer health score spec](customer-health-score-spec.md) | CS platform or warehouse | never typed | CS platform |

Rules: keep a child account for each buying unit with its own subscription; roll ARR, pipeline and cases up the tree; don't park unmatched contacts under a catch-all "Unassigned" account. On Salesforce, more than about 10,000 child records under one parent causes data skew.[^ldv]

### Contact

| Field | Type | Meaning | Written by | Required at | Source of truth |
|---|---|---|---|---|---|
| Email | text | unique key for the person | forms, sales, sign-up | creation | CRM or marketing automation |
| Account | lookup | the account the person works for | matching | before routing | CRM |
| Persona or role | picklist | buyer, user, champion, economic buyer, technical, procurement | sales | warning only | CRM |
| Lifecycle stage | picklist | where the person is in the lead lifecycle | marketing automation | creation | marketing automation |
| Consent status | picklist | marketing consent and its basis | forms | creation | marketing automation |

### Lead (or none)

Write down which model you use. With a lead object, unmatched people stay leads until converted. Without one, every person is a contact and a lifecycle field marks unqualified people. Either way, list the lead status values, the disqualify reasons and the recycle rule (see [Lead lifecycle](../connective/lead-lifecycle.md)). Lead source is required on create, including imports; GitLab enforces this with a validation rule on imported records.[^gitmops]

### Opportunity (with record types)

| Field | Type | Meaning | Written by | Required at | Control |
|---|---|---|---|---|---|
| Record type (RecordTypeId) | picklist: new business, expansion, renewal | which stage set and layout applies | creator or automation | creation | hard block |
| Stage (StageName) | picklist | buyer milestone; see [Opportunity stage definitions](opportunity-stage-definitions.md) | sales | always | hard block |
| Amount (Amount) | currency | annual recurring value of this deal; one-time fees kept apart | sales, then quote sync | qualification exit | hard block |
| One-time amount | currency | services, set-up and other non-recurring fees | quote sync | proposal | warning |
| Close date (CloseDate) | date | expected signature date | sales | creation | hard block |
| Forecast category | picklist: pipeline, best case, commit, omitted, closed | see [Forecast call agenda](forecast-call-agenda.md) | sales, manager approval for commit | evaluation exit | hard block |
| Lead source | picklist | first-touch channel | marketing automation | creation | hard block |
| Push count | number | times the close date moved out | automation | never typed | report |
| Qualified date and amount | date, currency | snapshot when the deal became qualified[^gitlab] | automation | never typed | report |
| Loss reason | picklist plus text | why it was lost; competitor if any | sales | closed lost | hard block |
| Primary quote | lookup | the quote that matches the order form | CPQ | proposal exit | hard block |

GitLab classifies opportunity types from whether account, subscription and amount are new or existing; only the change in a renewal counts as incremental.[^gitlab] One product-led company adds types for credit top-ups and conversion to annual plans.[^posthog]

### Products and line items

| Field | Type | Meaning | Source of truth |
|---|---|---|---|
| Product (Product2) | lookup | catalogue item | CPQ or product catalogue |
| Quantity, unit price, discount | number, currency, percent | what was sold, at what price | CPQ |
| Term start and end | date | service period for the line | CPQ |
| Recurring or one-time | picklist | feeds ARR or not; ARR excludes one-time and services fees[^a16z16] | CPQ |

### Contract

| Field | Type | Meaning | Source of truth |
|---|---|---|---|
| Start date, end date, term | date, number | signed service period | contract system |
| Auto-renew and notice period | checkbox, number of days | renewal mechanics | contract system |
| Renewal uplift | percent | contracted price rise at renewal | contract system |
| Payment terms, billing frequency | picklist | as signed | contract system |
| Non-standard clauses | multi-select plus text | deviations approved by the deal desk | contract system |

### Subscription and usage

| Field | Type | Meaning | Source of truth |
|---|---|---|---|
| Subscription status | picklist: future, live, cancelled, expired | is it live now | billing |
| ARR (or MRR) | currency | count only live, paying contracts, not signed-but-not-live deals[^contrary] | billing or warehouse |
| Committed amount, drawn down | currency | for prepaid credits or dollar commits | billing |
| Usage, last 30 days | number | summary synced from the warehouse; keep raw events out of the CRM[^hightouch] | product or warehouse |

### Renewal

| Field | Type | Meaning | Source of truth |
|---|---|---|---|
| Renewal opportunity | opportunity, renewal record type | created automatically when the original deal is won, linked to it[^sfben][^revrenew] | CRM |
| Due date | date | original renewal date, kept apart from close date so early and late renewals show[^gainsight] | CRM |
| Renewable amount | currency | the base for gross and net renewal rates[^gainsight] | CRM from billing |
| Churn type and reason | picklist plus text | see [Renewal playbook and churn codes](renewal-playbook-and-churn-codes.md) | CRM |

### Case

| Field | Type | Meaning | Source of truth |
|---|---|---|---|
| Account, contact | lookup | who raised it | support tool |
| Priority, tier | picklist | drives the SLA | support tool |
| Category | picklist | topic, for trend reports | support tool |
| Opened, first response, resolved | datetime | SLA measurement | support tool |

## How to adapt

- **Early-stage company:** start with account, contact and opportunity, and ten to twenty key fields. A full dictionary can wait.
- **Product-led or usage-priced:** add usage summaries and product sign-up fields to account and contact; keep event detail in the warehouse.[^hightouch]
- **Groups with many buying units:** decide whether segment comes from the ultimate parent or the child's own spend, and write it down.
- **Warehouse-centric:** keep the dictionary next to the warehouse models, so field and metric definitions change in the same review.
- Mark every row with its control level; that list becomes your [Validation rule catalogue](validation-rule-catalogue.md).

## Pitfalls

- A dictionary written once and never updated. Add or change a field only in the same change as its dictionary row.
- Two teams writing the same field, so it flips between values. Name one writer.
- Amount meaning total contract value on some deals and annual value on others.
- Counting signed-but-not-live deals as ARR.[^contrary]
- Free-text fields where a picklist is needed for reporting (loss reason, churn reason, lead source).
- Validation messages that don't name the field or the rule. Put a unique code in each message.[^trailheadval]

[^hsobj]: HubSpot Knowledge Base, understand objects.
[^ldv]: Salesforce, design your data model (large data volumes).
[^gitlab]: GitLab Handbook, go-to-market resources (opportunity types and stages).
[^gitlabkpi]: GitLab Handbook, company KPIs.
[^gitmops]: GitLab Handbook, marketing operations (automation change management).
[^posthog]: PostHog Handbook, how sales uses the CRM.
[^revrenew]: RevOps Impact, how to manage renewals in Salesforce.
[^sfben]: Salesforce Ben, launch renewal opportunities with Salesforce Flow.
[^gainsight]: Gainsight, configure Renewal Center.
[^a16z16]: Andreessen Horowitz, 16 startup metrics, 2015.
[^contrary]: Contrary, Cutting Edges 2026.
[^trailheadval]: Salesforce Trailhead, validation rule best practices.
[^hightouch]: Hightouch, Dear CRM, 2022.
[^sfterr]: Salesforce Trailhead, tips for enterprise territory management.
