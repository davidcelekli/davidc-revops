---
type: Overview
title: Overview of the RevOps wiki
description: "Layer 0: the whole revenue engine on one page. What the six stages are, where each topic lives, and which page to open next."
status: stable
tags: [overview, start-here]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
---

# Overview of the RevOps wiki

Start here. This page maps the revenue engine of a B2B company, from the first marketing touch to the renewal, and tells you which page holds the answer to a question. It holds no benchmarks of its own: every number lives on a metric page and every rule on the page that owns it.

## How to use this wiki

**Four layers, loaded from the top down.** Read the smallest layer that answers your question, and stop there.

| Layer | Pages | Answers |
|---|---|---|
| 0 | This overview | What the stages are, where each topic lives, which page to open next |
| 1 | Six [stage pages](#stages) | What good looks like across a stage, its key metrics, top failures and handoffs |
| 2 | The `## Summary` of each area and connective page (at most 350 words) | The answer for one area without reading the whole page |
| 3 | The rest of the area and connective pages, and the metric, failure-mode, role, template, case, segment and source pages | The detail and the evidence |

An agent answering "what does good renewal practice look like?" reads this page, then [Renewal and expansion](stages/renewal-expansion.md), then the Summary of [Renewals and expansion](areas/renewals-expansion.md), and opens the rest only if it needs the auditor questions, the maturity rubric or the evidence.

**One home per fact.** Each fact lives on one page and every other page links to it. A benchmark lives on its metric page in `metrics/`; a rule lives on the page that owns it (lead SLAs on [Lead lifecycle](connective/lead-lifecycle.md), coverage on [Pipeline management](connective/pipeline-management.md), renewal ownership on [Renewals and expansion](areas/renewals-expansion.md), service levels between teams on [Handoffs](connective/handoffs.md), board metrics on [Reporting and dashboards](connective/reporting-dashboards.md), forecast-call rhythm on [Operating cadences](connective/operating-cadences.md)).

**Every claim names its source.** Claims end in a footnote that points to a page in `sources/`, which records the publisher, date and an evidence label. Weigh a claim by its label:

- `standard` (an accounting or legal standard) and `filing` (a public company's filings) are strongest for what they cover.
- `research` and `survey` are useful but always dated; check who was sampled.
- `company`, `practitioner` and `vendor` describe one firm's practice or one person's experience; vendor claims about outcomes are weak and are flagged in the text.
- `pack-default` is a number this pack chose without a source, and says so wherever it is used.
- `operator` is the maintainer's own experience, anonymised and generalised, and is labelled "operator practice". It is kept apart from research.
- A footnote labelled `unsourced` marks a claim nobody has sourced yet. It never appears on this page, the stage pages or any Summary.

Pages carry `status: stable` once the maintainer has accepted them, and `status: draft` while new material is being written.

**Looking something up.** [index.md](index.md) is a generated catalogue of every page by type, with what links to each. `graph.json` holds the same pages as typed nodes and edges (for example `hands_off_to`, `signalled_by`, `fix_verified_by`), so an agent can walk from a failure to the metric that reveals it and the metric that proves it fixed. [CONTEXT.md](CONTEXT.md) says which pages to load for which task, and [SCHEMA.md](SCHEMA.md) says how pages are written. Terms are defined once in the [glossary](glossary.md).

## The revenue engine

A B2B revenue engine is one chain. Marketing and business development create demand and turn it into opportunities. Sales runs those opportunities, with quoting, the deal desk and the buyer's procurement and security steps, to a signature. The signed deal is booked, provisioned, billed and recognised as revenue. Onboarding gets the customer live and to first value, customer success and support keep them using the product, and the renewal and expansion bring the revenue back into the chain: expansion quotes and new buyers go to sales, renewed terms go to billing. Every link passes work, data or a customer to the next, and most revenue problems show up at those handoffs.

```text
 Marketing ──▶ SDR/BDR ──▶ Sales ──▶ CPQ · Deal desk · Procurement & security
                            ▲                         │
                            │                         ▼
                            │                    Closed won
                            │                         │
                            │                         ▼
                            │               Billing · Finance & rev rec ◀──┐
                            │                         │                    │
                            │                         ▼                    │
                            │                     Onboarding               │
                            │                         │                    │
                            │                         ▼                    │
                            │            Customer success · Support        │
                            │                         │                    │
                            │                         ▼                    │
                            └── expansion quotes, ── Renewal / Expansion ──┘
                                new buyers                renewed terms

 Underneath every step: plan and quotas · data model · systems · handoff rules ·
 reporting · operating cadences · enablement · the RevOps team
```

## Stages

The funnel is split into five stages, in order, plus the operating system underneath. Each stage page gives what good looks like by company type, the key metrics with one headline benchmark each, the top failure modes, and the handoff codes that cross its boundary.

### 1. Marketing and demand

Who the company sells to, how demand is created, and how interest becomes an opportunity an account executive accepts. The ICP must be usable as CRM data, marketing is judged on pipeline quality rather than lead volume, and hand-raisers are answered within the hour. Lead stage definitions, scoring, routing and lead SLAs have one home. Open [Marketing and demand](stages/marketing-demand.md), then [Marketing](areas/marketing.md), [Business development (SDR/BDR)](areas/sdr-bdr.md), [ICP, segmentation and territories](connective/icp-segmentation-territories.md) and [Lead lifecycle](connective/lead-lifecycle.md).

### 2. Sales and deal execution

Running an opportunity from acceptance to signature or loss. Stages are defined by what the buyer has done, close dates are honest, discounts follow a written approval matrix, and security review is asked about at qualification, not at contract. The forecast is kept apart from quota and built on written category rules. Open [Sales and deal execution](stages/sales-deal-execution.md), then [Sales](areas/sales.md), [CPQ and quoting](areas/cpq-quoting.md), [Deal desk](areas/deal-desk.md), [Procurement and security review](areas/procurement-security-review.md), [Pipeline management](connective/pipeline-management.md) and [Revenue forecasting](connective/revenue-forecasting.md).

### 3. Contract to cash and revenue recognition

Turning a signature into a customer who is provisioned, billed, paying and correctly accounted for. Won means signed, approved and complete; nothing is retyped from the PDF; finance sees every financially significant term before signature. Bookings, billings, ARR, revenue and remaining performance obligations are kept apart. Open [Contract to cash](stages/contract-to-cash.md), then [Closed-won handoff](areas/closed-won-handoff.md), [Billing and collections](areas/billing-collections.md) and [Finance and revenue recognition](areas/finance-revenue-recognition.md).

### 4. Delivery and customer success

From kickoff to the run-up to renewal. The customer never repeats to the CSM what they told sales, first value is a recorded event rather than go-live, contact is regular and triggered by risk, and the health score is tested against actual churn. Support is tied to accounts, tiered by value and measured on effort. Open [Delivery and customer success](stages/delivery-customer-success.md), then [Onboarding and implementation](areas/onboarding-implementation.md), [Customer success](areas/customer-success.md) and [Customer support](areas/customer-support.md).

### 5. Renewal and expansion

Keeping and growing revenue from existing customers. The renewal record is created when the original deal closes, work starts at a written point well before the date, owners of renewal, upsell and net-new are written down by segment, and every loss is classified. Gross retention, net retention and logo churn are read together. This stage closes the loop back to sales and marketing. Open [Renewal and expansion](stages/renewal-expansion.md), then [Renewals and expansion](areas/renewals-expansion.md).

### 6. The RevOps operating system

Not a step in the funnel but what every step runs on: the plan, quotas and pay, the shared data model and systems, handoff rules, reporting, the meeting rhythm, written playbooks, and the RevOps team itself. Good looks like a plan built both top-down and bottom-up, one written definition per field and metric, automations changed through one tested path, and meetings that end in actions. The next section lists its topics. Open [The RevOps operating system](stages/revops-operating-system.md), then [Go-to-market planning and quotas](connective/gtm-planning-quotas.md), [Data model](connective/data-model.md), [Systems](connective/systems.md), [Reporting and dashboards](connective/reporting-dashboards.md) and [RevOps team design](connective/revops-team-design.md).

## The RevOps operating system

Revenue operations (RevOps) owns the shared parts that no single funnel team owns. Each has one page:

- [Go-to-market planning, quotas and compensation](connective/gtm-planning-quotas.md): the plan built top-down from the target and bottom-up from capacity, quotas, crediting and pay.
- [Data model](connective/data-model.md): the shared records, account hierarchy, revenue fields, data dictionary and data quality.
- [Systems](connective/systems.md): which system holds each record, integrations, automations, validation rules, change control and AI agents.
- [Handoffs](connective/handoffs.md): service levels between teams, breach tracking, and the index of every handoff code defined on the area pages.
- [Reporting and dashboards](connective/reporting-dashboards.md): one definition per metric, the dashboard catalogue, board and all-hands decks.
- [Operating cadences](connective/operating-cadences.md): the weekly hygiene review and forecast call, the month-end lookback and the QBR.
- [Enablement: playbooks, SOPs and battlecards](connective/enablement-playbooks.md): how process is written down, kept current and taught.

Four further connective topics sit inside the funnel stages because they mostly serve one stage: [ICP and territories](connective/icp-segmentation-territories.md) and [Lead lifecycle](connective/lead-lifecycle.md) in stage 1, [Pipeline management](connective/pipeline-management.md) and [Revenue forecasting](connective/revenue-forecasting.md) in stage 2.

**Team design.** [RevOps team design and hiring](connective/revops-team-design.md) covers which roles the team holds, when to hire each, how it is organised and how it is measured. In brief: define what RevOps owns before drawing the org chart; make the first hire a builder for the most pressing need (CRM, reporting, forecasting or comp), not a senior leader with nobody to build; specialise as volume grows; give the team a reporting line with authority over the processes it runs; and give every AI-assisted workflow a named owner. Every role page is listed on [The RevOps operating system](stages/revops-operating-system.md#go-deeper), from the [RevOps leader](roles/revops-leader.md) and [sales operations](roles/sales-operations.md) to the [GTM engineer](roles/gtm-engineer.md) and [data scientist](roles/data-scientist.md).

## Where to go deeper

- **Templates** (`templates/`): ready-to-adapt artefacts, for example the [GTM data dictionary](templates/gtm-data-dictionary.md), [Opportunity stage definitions](templates/opportunity-stage-definitions.md), [Discount approval matrix](templates/discount-approval-matrix.md), [Closed-won handoff package](templates/closed-won-handoff-package.md), [Customer health score spec](templates/customer-health-score-spec.md), [Renewal playbook and churn codes](templates/renewal-playbook-and-churn-codes.md), [Forecast call agenda](templates/forecast-call-agenda.md) and [Revenue metrics in SQL](templates/revenue-metrics-sql.md). Each stage page lists the ones that apply.
- **Cases** (`cases/`): worked cases, either the maintainer's experience anonymised or public companies cited from their own material. Public: [GitLab's deal desk](cases/public-gitlab-deal-desk.md), [Datadog's land-and-expand model](cases/public-datadog-land-and-expand.md), [Snowflake's consumption model](cases/public-snowflake-consumption-model.md), [MongoDB's usage comp](cases/public-mongodb-usage-comp.md), [Salesforce's first year running AI agents](cases/public-salesforce-ai-agents-first-year.md). Operator: [renewals created at close](cases/operator-renewal-at-close-and-churn-coding.md), [support tiering and a health score](cases/operator-support-tiering-and-health-score.md), [a deal desk with a custom-product desk](cases/operator-deal-desk-and-custom-product-desk.md), [prepaid credits and early renewal](cases/operator-usage-credits-and-early-renewal.md), [CRM governance and automation release](cases/operator-crm-governance-and-automation-release.md).
- **Roles** (`roles/`): what each revenue or RevOps role owns, when to hire it and how it is measured; start with the [RevOps leader](roles/revops-leader.md).
- **Segments** (`segments/`): how practice differs by company size ([early-stage](segments/early-stage.md), [SMB](segments/smb.md), [mid-market](segments/mid-market.md), [enterprise](segments/enterprise.md)), sales motion ([PLG](segments/plg.md), [inside sales](segments/inside-sales.md), [field sales](segments/field-sales.md), [hybrid](segments/hybrid-motion.md), [partner channel](segments/partner-channel.md)), pricing model ([seat subscription](segments/seat-subscription.md), [usage-based](segments/usage-based.md), [hybrid pricing](segments/hybrid-pricing.md)), offering ([API product](segments/api-product.md), [data product](segments/data-product.md), [services-heavy](segments/services-heavy.md)), deal complexity, data sensitivity and market focus ([horizontal](segments/horizontal-saas.md) or [vertical](segments/vertical-saas.md)).
- **Metrics and failure modes** (`metrics/`, `failure-modes/`): one page per metric with its single definition and benchmarks, and one page per failure with its signal, fix and how to verify the fix. Find them through the stage pages or [index.md](index.md).
- **Further reading:** [Further reading and listening](further-reading.md) lists the best independent blogs, newsletters, podcasts, research and books by theme, each with why it is credible and what to read first.
- **Glossary:** [glossary.md](glossary.md) defines each term once, from ARR and GRR to SPIFF and validation rule.
