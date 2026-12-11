---
type: Failure Mode
title: "Routing rules nobody can explain"
description: "Routing logic is spread across tools, written in an order nobody documented, and changed without testing, so nobody can say why a lead went where it did."
status: stable
tags: [lead-lifecycle, routing]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: sfassign, resource: /sources/salesforce-assignment-rules.md }
  - { id: glmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: workato, resource: /sources/workato-lead-response.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/lead-reassignment-rate.md }
  - { rel: fix_verified_by, to: /metrics/lead-reassignment-rate.md }
  - { rel: causes, to: /failure-modes/owned-account-leads-misrouted.md }
  - { rel: causes, to: /failure-modes/unassigned-leads.md }
---

# Routing rules nobody can explain

## What happens

Rules pile up in the CRM, the marketing automation tool and scripts. Where the first matching rule
wins, as in Salesforce's built-in assignment rules, a new entry in the wrong place silently overrides
the ones below it.[^sfassign] Reps stop trusting routing and move leads by hand, and each manual fix
makes the logic harder to explain (inference).[^unsourced]

## Signal

- A high [lead reassignment rate](../metrics/lead-reassignment-rate.md).
- Nobody can produce the rule order, and leads carry no record of which rule assigned them.
- Teams dispute who owns a lead.

## How to check

Ask for the routing order and its change history (LLC-Q11). Pick ten recent leads and ask someone to
explain each assignment from the written rules.

## Fix

- Keep the rules in one place, in a written decision order: match to account, existing owner,
  partner, segment team, territory, person, fallback. Check the order against how the tool really
  evaluates rules (first match wins in Salesforce).[^sfassign]
- Log which rule fired on every lead.
- Treat every rule change as a tracked change, tested on a sample of past leads before it goes live;
  GitLab requires a change-management issue before any production automation changes.[^glmops]
- A dedicated routing tool can skip records already owned by an active member of the pool and
  reassign records from deactivated owners on a schedule (vendor documentation).[^leandata] In one
  vendor audit, companies with a routing tool also answered demo requests much faster; the figures
  are on [time to first touch](../metrics/time-to-first-touch.md).[^workato]
- Owner: RevOps. Common snag: a second tool keeps routing in parallel after the move.[^unsourced]

## How to verify the fix

The lead reassignment rate falls, and any recent assignment can be explained from the log.

## What good looks like

- All routing rules live in one place, in a written order that matches how the tool evaluates them.[^sfassign]
- Every lead records which rule assigned it.
- Each rule change is tracked, tested on past leads and logged.[^glmops]
- A sample of ten recent leads can be explained from the log without guesswork.
- **By company type:** matters more with several teams, products, regions or partner programmes; an
  early-stage company with one rep doesn't need it (inference).[^unsourced]

## Varies by segment

See the "By company type" line above.

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^sfassign]: Salesforce Help, "Set up assignment rules", undated (vendor documentation).
[^glmops]: GitLab Handbook, marketing operations change management, read 2026-12-11.
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated (vendor documentation).
[^workato]: Workato, "B2B lead response times across 114 companies", 2026-03-19 (vendor audit).
