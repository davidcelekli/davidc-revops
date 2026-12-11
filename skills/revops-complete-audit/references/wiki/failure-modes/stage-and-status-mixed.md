---
type: Failure Mode
title: "Stage and status mixed up"
description: "One field tries to say both how far a lead has come and what a rep is doing with it, so leads get stuck or lose their history."
status: stable
tags: [lead-lifecycle]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hubspot, resource: /sources/hubspot-lifecycle-stages.md }
  - { id: pedowitz, resource: /sources/pedowitz-sla-guide.md }
  - { id: dreamdata, resource: /sources/dreamdata-win-rate.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/lead-disposition-coverage.md }
  - { rel: fix_verified_by, to: /metrics/lead-disposition-coverage.md }
  - { rel: causes, to: /failure-modes/no-recycle-path.md }
---

# Stage and status mixed up

## What happens

Reps move a lead's stage backwards to recycle it, or add stage values such as "attempting". Funnel
reports lose the record of how far a lead once got, so stage conversion rates understate the funnel
(inference).[^unsourced]

## Signal

- Stage values that describe activity rather than progress.
- Field history showing stages that went backwards.
- Low [lead disposition coverage](../metrics/lead-disposition-coverage.md): leads being worked with no
  status, or sitting in SAL with no activity for weeks.

## How to check

List the values of the stage and status fields (LLC-Q04). Check field history for backward stage
moves and who made them.

## Fix

Separate the two fields. HubSpot ships them separately: automatic updates move lifecycle stage
forward only (moving back means clearing the value first), and lead status holds working states such
as Attempted to Contact, Connected, Unqualified and Bad Timing.[^hubspot] Make the stage forward-only
and use status, with reason codes, for working, nurture, recycled and disqualified. Require a reason on
every rejection.[^pedowitz] Decide once how disqualified and duplicate records count in reports, and
apply it consistently.[^dreamdata] Owner: RevOps. Common snag: old reports built on the mixed field
break and need rebuilding (inference).[^unsourced]

## How to verify the fix

Lead disposition coverage rises, and field history shows no backward stage moves except recorded
admin corrections.

## What good looks like

- Lifecycle stage and lead status are separate fields; stage values describe progress only.[^hubspot]
- The stage moves forward only.[^hubspot]
- Recycled, nurtured and disqualified leads keep the highest stage reached, because the stage never
  moves back on its own.[^hubspot] Every rejected MQL carries a reason.[^pedowitz]
- Every lead being worked has a status value.
- **By company type:** account-based and enterprise teams also need a stage at company level, kept
  apart from the contact's status; HubSpot provides lifecycle stages on both contacts and companies.[^hubspot]

## Varies by segment

Applies everywhere; see the "By company type" line above.

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hubspot]: HubSpot Knowledge Base, "Use contact and company lifecycle stages", updated 2026-10-20 (vendor documentation).
[^pedowitz]: Pedowitz Group, "What SLAs should exist between sales and marketing", undated (vendor template).
[^dreamdata]: Dreamdata, "How to calculate and improve your B2B win rate", 2026-10-30 (vendor).
