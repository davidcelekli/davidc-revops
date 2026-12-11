---
type: Failure Mode
title: "SLA breaches not tracked"
description: "Service levels between teams are written down but nobody measures them, so breaches go unseen, managers aren't alerted and the targets stop meaning anything."
status: stable
tags: [handoffs, operations]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glattn, resource: /sources/gitlab-support-attention-requests.md }
  - { id: gldd, resource: /sources/gitlab-deal-desk.md }
  - { id: glkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: glhours, resource: /sources/gitlab-deal-desk.md }
  - { id: glsdr, resource: /sources/gitlab-sales-development-sla.md }
  - { id: phsupport, resource: /sources/posthog-customer-support.md }
  - { id: sfagentsup, resource: /sources/salesforce-agentforce-support-lessons-2025.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/handoffs.md }
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: occurs_in, to: /areas/deal-desk.md }
  - { rel: occurs_in, to: /areas/customer-support.md }
  - { rel: signalled_by, to: /metrics/sla-compliance-rate.md }
  - { rel: fix_verified_by, to: /metrics/sla-compliance-rate.md }
  - { rel: signalled_by, to: /metrics/time-to-first-touch.md }
  - { rel: signalled_by, to: /metrics/deal-desk-turnaround-time.md }
  - { rel: causes, to: /failure-modes/slow-untiered-lead-response.md }
---

# SLA breaches not tracked

## What happens

A company writes service level agreements (SLAs) between its teams: lead response, marketing
qualified lead (MQL) acceptance, deal desk, order approval, kickoff, support. Nobody measures them.
Requests arrive by chat or email with no start time, so a breach can't be seen; this is why one
deal desk accepts requests only as a case on the opportunity.[^glhours] Managers hear of slow
handoffs from an angry rep or customer, not from a report, and in our reasoning the targets then
stop meaning anything.[^unsourced] The service levels themselves are on
[Handoffs](../connective/handoffs.md#service-levels-between-teams).

## Signal

- Nobody can say what share of last month's handoffs met their target.[^unsourced]
- Requests to the deal desk or order management come by direct message, not a case on the record.[^glhours]
- No dashboard shows compliance by team, and no alert reaches a manager at breach.[^operator]
- The written goal is 100%, or there is no written escalation point.[^glattn]

## How to check

Ask HND-Q07, HND-Q08 and HND-Q09. Pick three handoffs, for example lead first touch, deal desk
requests and support first response. For each, ask for last month's
[SLA compliance rate](../metrics/sla-compliance-rate.md) and look for the timestamps it would be
built from. A reasonable extra test is to send a lead through the website and time the
reply.[^unsourced]

## Fix

- **One request channel per handoff, with timestamps:** deal desk requests as a case on the
  opportunity, not direct messages.[^glhours]
- **Write each target with its clock:** first response and resolution, business or calendar hours,
  time zone, and when the clock starts. One deal desk's targets assume a complete request.[^gldd]
- **A dashboard by handoff and team, and alerts to the receiving manager** at or before breach.
  This is how the maintainer's teams tracked breaches.[^operator]
- **A written escalation point:** one hour past the first-response target in support, or 24 hours
  unresolved on the deal desk, at one company.[^glattn][^gldd]
- **A goal below 100%,** such as 95% achievement.[^glattn]
- **An accuracy check beside each speed target,** so the clock isn't met by rubber-stamping.[^glkpi]
- **Review a sample of breached cases,** not just the rate, as Salesforce does with conversations
  its support agent hands to a person.[^sfagentsup]
- **Owner:** RevOps builds the timers, dashboards and alerts; each receiving team's manager owns
  their compliance.[^operator]
- **Common snag:** too many alerts to too many people get ignored. A reasonable default is to alert
  the receiving manager only and escalate at one written point.[^unsourced]

## How to verify the fix

Every handoff in scope has a compliance rate for each of the last three months, and managers can
show alerts they received and what they did.[^operator] Compliance holds near its goal, and
breaches fall where causes were fixed.[^unsourced]

## What good looks like

- Each service level between teams has a compliance rate, reported monthly by handoff and team.[^operator]
- Every handoff request has a start and an end timestamp in a system, not in chat.[^glhours]
- Unresolved items escalate at a written point.[^glattn][^gldd]
- **By company type:** large sales-led companies publish targets per internal team and track results against them;[^glsdr][^gldd][^glkpi] product-led companies with plan-tiered support track compliance per plan.[^phsupport]

## Varies by segment

Worst where many teams hand work to each other, as at mid-market and enterprise companies with
separate sales development (SDR), account executive (AE), deal desk, order and customer success
(CS) teams.[^unsourced] In complex deals, quarter-end volume makes untracked deal desk delays
costly; one deal desk keeps working late requests at month and quarter end.[^glhours]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glattn]: GitLab Handbook, "Support ticket attention requests", modified 2026-11-05.
[^gldd]: GitLab Handbook, "Deal desk" and order management service levels, modified 2026-10-12.
[^glkpi]: GitLab Handbook, "Deal desk and order management KPIs", modified 2024-08-16.
[^glhours]: GitLab Handbook, "Deal desk" support hours, modified 2026-10-12.
[^glsdr]: GitLab Handbook, "Sales development", modified 2026-12-01.
[^phsupport]: PostHog Handbook, "Customer support", undated (read 2026-12-11).
[^sfagentsup]: Salesforce, "Agentforce customer support lessons learned", 2025-04-22. Company-reported.
