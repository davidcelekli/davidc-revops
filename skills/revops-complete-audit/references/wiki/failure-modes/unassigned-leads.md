---
type: Failure Mode
title: "Leads stuck unassigned"
description: "Leads that match no routing rule, arrive out of hours, or belong to someone who has left sit with a default owner or in a queue nobody watches."
status: stable
tags: [lead-lifecycle, routing]
x-revops-severity: high
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: sfassign, resource: /sources/salesforce-assignment-rules.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: hsrotate, resource: /sources/hubspot-rotate-owners.md }
  - { id: hbr, resource: /sources/hbr-2011-short-life-online-leads.md }
  - { id: workato, resource: /sources/workato-lead-response.md }
  - { id: gitllc, resource: /sources/gitlab-handbook-lead-lifecycle.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/unassigned-lead-rate.md }
  - { rel: fix_verified_by, to: /metrics/time-to-assignment.md }
  - { rel: causes, to: /failure-modes/slow-untiered-lead-response.md }
---

# Leads stuck unassigned

## What happens

A lead that matches no rule falls through to a default owner. In Salesforce's built-in rules that is
the default web-to-lead owner or the administrator who ran the import, often someone who never works
leads.[^sfassign] Nobody works it, and the SLA clock runs unseen. Audits of inbound response show the
end result: in HBR's 2011 audit 23% of companies never replied to a web lead, and in a 2026 vendor
audit nearly one in five never replied by email.[^hbr][^workato]

## Signal

- A rising [unassigned lead rate](../metrics/unassigned-lead-rate.md).
- Leads owned by admins, integration users or people who have left.
- A longer [time to assignment](../metrics/time-to-assignment.md) at weekends or in other time zones.

## How to check

Count routable leads by owner type (LLC-Q13). Send test leads that match no rule, or arrive out of
hours, and see where they land.

## Fix

- Give every route a named fallback owner and a watched queue with its own SLA, and set the CRM's
  default owner on purpose.[^sfassign]
- Set out-of-hours cover.
- Reassign leads when an owner leaves; routing tools can find records owned by deactivated users and
  reroute them on a schedule.[^leandata] Built-in round robin assigns only to active users, which
  covers new leads but not leads already owned.[^hsrotate] GitLab's published rule treats a lead
  owner leaving or changing role as a routing event: each lead is reassigned by its status, and
  qualifying or qualified leads go to an inactive-user queue
  ([case](../cases/public-gitlab-lead-ownership-rules.md)).[^gitllc]
- Alert daily on unassigned leads.
- Owner: RevOps. Common snag: the fallback owner is a person who has since changed role
  (inference).[^unsourced]

## How to verify the fix

The unassigned lead rate stays near zero, and time to assignment is the same at weekends as on
weekdays, or meets a written out-of-hours rule.

## What good looks like

- Every routing path ends in a named fallback owner or a watched queue with its own SLA.
- The CRM's default owner for unmatched leads is set on purpose and watched.[^sfassign]
- No routable lead is owned by an integration user or someone who has left.[^leandata][^gitllc]
- A daily alert keeps the unassigned lead rate near zero.
- **By company type:** companies across several time zones need follow-the-sun cover; a small team
  with one inbox can meet this with one watched queue (inference).[^unsourced]

## Varies by segment

See the "By company type" line above.

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^sfassign]: Salesforce Help, "Set up assignment rules", undated (vendor documentation).
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated (vendor documentation).
[^hsrotate]: HubSpot Knowledge Base, "Assign and rotate record owners using workflows", undated (vendor documentation).
[^hbr]: Oldroyd, McElheran and Elkington, "The Short Life of Online Sales Leads", Harvard Business Review, March 2011.
[^workato]: Workato, "B2B lead response times across 114 companies", 2026-03-19 (vendor audit).
[^gitllc]: GitLab Handbook, "Lead Lifecycle Management", 2025-09-18.
