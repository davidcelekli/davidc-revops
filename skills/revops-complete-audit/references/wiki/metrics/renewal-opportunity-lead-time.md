---
type: Metric
title: "Renewal opportunity lead time"
description: "Days between a renewal opportunity being created (or first worked) and the end of the contract term it renews."
status: stable
tags: [pipeline, renewals]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.renewal-expansion.renewal_opportunity_lead_time
x-revops-synonyms: []
x-revops-hint: "Days from renewal opportunity creation (and, separately, first renewal activity) to term end date, for renewals due in the next two quarters; measure to the due date, never the close date."
x-revops-spec: { kind: duration, unit: days, aggregation: percentile, stats: [median, share_under_target], clock: calendar, window: stated, cohort: due_in_period, grain: opportunity, splits: [segment, owner], direction: higher_better }
sources:
  - { id: gitrenew, resource: /sources/gitlab-commercial-enablement.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: tsia, resource: /sources/tsia-renewal-ownership-2020.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: leading_indicator_of, to: /metrics/gross-revenue-retention.md, note: "renewals started late are saved less often (reasoning; needs a source)" }
  - { rel: owned_by, to: /roles/customer-success-operations.md }
---

# Renewal opportunity lead time

## Definition

For renewals due in a period, the days between the renewal opportunity's creation, or its first logged activity, and the term end date. It needs the renewal due date kept apart from the close date.[^gainsight]

## Formula

- **Lead time** = term end (due) date − renewal opportunity created date.[^gainsight]
- **Worked lead time** = term end date − first renewal activity date, because opportunities created automatically at signing make creation lead time look long while nothing happens.[^sfben][^unsourced]
- Report the median, and the share of renewals below a set number of days.[^unsourced]

## When and how it is measured

Monthly, for renewals due in the next two quarters, by segment and owner.[^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One published flow design | renewal opportunity created when the original deal is won, about a year ahead | 2023 | [^sfben] | practitioner |
| GitLab, smaller accounts | renewal work starts at day 270 of an annual term, about 95 days before term end | 2026 | [^gitrenew] | company |
| Renewal ownership, quick poll | 52% renewal specialists, 28% CSMs, 18% sales executives | 2020 | [^tsia] | research |

No cross-company benchmark for lead time was found.

## What good looks like

- Every renewal due in the next two quarters has an open renewal opportunity, with a due date kept apart from the close date and a renewable amount.[^gainsight]
- The renewal opportunity is created automatically when the original deal is won, linked to it, with term and auto-renewal fields.[^sfben][^revrenew]
- Renewal work starts at a written point in the term, for example day 270 of an annual subscription, with a review of usage, seats and tier.[^gitrenew]
- Renewals run through their own stages, for example a health check, the renewal conversation, then pricing and terms.[^operator]
- Who owns renewals is decided and written down.[^tsia]

## Pitfalls

- Automatic renewals that need no work can flood the renewal pipeline; only contracts that change need a worked opportunity.[^operator]

[^gitrenew]: GitLab Handbook, "Commercial sales enablement", modified 2026-10-30.
[^sfben]: Cook, "Launch renewal opportunities with Salesforce Flow", Salesforce Ben, 2023-02-13.
[^revrenew]: Ignacio, "How to manage renewals in Salesforce?", RevOps Impact, 2023-04-03.
[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30 (vendor product documentation).
[^tsia]: Johnson, "Who should own renewals inside your org?", TSIA, updated 2020-09-15.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
