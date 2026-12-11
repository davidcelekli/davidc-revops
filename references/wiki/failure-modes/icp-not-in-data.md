---
type: Failure Mode
title: "ICP not usable in data"
description: "The ICP exists as a description, but the CRM has no reliable fields for it, so scoring, routing and territories can't use it."
status: stable
tags: [territories, segmentation]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: poyar, resource: /sources/pocus-poyar-pls-2023.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
  - { id: visionary, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: claygtme, resource: /sources/clay-gtm-engineering-2026.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/icp-segmentation-territories.md }
  - { rel: signalled_by, to: /metrics/deal-profile-by-segment.md }
  - { rel: fix_verified_by, to: /metrics/deal-profile-by-segment.md }
  - { rel: causes, to: /failure-modes/stale-scoring-model.md }
  - { rel: causes, to: /failure-modes/segments-dont-predict-deals.md }
---

# ICP not usable in data

## What happens

Everyone can describe the ideal customer, but the fields behind it are blank, stale or
inconsistent, so fit scores and routing guess. The cost shows up in hiring as well as routing:
Vanta's CRO hired sellers for inbound demand and found, 6–8 months later, that she had hired the
wrong profiles, because no data separated simple founder demand from mid-market and complex
demand.[^vanta]

## Signal

- Many accounts with blank size, industry or the domain measure the ICP depends on.
- Marketing and sales lists disagree about who is a target.
- Fit scores nobody trusts, and no conversion gap between high-fit and low-fit leads.[^unsourced]

## How to check

Ask ICP-Q01. Check how complete the ICP fields are on accounts created last quarter, and compare
conversion for high-fit and low-fit leads. In one vendor survey, companies with formal ICP scoring
converted MQLs to sales-qualified leads at 21.4%, against 9.8% without it, a correlation rather than
proof of cause.[^visionary]

## Fix

- Agree a short ICP on simple firmographic criteria, with marketing and sales together.[^poyar]
- Map each criterion to a CRM field with a source (form, enrichment or rep entry) and an owner.
  GTM engineering work typically runs in that order: data foundation, then ICP and propensity
  modelling, then activation (a vendor's framing).[^claygtme]
- Enrichment can fill fields at scale; one AI lab classifies every inbound account into custom
  industry categories and writes scoring fields to the CRM (vendor case study).[^clayanth]
- Owner: RevOps.
- Common snag: the domain measure that predicts deal size (in the maintainer's case, how many
  clients a firm managed) isn't sold by data vendors, so someone has to research it (inference).[^unsourced]

## How to verify the fix

ICP fields are complete on most new accounts, and won deals cluster in the high-fit band; the
[deal profile by segment](../metrics/deal-profile-by-segment.md) shows clear steps.[^unsourced]

## What good looks like

- The ICP is a short, written list of criteria that marketing and sales agreed together.[^poyar]
- Each criterion is a CRM field with a named source and owner.[^claygtme]
- Demand is tagged by type before sellers are hired for it.[^vanta]
- **By company type:** Product-led companies score fit at account level, grouping users into
  product-qualified accounts.[^poyar]

## Varies by segment

Matters most where the ICP rests on a domain-specific measure that data vendors don't carry, as in
the maintainer's vertical software example (inference).[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interview, 2026-12-10, generalised.
[^poyar]: Pocus, "Product-led sales AMA with Kyle Poyar", 2023-02-20 (vendor).
[^vanta]: First Round Review, In Depth, Stevie Case (CRO, Vanta), 2026-02-19 (practitioner).
[^visionary]: Visionary Marketing, "Demand gen funnel benchmarks 2026", 2026-04 (vendor survey).
[^claygtme]: Clay, "GTM engineering", 2026-04-21 (vendor).
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", undated (vendor case study).
