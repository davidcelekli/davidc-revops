---
type: Failure Mode
title: "Undefined lifecycle stages"
description: "MAL, MQL, SAL and SQL have no written, agreed definitions, so each team counts them differently."
status: stable
tags: [lead-lifecycle]
x-revops-severity: high
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: vis, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: fw2018, resource: /sources/forrester-demand-waterfall-2018.md }
  - { id: fw2021, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: mscale, resource: /sources/marketscale-13pct-mql-sql-2026.md }
  - { id: hubspot, resource: /sources/hubspot-lifecycle-stages.md }
  - { id: dsmal, resource: /sources/demandspring-mal.md }
  - { id: pedowitz, resource: /sources/pedowitz-sla-guide.md }
  - { id: glmops, resource: /sources/gitlab-marketing-ops-change.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/mql-acceptance-rate.md }
  - { rel: fix_verified_by, to: /metrics/lead-stage-conversion-rate.md }
  - { rel: causes, to: /failure-modes/stage-and-status-mixed.md }
  - { rel: causes, to: /failure-modes/stale-scoring-model.md }
---

# Undefined lifecycle stages

## What happens

Marketing reports MQLs that sales doesn't recognise, and arguments about lead quality never end.[^unsourced]
Conversion rates can't be compared over time or with anyone else. Even the most quoted benchmark
shows the problem: the "13% MQL to SQL" figure traces back to 2014 lead-to-opportunity data that
never used the words MQL or SQL.[^mscale]

## Signal

- A low or volatile [MQL acceptance rate](../metrics/mql-acceptance-rate.md).
- Two teams' dashboards showing different MQL counts for the same month.
- Disputes about "marketing-sourced" pipeline (see [pipeline credit disputed](pipeline-credit-disputed.md)).

## How to check

Ask for the written definitions (LLC-Q01). Compare the CRM stage field's values with the document.
Pull MQL counts from the marketing and the sales report for the same month and reconcile them.

## Fix

Agree common definitions first: that is the first step Forrester (SiriusDecisions) gives for using
its waterfall.[^fw2018] Write one definition per stage with an entry rule, an owner and an exit rule;
for example, a MAL has passed a basic fit check and is owned by marketing, but is not yet an MQL.[^dsmal]
Get marketing and sales leadership to sign it off, and add an acceptance rule: sales accepts or rejects
each MQL within a set time, with a reason (one vendor template uses 24 hours).[^pedowitz]

Put the rules into CRM automation, not guidance. Common snag: definitions get written but the
automation still runs the old rules. Treating each automation change as a tracked change, as GitLab
does for production automation, keeps the two in step.[^glmops] Owner: RevOps.

## How to verify the fix

The MQL acceptance rate steadies, both teams report the same monthly MQL count, and
[lead stage conversion rates](../metrics/lead-stage-conversion-rate.md) stop jumping between months.
In one agency's client data, companies with documented BDR-to-AE handoff criteria converted MQLs to
SQLs at 18.7%, against 11.2% without them (vendor data; a correlation).[^vis]

## What good looks like

- Each stage has one written definition with an entry rule, an owner and an exit rule, agreed by
  marketing and sales leadership.[^fw2018]
- The CRM's stage values match the document; HubSpot's defaults (Subscriber, Lead, MQL, SQL,
  Opportunity, Customer, Evangelist) are a starting point, not a definition.[^hubspot]
- Sales accepts or rejects each MQL with a reason, within a written time.[^pedowitz]
- Marketing and sales reports show the same MQL count for the same month.
- **By company type:** account-based and enterprise teams need stages for the buying group or
  opportunity, not only the individual lead; Forrester's 2021 waterfall moved to this.[^fw2021]
  Product-led companies also need a written rule for when a product user becomes a sales lead
  (see [self-serve and sales split](self-serve-and-sales-split.md)).

## Varies by segment

Early-stage companies can work from a one-page version (inference).[^unsourced] Enterprise and
account-based companies need account- or buying-group-level stages as well.[^fw2021]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^vis]: Visionary Marketing, "Demand gen funnel benchmarks 2026", April 2026 (vendor).
[^fw2018]: Forrester blog, "The Demand Waterfall: What Sales Operations Needs to Know", 2018-05-17.
[^fw2021]: Forrester, "Forrester debuts next-generation B2B Revenue Waterfall", 2021-05-04.
[^mscale]: MarketScale, "The oldest source for the 13% MQL to SQL benchmark never mentions MQLs", 2026-11-24.
[^hubspot]: HubSpot Knowledge Base, "Use contact and company lifecycle stages", updated 2026-10-20.
[^dsmal]: Demand Spring glossary, "Marketing accepted lead", undated (vendor).
[^pedowitz]: Pedowitz Group, "What SLAs should exist between sales and marketing", undated (vendor template).
[^glmops]: GitLab Handbook, marketing operations change management, read 2026-12-11.
