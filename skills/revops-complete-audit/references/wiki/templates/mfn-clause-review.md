---
type: Template
title: "MFN clause review"
description: "A review sheet for most-favoured-customer (MFN) pricing clauses: what the clause compares, what triggers it, its carve-outs, who approves it and how it is tracked after signature."
status: draft
tags: [template, deal-desk, pricing, legal]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-24T00:00:00Z" }
sources:
  - { id: gsar, resource: /sources/gsar-552-238-81-price-reductions.md }
  - { id: onestream, resource: /sources/onestream-10k-2025.md }
  - { id: uipath, resource: /sources/uipath-10k-fy2026.md }
  - { id: ni, resource: /sources/national-instruments-10k-2022.md }
  - { id: cma, resource: /sources/cma-vabeo-guidance-2022.md }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
x-revops-relations:
  - { rel: implements, to: /areas/deal-desk.md }
  - { rel: implements, to: /failure-modes/side-terms-outside-deal-desk.md }
  - { rel: implements, to: /failure-modes/unclear-discount-authority.md }
  - { rel: applies_to, to: /segments/enterprise.md }
  - { rel: applies_to, to: /segments/complex-deal.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "deal desk tracks it; legal drafts it; finance approves it" }
---

# MFN clause review

## Purpose

A most-favoured-customer or most-favoured-nation (MFN) clause promises a customer prices or terms no worse than the seller gives others. It is a pricing promise that lasts as long as the contract, so it belongs in the [discount approval matrix](discount-approval-matrix.md) as a non-standard term and on the deal desk's list of obligations to track after signature.

Who asks for it, from public filings:

- Software companies' annual reports name MFN or most-favoured-customer pricing among the terms government and highly regulated customers may demand, often less favourable than private-sector terms.[^onestream][^uipath]
- One test-and-measurement company says very large customers often require MFN pricing alongside large discounts and extended payment terms, and that it tries to limit how many contracts carry such terms.[^ni]

None of the filings read for this page quantifies what an MFN clause cost the company.

How one works, from the US federal schedule clause: the seller and the contracting officer agree a "basis of award" customer and the Government's price relationship to it; a price cut to that customer that disturbs that relationship, a lower price list, or better discounts than the documents show triggers a matching reduction for government buyers, which must be reported within 15 calendar days.[^gsar] Sales to federal agencies and documented billing errors are carved out.[^gsar]

Competition law can limit these clauses. UK guidance treats a wide retail parity (MFN) clause as a hardcore restriction that removes the block exemption, but does not treat wide parity in upstream business-to-business markets as hardcore; other parity clauses are exempt when both parties' market shares are 30% or below.[^cma] Rules differ in other countries; ask counsel.

## Template

The default positions below are suggestions to adapt, not legal advice.

### 1. What the clause says

| Element | This deal | Default position |
|---|---|---|
| Who is compared (all customers, a named class, a basis-of-award customer) | | a narrow, named class of similar customers |
| What is compared (unit price, net price after discounts, total terms) | | unit price for the same product, volume and term |
| Volume, term and product conditions for "similar" | | same or smaller volume, same term, same products |
| Trigger (new price list, a better deal to a compared customer) | | |
| Remedy (price reduction going forward, refund, right to terminate) | | going forward only, no refunds |
| Notice period and reporting duty | | |
| Carve-outs (public sector, partners, pilots, bundles, distressed accounts, errors) | | list them all |
| Duration | | the initial term only |

### 2. Approval and tracking

| Step | Owner | Default |
|---|---|---|
| Approve accepting any MFN | finance and legal (above the sales VP) | not within any discount band |
| Record the clause on the account and contract record | deal desk | a flag field, plus the compared class |
| Check new quotes against open MFNs before approval | deal desk or CPQ | automatic where possible |
| Report and apply triggered reductions | finance | within the notice period in the clause |

## How to adapt

- **Selling to US federal schedules:** the GSAR clause applies by its own terms; map the basis-of-award customer before any commercial discount is approved.
- **Enterprise private-sector deals:** offer a narrow clause (same volume and term) before a broad one, and consider a price cap or a one-time true-up instead.
- **Usage-based pricing:** define the compared unit (per credit, per call) and whether volume tiers count, or the clause compares unlike deals.
- **Platforms and marketplaces:** check competition rules first, because retail parity clauses are where the UK guidance is strictest.

## Pitfalls

- Agreeing an MFN in a side letter or email, where the deal desk can't track it; see [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).
- An undefined "similar customer", so every later discount looks like a trigger.
- No record on the account, so a later quarter-end discount triggers reductions nobody planned for.
- Treating an MFN as a discount the rep can give. Like a future-feature commitment, which one company sends to several stakeholders including executives,[^gitdd] it needs approval above the deal.

[^gsar]: GSA Acquisition Regulation 552.238-81, Price Reductions, paras (a)–(d) and (f).
[^onestream]: OneStream, Inc. Form 10-K for 2025, Item 1A.
[^uipath]: UiPath, Inc. Form 10-K for fiscal 2026, Item 1A.
[^ni]: National Instruments Corp. Form 10-K for 2022, Item 1A.
[^cma]: UK Competition and Markets Authority, VABEO guidance (CMA166), 2022, paras 8.80–8.89 and 10.163–10.168.
[^gitdd]: GitLab Handbook, Deal Desk.
