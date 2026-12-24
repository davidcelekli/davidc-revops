---
type: Failure Mode
title: "Pipeline credit disputed between teams"
description: "Marketing, business development, sales and partners each claim the same pipeline, because who sourced it and how it arrived are mixed in one field or overwritten."
status: stable
tags: [marketing, sdr, reporting]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: hsattr, resource: /sources/hubspot-attribution-reports.md }
  - { id: sixsense, resource: /sources/6sense-buyer-experience-2025.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: validity, resource: /sources/validity-crm-data-2025.md }
  - { id: fw2018, resource: /sources/forrester-demand-waterfall-2018.md }
  - { id: iconiq, resource: /sources/iconiq-gtm-2026.md }
x-revops-relations:
  - { rel: signalled_by, to: /metrics/registration-conflict-rate.md, note: "two partners, or a partner and a rep, claim the same deal" }
  - { rel: signalled_by, to: /metrics/partner-credit-coverage.md, note: "partner credit with no active registration behind it" }
  - { rel: occurs_in, to: /areas/marketing.md }
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/sourced-pipeline-share.md }
  - { rel: fix_verified_by, to: /metrics/metric-definition-coverage.md }
---

# Pipeline credit disputed between teams

## What happens

Each team reports its own "sourced pipeline", and the totals add up to more than the pipeline that exists, so budget and headcount decisions rest on whichever report is loudest.[^unsourced] The usual cause is one lead-source field that mixes who created the demand with the channel it came through, and that later touches or imports overwrite. Touch-based attribution makes it worse: first-touch, last-touch, linear and time-decay models each give credit differently, and a report that doesn't name its model invites a fight.[^hsattr] Forrester's demand-waterfall guidance starts from the same point: marketing and sales must agree common definitions first.[^fw2018]

## Signal

Sourced-pipeline shares that sum to more than 100%; marketing and sales presenting different numbers for the same quarter; lead source blank or "list import" on many records.[^unsourced]

## How to check

Ask MKT-Q05 and MKT-Q06. Pull last quarter's opportunities with their source fields and field history: count how many are blank, changed after creation, or set to an import value.

## Fix

Split the field in two: sourced-by (marketing, business development, account executive, partner, product, customer) and channel, both fixed lists, with sourced-by locked at creation (inference; no source states the two-field rule).[^unsourced] Require a lead source on import with a validation rule, and put changes to the automation that sets it through change management, as one public company does.[^gitmops] Report influence separately with a named attribution model.[^hsattr] Owner: RevOps, with marketing and sales leaders signing off the definitions.[^fw2018] Common snag: historical data can't be fixed, so start a clean series from a date.

## How to verify the fix

One sourced-pipeline report, with the definition written on it, is accepted by marketing, sales and finance, and the share of opportunities with a blank or changed sourced-by value falls close to zero.

## What good looks like

- Sourced-by and channel are separate fixed-list fields on every lead and opportunity.[^unsourced]
- A lead source is required on import.[^gitmops]
- Attribution (influence) reports name their model: first touch, last touch, linear, time decay or data-driven.[^hsattr]
- The team knows sourced counts miss pre-contact influence, where most of the buying journey happens.[^sixsense]
- **By company type:** partner-heavy platforms split partner-sourced from partner-influenced, because partners can be involved in about half of revenue, as at HubSpot.[^hubspot]

## Varies by segment

Most acute where several teams create pipeline: in high-growth companies, sales and channel together generate 60–80% of pipeline and marketing 15–20%, so three or more teams claim it.[^iconiq] Poor CRM data makes it worse everywhere: in one vendor survey, 76% said less than half their CRM data was accurate and complete.[^validity]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitmops]: GitLab Handbook, "Marketing operations", modified 2026-11-04.
[^hsattr]: HubSpot Knowledge Base, "Create attribution reports", 2026-12-04 (vendor documentation).
[^sixsense]: 6sense, "2025 B2B Buyer Experience Report" (vendor; nearly 4,000 buyers).
[^hubspot]: HubSpot, Form 10-K for fiscal 2025, filed 2026-02-11.
[^validity]: Validity, "State of CRM Data Management in 2025", 2025-07-10 (vendor survey).
[^fw2018]: Forrester blog on the Demand Waterfall, 2018-05-17.
[^iconiq]: ICONIQ, "State of Go-to-Market 2026" (150+ GTM leaders).
