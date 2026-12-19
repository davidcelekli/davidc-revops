---
type: Metric
title: "Stage field completeness"
description: "Share of opportunities in each stage with that stage's required fields filled in."
status: stable
tags: [pipeline, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.stage_field_completeness
x-revops-synonyms: []
x-revops-hint: "Per stage: open opportunities with every required field holding a valid value / open opportunities in that stage; placeholder values count as missing, and report per field too."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: opportunity, splits: [stage, field], direction: higher_better }
sources:
  - { id: hsdeal, resource: /sources/hubspot-deal-pipelines.md }
  - { id: sfpath, resource: /sources/salesforce-path.md }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: ktogo, resource: /sources/kellblog-to-go-coverage-2021.md }
  - { id: firstround, resource: /sources/firstround-gtm-questions-2023.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: sfsos, resource: /sources/salesforce-state-of-sales-2026.md }
  - { id: crayon, resource: /sources/crayon-state-of-ci-2025.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "weekly pipeline hygiene review" }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "maintains the rules that enforce stage fields" }
---

# Stage field completeness

## Definition

For each stage, the share of open opportunities in that stage whose required fields are filled in with a valid value.[^unsourced]

## Formula

- Per stage: opportunities with all required fields filled ÷ opportunities in the stage.[^unsourced]
- Also report per field, to find which ones are skipped, and sample values for placeholders, a common pipeline-data mistake.[^ktogo]

## When and how it is measured

Monthly, and after any change to stage requirements. Where the CRM enforces requirements (HubSpot stage-required properties, Salesforce validation rules), new stage moves should be near 100% complete.[^hsdeal][^sfval] One practitioner suggests sellers spend 30 minutes a week updating stages and close dates.[^firstround]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| B2B SaaS competitive-intelligence teams | 44% lack CRM visibility into which competitors appear in deals | 2025; 400+ responses | [^crayon] | vendor |
| Sales teams, all sizes | high performers prioritise data hygiene more often, 79% against 54% | 2026 | [^sfsos] | vendor |
| Same | sellers spend about 40% of their time selling | same | [^sfsos] | vendor |
| Mixed B2B | 31% of opportunities past their close date | 2024; 4.2 million opportunities | [^ebsta24] | vendor |

No benchmark for completeness itself was found. The time-use figure is the case against over-gating: each extra required field comes out of selling time.[^sfsos]

## What good looks like

- Each stage has a written list of what must be complete before a deal leaves it.[^gitlab][^operator]
- The CRM enforces those fields at the stage move; Salesforce Path guidance alone doesn't count, because it shows fields without requiring them.[^sfpath][^sfval]
- New stage moves are near 100% complete; gaps come only from deals that predate a rule.[^hsdeal][^sfval]
- Every competitive deal names its competitor in a structured field.[^crayon]
- **By company type:** enterprise deals add billing, contract and close-plan fields and approvals.[^gitlab]

## Pitfalls

- Filled is not the same as true: placeholder values pass the check.[^ktogo]
- Too many required fields produce placeholders.[^unsourced]

[^hsdeal]: HubSpot Knowledge Base, "Set up and customize your deal pipelines and deal stages", updated 2026-10-22.
[^sfpath]: Salesforce Help, "Guide users with Path", undated.
[^sfval]: Salesforce Help, "Sample opportunity management validation rules", undated.
[^ktogo]: Kellogg, "Using to-go coverage to understand pipeline", Kellblog, 2021-04-30.
[^firstround]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^sfsos]: Salesforce, "State of Sales", 7th edition, 2026 (vendor survey).
[^crayon]: Crayon, "2025 State of CI report", 2025 (vendor survey).
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
