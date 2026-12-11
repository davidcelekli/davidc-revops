---
type: Failure Mode
title: "Slow or untiered lead response"
description: "Hand-raisers wait as long as content downloads, or every lead waits too long for a first touch."
status: stable
tags: [lead-lifecycle]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hbr, resource: /sources/hbr-2011-short-life-online-leads.md }
  - { id: lrm2007, resource: /sources/insidesales-mit-lead-response-2007.md }
  - { id: workato, resource: /sources/workato-lead-response.md }
  - { id: glsla, resource: /sources/gitlab-sales-development-sla.md }
  - { id: sfflow, resource: /sources/salesforce-admin-funnel-velocity-2024.md }
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/time-to-first-touch.md }
  - { rel: fix_verified_by, to: /metrics/lead-stage-conversion-rate.md }
---

# Slow or untiered lead response

## What happens

High-intent leads go cold before anyone calls, so demand the company paid for is lost at the
handoff. The research is consistent on direction: companies that tried to reach a lead within an
hour were nearly seven times as likely to qualify it as those that tried an hour later.[^hbr] An older
vendor-run study with an MIT-affiliated author found the odds fell sharply within minutes.[^lrm2007]
Most companies are still slow: in a 2026 vendor audit of 114 companies, more than 99% did not respond
within five minutes.[^workato] Figures by cohort are on
[time to first touch](../metrics/time-to-first-touch.md).

## Signal

- A long median [time to first touch](../metrics/time-to-first-touch.md) for hand-raisers (demo and
  contact requests).
- One SLA for every kind of lead.
- Hand-raisers converting no better than other MQLs.

## How to check

Pull time to first touch by intent tier (LLC-Q05). Submit a test demo request, in and out of office
hours, and time the response.

## Fix

Tier the SLA by intent, as set out in [lead lifecycle](../connective/lead-lifecycle.md), which owns
the lead SLAs. Published examples all tier: GitLab gives new MQLs 2 working hours and lower-priority
leads 24 hours or 2 days;[^glsla] a Salesforce example gives "hot" MQLs 30 minutes and "warm" ones 60,
with alerts;[^sfflow] one vendor template routes and alerts a high-intent lead within 5 minutes.[^shoutex]

Route hand-raisers instantly with an alert, and report the SLA weekly by tier. A routing tool helps:
in the 2026 audit, companies with one answered in about 3.5 hours on average, against nearly 13
without.[^workato] Owner: SDR or sales leadership, with RevOps for routing. Common snag: routing gaps
outside business hours or across time zones (see [leads stuck unassigned](unassigned-leads.md)).

## How to verify the fix

Time to first touch for hand-raisers falls within the SLA, and their conversion to SQL rises on
[lead stage conversion rate](../metrics/lead-stage-conversion-rate.md).

## What good looks like

- Lead SLAs are written down by intent tier, and hand-raisers have the shortest clock.[^glsla][^sfflow]
- Hand-raisers get a first attempt within the hour.[^hbr]
- Time to first touch is reported weekly by tier, and a named owner follows up every breach.
- A test demo request sent at night or at the weekend meets the same SLA, or a written out-of-hours rule.
- **By company type:** inbound and inside-sales teams measure the hand-raiser SLA in minutes. Field
  teams with named accounts alert the account owner, where ownership matters more than speed
  (inference).[^unsourced]

## Varies by segment

See the "By company type" line above. Both speed studies measured web leads, and "qualify" meant a
conversation with a decision maker, not a sale.[^hbr][^lrm2007]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^hbr]: Oldroyd, McElheran and Elkington, "The Short Life of Online Sales Leads", Harvard Business Review, March 2011.
[^lrm2007]: InsideSales.com/MIT, "Lead Response Management Study" summary, 2007 (vendor summary; odds ratios).
[^workato]: Workato, "B2B lead response times across 114 companies", 2026-03-19 (vendor audit).
[^glsla]: GitLab Handbook, "Sales development response targets", read 2026-12-11.
[^sfflow]: Salesforce Admins blog, "Improve sales funnel velocity using Flow", 2024-10-24 (vendor example).
[^shoutex]: ShoutEx, "Marketing and sales SLA", 2026-09-26 (vendor).
