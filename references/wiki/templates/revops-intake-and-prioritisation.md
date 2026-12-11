---
type: Template
title: "RevOps intake and prioritisation"
description: "A request form, a scoring model and service-level tiers for the work RevOps is asked to do: reports, fields, automations, routing changes and data fixes."
status: stable
tags: [template, revops-team, intake]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: gitlabsys, resource: /sources/gitlab-sales-systems.md }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: a16zrevops, resource: /sources/a16z-how-much-invest-revops-2025.md }
  - { id: rcoop25, resource: /sources/revops-coop-state-2025.md }
x-revops-relations:
  - { rel: implements, to: /connective/revops-team-design.md }
  - { rel: implements, to: /connective/systems.md }
  - { rel: implements, to: /failure-modes/untested-automation-changes.md }
  - { rel: implements, to: /metrics/sla-compliance-rate.md }
  - { rel: owned_by, to: /roles/revops-leader.md }
---

# RevOps intake and prioritisation

## Purpose

Requests reach RevOps through chat, hallway talk and executives' messages. Without one front door, the loudest request wins and nobody can see the backlog. This template gives one form, one scoring rule and clear service tiers. It supports the team design on [RevOps team design](../connective/revops-team-design.md) and feeds the [Automation change-control checklist](automation-change-control-checklist.md) for anything that changes the CRM.

Everything below is a default to adapt. No source here measures what a good RevOps backlog looks like.

## Template

### 1. Request form

| Field | Type | Required | Notes |
|---|---|---|---|
| Requester and team | lookup | yes | |
| Business owner who will sign off | lookup | yes | often the requester's manager |
| Request type | picklist | yes | report or dashboard; new field; automation or routing change; data fix or import; tool or integration; process or policy; access |
| What problem does this solve? | text | yes | one or two sentences, no solution yet |
| Who is affected, and how many people | text | yes | |
| What happens if we do nothing | text | yes | |
| Metric or revenue at stake | text | yes | for example "renewals worth ___ not visible" |
| Deadline and why | date and text | no | a real date tied to a launch, board meeting or quarter end |
| Links: report, record, screenshot | url | no | |
| Compliance or audit related? | yes or no | yes | routes to the change-record path |

Requests come in as tickets, not direct messages. GitLab's deal desk works the same way: requests go through a case on the record, not direct messages.[^gitdd] Every CRM change at GitLab starts as an issue and is signed off by the business owner who asked for it.[^gitlabsys]

### 2. Scoring

Score each request from 1 to 5 on four factors, then compute `priority = (impact × reach × urgency) ÷ effort`.

| Factor | 1 | 3 | 5 |
|---|---|---|---|
| Impact | nice to have | improves a team's weekly work | revenue, forecast or compliance at risk |
| Reach | one person | one team | several teams or leadership |
| Urgency | no date | this quarter | this week, or a hard external date |
| Effort (divides) | under a day | under two weeks | more than a month |

Override rules:

- Data or compliance incidents skip the queue (tier P1 below).
- Anything that changes a metric definition also needs sign-off from the metric's owner.
- Executive requests are scored the same way; the score is published, so the trade-off is visible.

### 3. Service-level tiers

| Tier | Example | First response | Target to resolve |
|---|---|---|---|
| P1 incident | routing broken, leads unassigned; data loss; forecast report wrong before a board meeting | 2 business hours | same day, or a rollback |
| P2 small | access, a report tweak, a field added to a layout | 1 business day | 3 business days |
| P3 standard | new report or dashboard, simple automation | 2 business days | scheduled into the next release |
| P4 project | new object, new tool, territory redesign, comp plan build | 1 week | planned in the quarterly roadmap |

### 4. Cadence

- **Weekly triage (30 minutes):** score new requests, assign tiers, reject or merge duplicates.
- **Weekly release:** P2 and P3 items ship in a scheduled window. GitLab ships CRM changes weekly, with sign-offs due two days before.[^gitlabsys]
- **Quarterly roadmap:** P4 projects agreed with sales, marketing, CS and finance leaders.
- **Monthly report:** requests in, closed, backlog age by tier, and share closed within target.

## How to adapt

- **One-person RevOps:** keep the form and the P1 rule; drop scoring and let the revenue leader rank the top five weekly.
- **Larger teams:** route by request type to the right specialist (systems, analytics, deal desk, enablement). Staffing guidance varies by stage; one investor framework suggests about one RevOps person per 5 account executives early and about one per 10 at 51–150 account executives.[^a16zrevops]
- **Audit-controlled companies:** mark compliance requests and keep the change record with the ticket.

## Pitfalls

- A form so long that people go back to chat. Keep required fields to the ones above.
- Scoring done once and never revisited, so old P3 items rot. Close anything older than ___ days with a note.
- No capacity left for maintenance. Reserve a share of each sprint for data quality and retiring old automations; legacy automations causing unexpected behaviour are a commonly named problem.[^rcoop25]
- Fixing symptoms one request at a time. Group requests by root cause each month.

[^gitlabsys]: GitLab Handbook, sales systems change management.
[^gitdd]: GitLab Handbook, Deal Desk.
[^a16zrevops]: Andreessen Horowitz, how much should I invest in RevOps?, 2025.
[^rcoop25]: RevOps Co-op, the 2025 state of RevOps survey.
