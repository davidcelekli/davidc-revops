---
type: Metric
title: "Revenue at risk by feedback theme"
description: "ARR, and ARR renewing soon, of the distinct accounts that raised each customer feedback theme; each account once per theme, never summed across themes."
status: draft
tags: [customer-success, product-feedback]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-24T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.revenue_at_risk_by_feedback_theme
x-revops-synonyms: ["revenue behind a feature request", "feedback theme ARR"]
x-revops-hint: "Sum ARR over distinct accounts raising the theme, each once; an account in several themes counts in each, so never add themes together. Exposure, not a churn forecast."
x-revops-spec: { kind: amount, unit: currency, aggregation: sum, window: stated, cohort: active_at_date, grain: account, excludes: [duplicates], splits: [segment, tier, source], direction: context }
sources:
  - { id: fbrev, resource: /sources/featurebase-revenue-prioritization.md }
  - { id: glcip, resource: /sources/gitlab-customer-issues-prioritization.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: measures, to: /areas/customer-support.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md }
---

# Revenue at risk by feedback theme

## Definition

For each feedback theme, the annual recurring revenue of the customers who raised it. A company counts once however
many of its people asked, as one feedback tool does for a request's revenue.[^fbrev]

## Formula

- Per theme: sum of ARR over the distinct accounts with at least one feedback item in the theme, as of the run date.
- Renewing soon: the same sum over those accounts whose renewal falls in a stated window after the run date.
- An account in several themes counts in each; themes are never added together.[^fbrev]
- Amounts in different currencies are not added without a rate.

## When and how it is measured

Before roadmap and quarterly business reviews,[^unsourced] from feedback linked to CRM accounts.[^glcip]

## Benchmarks

No published benchmark: the figure depends on the company's revenue and how feedback is themed.

## What good looks like

- Every theme shows its accounts and revenue as well as its mention count.[^fbrev]
- Like customer labels in one published process, the figure is input to planning, not a strict order.[^glcip]

## Pitfalls

- A request during a renewal conversation is not by itself churn risk.[^glcip]
- Summing all themes double-counts accounts that raised more than one.[^fbrev]

[^fbrev]: Featurebase help, prioritizing requests using customer and company data (vendor).
[^glcip]: GitLab Handbook, customer issues prioritization framework (company).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
