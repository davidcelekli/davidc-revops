---
type: Metric
title: "Booking accuracy"
description: "Share of closed-won deals whose booking matches the signed paper the first time order management or finance checks it."
status: stable
tags: [closed-won, order-management, deal-desk]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.contract-to-cash.booking_accuracy
x-revops-synonyms: ["opportunity approval accuracy"]
x-revops-hint: "Won deals approved on first submission / won deals submitted for the check in the period; any quiet correction to products, prices, dates, terms or billing counts as a failure, not only rejections."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: sent_in_period, grain: opportunity, excludes: [self_serve], splits: [reason], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: gljobs, resource: /sources/gitlab-sales-job-families.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
x-revops-relations:
  - { rel: measures, to: /areas/closed-won-handoff.md }
  - { rel: measures, to: /areas/deal-desk.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "order management, which at GitLab reports to the deal desk manager" }
---

# Booking accuracy

## Definition

Of the closed-won deals submitted to order management or finance, the share approved without rejection or correction on the first check against the signed paper. GitLab measures it as "opportunity approval accuracy": opportunities submitted to finance and approved without rejection.[^glkpi] At GitLab, order management sits with the deal desk.[^gljobs]

## Formula

- Numerator: won deals approved on first submission.[^glkpi] This wiki also counts as a failure any quiet correction to products, quantities, prices, discounts, dates, term, ramps, payment or billing terms.[^unsourced]
- Denominator: won deals submitted for the check in the period.[^glkpi]
- Window: monthly and quarterly. Excluded: self-serve purchases with no human check.
- Keep the rejection reason (quote-to-opportunity mismatch, missing signature, unapproved term, missing order data), so the cause can be fixed; the operator watched quote-to-opportunity mismatches as a standing report.[^operator]

## When and how it is measured

From the approval history on each won opportunity, or a log kept by order management, reviewed monthly with sales managers and RevOps.[^glkpi][^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One large, sales-led public software company | Target 95% approved without rejection; 95.64% in one quarter, with 137 rejections | Fiscal 2023 quarter; page modified 2024-08-16 | GitLab Handbook[^glkpi] | company |

No cross-company benchmark was found.

## What good looks like

- Every won deal is checked, or every non-standard deal plus a sample of standard ones.[^unsourced]
- The first-time pass rate has a target and meets it; GitLab's was 95%.[^glkpi]
- Each rejection has a reason from a short list, and the top reasons are fixed at the source.[^unsourced]
- The check covers terms outside the paper as well as the paper itself, backed by rep certification at close.[^evolv]
- **By company type:** physical-product and services deals add delivery and acceptance terms to the check.[^evolv][^unsourced]

## Pitfalls

- A high rate can mean a light check; audit a sample of passed deals.[^unsourced]
- Corrections made quietly by order management, without a rejection, hide the problem.[^unsourced]
- The rate says nothing about side terms nobody disclosed; Evolv's material weakness came from exactly those.[^evolv]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glkpi]: GitLab Handbook, "Deal desk and order management KPI results", modified 2024-08-16.
[^gljobs]: GitLab Handbook, "Sales job families", 2026-03-04.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed March 2026.
