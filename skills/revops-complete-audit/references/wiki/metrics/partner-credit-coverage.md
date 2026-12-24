---
type: Metric
title: "Partner credit coverage"
description: "Share of won partner-credited deals whose credit and any partner discount rest on an approved registration that was active on the booking date."
status: draft
tags: [partners, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.partner_credit_coverage
x-revops-synonyms: []
x-revops-hint: "Won deals with partner credit backed by an approved registration active on the booking date (else the close date), in the programme's time zone / won deals with partner credit; report by value too."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: closed_in_period, grain: opportunity, splits: [source, owner], direction: higher_better }
sources:
  - { id: gitw, resource: /sources/gitlab-channel-working-with-gitlab.md }
  - { id: gitops, resource: /sources/gitlab-channel-operations.md }
  - { id: msft, resource: /sources/microsoft-partner-center-register-deals.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/deal-desk.md }
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: owned_by, to: /roles/deal-desk.md }
---

# Partner credit coverage

## Definition

Whether each partner-credited win, and any partner discount on it, is backed by the programme's own record: an approved registration that hadn't expired when the deal was booked.[^gitw][^gitops]

## Formula

- **Partner credit coverage** = won partner-credited deals with an approved, active registration on the booking date ÷ won partner-credited deals.[^unsourced]
- Compare dates in the programme's stated time zone; some programmes state UTC.[^msft]
- A date-only expiry covers that whole day.[^unsourced]

## When and how it is measured

Monthly and at quarter close, before partner payouts, from the registration, opportunity and booking exports.[^unsourced]

## Benchmarks

No published benchmark was found. Programme pages give rules, not compliance rates.

## What good looks like

- Every partner discount and sourced credit traces to an approved registration; exceptions are approved and written down.[^gitops]

## Pitfalls

- Terms run from approval in some programmes and from submission in others; set which.[^gitw]
- Credit types the programme doesn't define ("influenced") can't be checked; list them, don't credit them.[^unsourced]

[^gitw]: GitLab Handbook, channel partners: working with GitLab (company programme).
[^gitops]: GitLab Handbook, channel operations (company programme).
[^msft]: Microsoft Partner Center, register deals (company programme).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
