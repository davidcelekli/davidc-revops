---
type: Failure Mode
title: "Marketing measured on lead volume"
description: "Marketing's target is leads or MQLs, not pipeline, so volume rises while quality and sales acceptance fall."
status: stable
tags: [marketing, lead-lifecycle]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: vis, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: mql13, resource: /sources/marketscale-13pct-mql-sql-2026.md }
  - { id: pedguide, resource: /sources/pedowitz-sla-guide.md }
  - { id: rework, resource: /sources/rework-sla-template.md }
  - { id: fw2021, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: pql, resource: /sources/productled-pql.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/marketing.md }
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/mql-acceptance-rate.md }
  - { rel: fix_verified_by, to: /metrics/sourced-pipeline-share.md }
  - { rel: causes, to: /failure-modes/stale-scoring-model.md, note: "a volume target pushes the MQL threshold down" }
---

# Marketing measured on lead volume

## What happens

Marketing is targeted and paid on the number of leads or MQLs. The easiest way to hit the target is to lower the threshold or buy cheap leads, so volume rises while sales accepts and converts fewer.[^unsourced] In one vendor's 2025 dataset, lead volume rose 20% while the share of sellers missing quota rose from 69% to 78%; that shows the two can move apart, not that one caused the other.[^ebsta] Forrester's current revenue waterfall tracks opportunities with buying groups rather than individual leads.[^fw2021]

## Signal

MQL volume up while MQL acceptance falls below about 70%;[^operator] sales rejecting leads for fit; channels with the most leads showing the lowest win rates.[^ebsta]

## How to check

Ask what marketing's target is (MKT-Q03). Compare MQL volume, acceptance and MQL-to-opportunity conversion by quarter and by channel for the last four quarters.

## Fix

Move marketing's primary target from MQLs to pipeline it sourced, with a quality floor: an acceptance rate that, if missed, triggers a scoring review (one template audits scoring when more than 30% of MQLs are rejected for two months).[^rework] Judge channels on win rate and contract value as well as volume.[^ebsta] Owner: the head of marketing and the CRO, with RevOps defining the measures. Common snag: the pipeline measure is disputed, so agree the sourced-by rules first; see [Pipeline credit disputed between teams](pipeline-credit-disputed.md).

## How to verify the fix

Marketing-sourced pipeline holds or rises while MQL volume may fall, and MQL acceptance returns above the agreed floor within two quarters.

## What good looks like

- Marketing's target is pipeline, with lead volume as a diagnostic only.[^unsourced]
- MQL acceptance runs at about 70% or more; one template targets 70–90%.[^operator][^pedguide]
- Channels are compared on pipeline quality: one vendor index rates partner referral 1.3x and paid media 0.68x.[^ebsta]
- Funnel benchmarks quoted to justify targets name their stage definitions; the common 13% "MQL to SQL" figure was lead to opportunity.[^mql13]
- **By company type:** product-led companies score sign-ups on fit, value and intent rather than counting them;[^pql] companies with formal ICP scoring converted MQLs at about twice the rate of those without, in one agency's data (correlation).[^vis]

## Varies by segment

Worst in inbound-heavy mid-market teams with a large SDR function to feed.[^unsourced] Enterprise and account-based teams measure opportunities and buying groups instead of leads.[^fw2021]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks" (vendor).
[^vis]: Visionary Marketing, "Demand gen funnel benchmarks 2026", April 2026 (vendor client data).
[^mql13]: MarketScale, "The oldest source for the 13% MQL to SQL benchmark never mentions MQLs", 2026-11-24.
[^pedguide]: The Pedowitz Group, "What SLAs should exist between sales and marketing", undated.
[^rework]: Rework, "Marketing–sales SLA template", updated 2026-05-04.
[^fw2021]: Forrester press release, B2B Revenue Waterfall, 2021-05-04.
[^pql]: ProductLed, "How to define PQLs", 2021-09-02 (vendor).
