---
type: Failure Mode
title: "Segments that don't predict the deal"
description: "Segment lines are set on an easy measure (often headcount) that doesn't match deal size or buying process, so teams, pricing and coverage are aimed at the wrong accounts."
status: stable
tags: [territories, segmentation]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: gartner, resource: /sources/gartner-midsize-enterprise.md }
  - { id: bvp, resource: /sources/bvp-scaling-to-100m.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
  - { id: abel, resource: /sources/lenny-abel-enterprise-2025.md }
  - { id: anthropicorg, resource: /sources/stripe-sessions-2025-all-systems-grow.md }
  - { id: toast, resource: /sources/toast-10k-fy25.md }
  - { id: procore, resource: /sources/procore-10k-fy25.md }
  - { id: tunguz, resource: /sources/tunguz-pipeline-analysis-2022.md }
x-revops-relations:
  - { rel: occurs_in, to: /connective/icp-segmentation-territories.md }
  - { rel: signalled_by, to: /metrics/deal-profile-by-segment.md }
  - { rel: fix_verified_by, to: /metrics/deal-profile-by-segment.md }
  - { rel: causes, to: /failure-modes/unbalanced-territories.md }
---

# Segments that don't predict the deal

## What happens

Segments are drawn on a generic measure, usually headcount, or copied from a published definition
whose author calls the lines arbitrary.[^gartner] Deals in one segment look like deals in the next,
or vary wildly within one, so sellers, coverage and pricing are sized for the wrong deals.[^unsourced]
Vanta's CRO describes the hiring version: sellers hired for inbound demand turned out to be the wrong
profiles, because no data separated simple demand from mid-market and complex demand.[^vanta]

## Signal

- Deal size and cycle overlap heavily between segments in
  [deal profile by segment](../metrics/deal-profile-by-segment.md).
- Frequent exceptions and manual moves between segment teams.[^unsourced]

## How to check

Ask ICP-Q02 and ICP-Q08. Compute deal profile by segment for the last year, reading close rate and
cycle length together.[^tunguz]

## Fix

- Test candidate measures against won deals: revenue, a domain measure (in the maintainer's vertical
  software example, clients managed), or spend for usage-priced products.[^operator] Public vertical
  companies do this: Toast organises acquisition by customer size, type and geography, and Procore prices
  on construction volume.[^toast][^procore]
- Consider buyer type as well as size; Anthropic's revenue org split enterprise into digital
  natives, traditional enterprises and public sector.[^anthropicorg]
- Redraw lines where deal profiles step clearly, and tie each segment to contract value and churn.[^bvp]
- Owner: RevOps with finance.
- Common snag: the better measure isn't in the data yet (see
  [ICP not usable in data](icp-not-in-data.md)).[^unsourced]

## How to verify the fix

Deal profile by segment shows deal size and cycle really differ between segments.[^operator]

## What good looks like

- The segmentation measure is the one that best predicts deal size, checked against deal data.[^operator]
- Segment lines come from the company's own deal data, not a published size definition.[^gartner]
- Each segment has its own payback target, shorter for SMB than enterprise.[^bvp]
- **By company type:** vertical companies often segment on a domain measure.[^operator][^toast] Some
  early-stage advisers argue against a mid-market middle at all: choose SMB or enterprise.[^abel]

## Varies by segment

Matters most in vertical markets, where a domain measure beats headcount, and in usage-priced
businesses, where spend grows after the first sale (inference).[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interview, 2026-12-10, generalised.
[^gartner]: Gartner glossary, "Midsize enterprise", undated.
[^bvp]: Bessemer Venture Partners, "Scaling to $100 million", 2021-09-21.
[^vanta]: First Round Review, In Depth, Stevie Case (CRO, Vanta), 2026-02-19 (practitioner).
[^abel]: Lenny's Podcast, "$1M to $10M: The enterprise sales playbook with Jen Abel", 2025-11-09 (practitioner).
[^anthropicorg]: Stripe Sessions, "All systems grow", 2025, with Kate Jensen (Anthropic) (practitioner).
[^toast]: Toast, Form 10-K for the year ended 2025-12-31.
[^procore]: Procore, Form 10-K for fiscal 2025.
[^tunguz]: Tomasz Tunguz, "Pipeline analysis playbook", 2022-08-18 (practitioner).
