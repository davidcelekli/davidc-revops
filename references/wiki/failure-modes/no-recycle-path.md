---
type: Failure Mode
title: "No path back from nurture"
description: "Leads that say \"not now\" go into nurture and never come back to sales, or come back without their history."
status: stable
tags: [lead-lifecycle]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
  - { id: pedowitz, resource: /sources/pedowitz-sla-guide.md }
  - { id: hubspot, resource: /sources/hubspot-lifecycle-stages.md }
  - { id: dsmal, resource: /sources/demandspring-mal.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/recycled-lead-reactivation-rate.md }
  - { rel: fix_verified_by, to: /metrics/recycled-lead-reactivation-rate.md }
---

# No path back from nurture

## What happens

A lead that says "not now" goes into nurture with no reason and no return date. It never comes back
to sales, or it comes back looking new, so the company pays again for attention it already had and
the rep starts cold.[^unsourced]

## Signal

- A low or unmeasured [recycled lead reactivation rate](../metrics/recycled-lead-reactivation-rate.md).
- Leads in nurture with no reason code and no cooling period (the gap the fix below closes).
- Accepted leads with no end state: neither SQL, disqualified with a reason, nor recycled. SLA templates
  expect one of the three within 7–10 days.[^shoutex][^pedowitz]

## How to check

Ask what happens to a "not now" (LLC-Q07). Sample twenty leads sent to nurture last year: does each
carry a reason and a return date, and did any come back? For those that came back, can the rep see
the earlier history?

## Fix

Give nurture a reason code and a cooling period. Reset decayed scores, and let leads re-enter at
MAL or MQL with their history visible. Owner: marketing operations, with RevOps. Common snag:
recycled leads double-counted as new.[^operator]

Write the end states into the lead SLA: every accepted lead becomes an SQL, is disqualified with a
reason, or is recycled by a set day.[^shoutex] Keep "bad timing" as a lead status, not a stage, so the
lead keeps the highest stage it reached; HubSpot ships "Bad Timing" as a default status value.[^hubspot]
A MAL (a lead that passed a basic fit check) is the natural re-entry point: good enough to nurture,
not yet an MQL.[^dsmal]

## How to verify the fix

The recycled lead reactivation rate is reported and rises, and a sample of returning leads shows
their earlier history and reason code.

## What good looks like

- Every lead sent to nurture has a reason code and a cooling period.[^operator]
- Every accepted lead reaches SQL, disqualified-with-reason or recycled within the SLA window.[^shoutex]
- Returning leads re-enter at MAL or MQL with their earlier history visible to the rep.[^operator]
- Recycled leads are counted separately, not as new.[^operator]
- **By company type:** matters most where buying cycles are long and budgets seasonal; with short,
  simple deals a "not now" lead is often just re-scored (inference).[^unsourced]

## Varies by segment

See the "By company type" line above. No source measures the difference by segment.

[^operator]: Operator interview, 2026-12-10, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^shoutex]: ShoutEx, "Marketing and sales SLA", 2026-09-26 (vendor).
[^pedowitz]: Pedowitz Group, "What SLAs should exist between sales and marketing", undated (vendor template).
[^hubspot]: HubSpot Knowledge Base, "Use contact and company lifecycle stages", updated 2026-10-20.
[^dsmal]: Demand Spring glossary, "Marketing accepted lead", undated (vendor).
