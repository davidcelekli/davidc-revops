---
type: Failure Mode
title: "Uneven lead distribution"
description: "Round robin ignores capacity, time off and ramping, so some reps are flooded while others wait."
status: stable
tags: [lead-lifecycle, routing]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hsrotate, resource: /sources/hubspot-rotate-owners.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
  - { id: bridge, resource: /sources/bridge-group-sdr-2025.md }
  - { id: tarbuck, resource: /sources/tarbuck-v-peninsula-2017.md }
  - { id: mcr, resource: /sources/mcreynolds-v-merrill-lynch-2012.md }
  - { id: mr120463, resource: /sources/gitlab-mr-sdr-routing-levels-2023.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/lead-distribution-balance.md }
  - { rel: fix_verified_by, to: /metrics/time-to-first-touch.md }
---

# Uneven lead distribution

## What happens

Leads go to reps who are on holiday, overloaded or still ramping, and wait there while other reps run
short. Rep comparisons become unfair because the reps received different leads (inference).[^unsourced]
The cause is often the default: built-in round robin splits records equally within a team and knows
nothing about capacity or tier.[^hsrotate]

At Peninsula Business Services, the skew came from a rule that rewarded recent results: premier
leads went to the best recent performers and seminars to those with a good
previous quarter; a long-serving salesman who had a weaker quarter and time off sick got no premier
leads and, for the first time, no seminar.[^tarbuck] The tribunal found the allocation neither deliberate nor
improper, only the firm's policy ([case](../cases/public-peninsula-performance-lead-allocation.md)).[^tarbuck]
At Merrill Lynch, departing brokers' accounts went to brokers with the best record of revenue and
client retention, and the accounts won could affect evaluations, pay and promotion.[^mcr] Black brokers
argued this made a cycle: those kept out of good teams generated less revenue, so won fewer accounts
in each later round.[^mcr] The court let them test that as a class but made no finding of discrimination,
and these were reassigned accounts, not leads
([case](../cases/public-merrill-lynch-account-distribution.md)).[^mcr]

## Signal

- A wide spread in [lead distribution balance](../metrics/lead-distribution-balance.md).
- A long [time to first touch](../metrics/time-to-first-touch.md) for some reps but not others.
- Leads assigned to people on leave.
- Top-tier lead share tracks last quarter's results rather than days available, so a rep back
  from sick leave gets none, as at Peninsula.[^tarbuck]

## How to check

Ask how round robin handles time off, capacity and new hires (LLC-Q14). Compare leads received per
rep with each rep's days available.

## Fix

- Weight the rotation by capacity, and pause reps who are on leave or over a cap.
- Give new hires a reduced share while they ramp; SDR ramp averaged about three months in the 2025
  Bridge Group survey (see [rep ramp time](../metrics/rep-ramp-time.md)).[^bridge] GitLab's
  published schedule gives a new SDR no leads in month 0, half the lead share in month 1 and the full
  share from month 2, on a quarter and then half of full quota ([case](../cases/public-gitlab-lead-ownership-rules.md)).[^mr120463]
- Balance by lead tier as well as by count.
- Built-in round robin assigns equally and only to active users, so weighting needs extra rules or a
  routing tool; such tools can also skip records already owned by an active member of the pool.[^hsrotate][^leandata]
- Owner: RevOps, with sales managers. Common snag: nobody updates availability, so the pauses don't
  happen (inference).[^unsourced]

## How to verify the fix

Lead distribution balance narrows, and time to first touch evens out across reps.

## What good looks like

- Reps on leave or over their cap are paused, and availability is kept up to date.
- The rotation is weighted by capacity, with a reduced share for ramping hires.
- Leads are balanced by tier as well as by count.
- The team knows what its CRM's built-in rotation does and doesn't do.[^hsrotate]
- **By company type:** inbound teams with several reps per segment need all of this. Named-account
  field teams don't rotate leads, and a team of two or three reps can manage with a simple rotation
  and a shared holiday calendar (inference).[^unsourced]

## Varies by segment

See the "By company type" line above.

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hsrotate]: HubSpot Knowledge Base, "Assign and rotate record owners using workflows", undated (vendor documentation).
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated (vendor documentation).
[^bridge]: The Bridge Group, "2025 SDR models and metrics report" (survey of 351 companies).
[^tarbuck]: Employment Tribunals (Manchester), "Mr L Tarbuck v Peninsula Business Services Ltd: 2404056/2014, Reserved Judgment and Reasons", 2017-05-10.
[^mcr]: US Court of Appeals for the Seventh Circuit, "McReynolds v. Merrill Lynch, Pierce, Fenner & Smith, Inc.", No. 11-3639, 2012-02-24.
[^mr120463]: GitLab, "SDR Lead Routing Levels Update" (handbook merge request 120463), 2023-02-27.
