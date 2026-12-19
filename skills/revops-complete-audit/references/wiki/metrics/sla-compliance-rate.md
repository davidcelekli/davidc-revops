---
type: Metric
title: "SLA compliance rate"
description: "Share of handoffs between teams that the receiving team acted on within its written service level, by handoff, team and period."
status: stable
tags: [handoffs, operations]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.revops-operating-system.sla_compliance_rate
x-revops-synonyms: ["service level compliance", "SLA attainment"]
x-revops-hint: "Items acted on within target / items whose target fell due in the period; an unanswered item past its deadline is a miss, one not yet due is pending."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, clock: business_hours, window: period, cohort: due_in_period, grain: handoff, excludes: [items_not_yet_due], splits: [team, tier], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glattn, resource: /sources/gitlab-support-attention-requests.md }
  - { id: gldd, resource: /sources/gitlab-deal-desk.md }
  - { id: glkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: glhours, resource: /sources/gitlab-deal-desk.md }
  - { id: glsdr, resource: /sources/gitlab-sales-development-sla.md }
  - { id: phsupport, resource: /sources/posthog-customer-support.md }
  - { id: freshworks, resource: /sources/freshworks-cx-benchmark-2026.md }
x-revops-relations:
  - { rel: measures, to: /connective/handoffs.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "month-end lookback and QBR" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "owns the definitions and the dashboard" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "builds the timers and reports for pre-sale handoffs" }
---

# SLA compliance rate

## Definition

Of the handoffs that had a written service level agreement (SLA) target in a period, the share the
receiving team acted on within target. It is one number per handoff and team: lead first touch,
marketing qualified lead (MQL) accept or dispute, deal desk response, order approval, kickoff or
support first response. Each handoff's speed has its own metric page; this page counts only hits
and misses. The targets themselves are on [Handoffs](../connective/handoffs.md#service-levels-between-teams).

## Formula

- **Per handoff and team:** items acted on within target ÷ items whose target time fell due in the
  period.
- **Clock:** state business or calendar hours and the time zone. One company's support targets
  count weekdays only;[^phsupport] one deal desk picks up complex requests after about 4pm the next
  business day, except at month and quarter end.[^glhours]
- **Start and stop:** the clock starts when the request is complete, as one deal desk's targets
  assume,[^gldd] and stops at the first action the target names (a reply, a decision, a booked
  kickoff).
- **First response and resolution are separate rates.** One deal desk sets a 6-business-hour
  response target and resolution targets of 8 to 48 hours.[^gldd]
- **Goal:** below 100%. One company aims for 95% achievement on support first response, so some
  breaches are expected.[^glattn]

For a weekly review, include only eligible items whose deadlines fell in the period. An unanswered item with an elapsed deadline is a miss. An item with a future deadline is pending. Validate the stop event against the governing policy by tier before classifying a breach. If the policy does not say whether automated acknowledgement counts, show both elapsed times and request clarification from the policy owner.[^unsourced]

## When and how it is measured

From timestamps on the record: lead assignment and first activity, case or approval steps, kickoff
dates, ticket times. Requests made in chat have no start time, so one deal desk takes requests only
as a case on the opportunity.[^glhours] In the maintainer's experience, compliance showed on CRM and
BI dashboards, with alerts to managers by team chat and email.[^operator] A reasonable default is a
monthly review by handoff and team, and weekly near quarter end for deal desk and order
approval.[^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One large, sales-led public company: support first response | goal of 95% achievement | handbook modified 2026-11-05 | [^glattn] | company target |
| Same company: deal desk case resolution | averaged 4h15 against a 6-hour target (met) | one quarter, 9,339 cases | [^gldd] | company-reported result |
| Same company: deal desk case resolution | averaged 8h16 against the same target (missed) | one quarter of fiscal 2023, 12,278 cases | [^glkpi] | company-reported result |
| Same company: SDR tasks | no more than 10% past due | handbook modified 2026-12-01 | [^glsdr] | company target |
| Software and internet companies on one support platform | median 92.5% of tickets resolved within service level | 2026 report; the vendor's own customers, consumer businesses included | [^freshworks] | vendor data |

The GitLab results are averages against a target, not compliance rates: one company met the same
target in one quarter and missed it in another.[^gldd][^glkpi] The vendor figure is not a B2B
norm.[^freshworks] No benchmark was found for compliance on lead, deal desk, order or kickoff
targets.

## What good looks like

- Every handoff with a written target has a compliance rate, reported monthly by team.[^operator]
- Response and resolution are reported separately.[^gldd]
- The goal is below 100%, for example 95%.[^glattn]
- Each speed rate has an accuracy partner, such as the share of approvals accepted downstream without rejection (one company targets 95%).[^glkpi]
- **By company type:** product-led companies with plan-tiered support report compliance per plan;[^phsupport] large sales-led companies report it per internal team.[^glsdr][^gldd]

## Pitfalls

- **Averages hide breaches.** An average inside target can still include many misses, as the
  GitLab figures above are averages; report the share within target.[^gldd][^glkpi]
- **Gaming the clock.** In our reasoning, a 100% goal invites restarting or not logging the clock;
  keep the goal below 100%, as one company does, and audit a sample.[^glattn][^unsourced]
- **No timestamps.** Requests made in chat can't be measured.[^glhours]
- **Speed without accuracy.** Fast approvals that get rejected later look good here; pair with an
  accuracy rate.[^glkpi]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glattn]: GitLab Handbook, "Support ticket attention requests", modified 2026-11-05.
[^gldd]: GitLab Handbook, "Deal desk" and order management service levels, modified 2026-10-12.
[^glkpi]: GitLab Handbook, "Deal desk and order management KPIs", modified 2024-08-16.
[^glhours]: GitLab Handbook, "Deal desk" support hours, modified 2026-10-12.
[^glsdr]: GitLab Handbook, "Sales development", modified 2026-12-01.
[^phsupport]: PostHog Handbook, "Customer support", undated (read 2026-12-11).
[^freshworks]: Freshworks, "Customer service benchmark report", 2026. Vendor data on its own customers.
