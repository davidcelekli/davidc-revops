---
type: Metric
title: "Deal desk turnaround time"
description: "Time from a complete deal desk request to its decision, with first-time approval accuracy tracked alongside."
status: stable
tags: [deal-desk, service-level]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.deal_desk_turnaround_time
x-revops-synonyms: []
x-revops-hint: "Business hours from a complete request to approve, reject or counter; stop the clock while waiting on the rep, report median and 90th percentile, and the quarter's last two weeks separately."
x-revops-spec: { kind: duration, unit: business_hours, aggregation: percentile, stats: [median, p90], clock: business_hours, window: period, cohort: completed_in_period, grain: request, excludes: [waiting_on_requester], splits: [request_type, segment], direction: lower_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: gitkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: revopscoop, resource: /sources/revopscoop-deal-desk-2025.md }
  - { id: sourcegraph, resource: /sources/sourcegraph-handbook-ops.md }
x-revops-relations:
  - { rel: measures, to: /areas/deal-desk.md }
  - { rel: owned_by, to: /roles/deal-desk.md }
---

# Deal desk turnaround time

## Definition

How long the deal desk takes to decide on a request: from the moment a complete request arrives to the moment it is approved, rejected or sent back with a counter-proposal. One public company's targets assume the request is complete when the clock starts.[^gitdd] A practitioner names a related core measure: average time from contract submission to finance approval.[^revopscoop]

Speed alone rewards rubber-stamping, so track accuracy with it: the share of deals the deal desk approved that finance or order management then accepted without rejection. One public company measures both,[^gitkpi] and one operator's deal desk was measured on speed and accuracy of review.[^operator]

## Formula

- **Turnaround:** median and 90th percentile of (decision time − complete-request time), in business hours, per request. The percentile choice is this page's.[^unsourced]
- **Window:** monthly, and separately for the last two weeks of the quarter, when current-quarter requests take priority at one company.[^gitdd]
- **Exclude:** time waiting on the rep for missing information (stop the clock).[^gitdd]
- **Split by:** request type (discount, payment or billing terms, redlines, custom product) and segment; one company sets different targets by request complexity.[^gitdd]
- **Accuracy (companion):** deals approved by the deal desk and accepted downstream without rejection ÷ deals the deal desk approved, same period.[^gitkpi]

## When and how it is measured

From timestamps on the request record: a case on the opportunity, a queue item or an approval step on the quote. One company routes requests through a case on the opportunity, not direct messages;[^gitdd] a chat-channel desk, like one operator's, leaves no timestamps unless each request is logged.[^operator] Review monthly, and weekly near quarter end.[^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One large, sales-led public software company | Target: respond within 6 business hours, escalate at 24 hours; resolution targets 8 hours (basic quote) to 48 hours (complex) | handbook modified 2026-10 | GitLab deal desk page[^gitdd] | company |
| Same company | Average 8 h 16 min over 12,278 cases in one quarter, missing the 6-hour target | fiscal 2023 | GitLab KPI page[^gitkpi] | company |
| Same company | Average 4 h 15 min over 9,339 cases in another quarter, meeting the target | quarter not stated | GitLab deal desk page[^gitdd] | company |
| Same company | Approval accuracy target 95%; one quarter reached 95.64% (137 rejections) | fiscal 2023 | GitLab KPI page[^gitkpi] | company |
| Same company, order management | Approves or rejects closing opportunities within 12 business hours | handbook modified 2026-10 | GitLab deal desk page[^gitdd] | company |
| Another software company | Deal desk service level of one business day | undated | Sourcegraph handbook[^sourcegraph] | company |
| One operator's mid-market and enterprise desk | Usually the same business day | 2026 interview | operator[^operator] | operator |

These are a few companies' targets and one operator's experience, not norms. Contract signing time, a different measure, is on [Contract cycle time](contract-cycle-time.md).

## What good looks like

- Every request has a logged start and decision time, even when it starts in chat.[^unsourced]
- A written service level exists, and current-quarter deals get priority near period end.[^gitdd]
- Turnaround is reported with accuracy, so speed isn't bought with errors.[^gitkpi]
- The 90th percentile is watched as well as the median, because one stuck enterprise deal matters more than many fast small ones.[^unsourced]
- **By company type:** one company sets longer targets for complex requests than for basic quotes;[^gitdd] at one operator's company only enterprise deals above a size floor could redline, so redlines are their own type.[^operator]

## Pitfalls

- Starting the clock when the rep first asks, not when the request is complete, punishes the desk for missing rep information.[^gitdd]
- Averages hide quarter-end queues; report the last two weeks separately, and don't leave one person to carry the peak.[^gitdd][^revopscoop]
- Chat-channel desks with no ticket leave no timestamps.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitdd]: GitLab Handbook, "Deal desk", modified 2026-10-12.
[^gitkpi]: GitLab Handbook, "Deal desk and order management KPI results", modified 2024-08-16 (fiscal 2023 data).
[^revopscoop]: RevOps Co-op, "Building a deal desk function in B2B", 2025-05-13 (practitioner).
[^sourcegraph]: Sourcegraph Handbook, deal desk and forecasting, undated.
