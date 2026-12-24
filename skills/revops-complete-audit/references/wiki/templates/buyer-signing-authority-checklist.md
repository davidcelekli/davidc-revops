---
type: Template
title: "Who signs at the buyer: signing authority checklist"
description: "A checklist for finding out, before procurement, who at the buyer may sign a contract of this size, and for checking the signature before the deal is booked."
status: draft
tags: [template, sales, procurement, closed-won]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-24T00:00:00Z" }
sources:
  - { id: clemson, resource: /sources/clemson-contract-signature-authority.md }
  - { id: gmu, resource: /sources/gmu-signature-authority-1147.md }
  - { id: lii, resource: /sources/cornell-lii-apparent-authority.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: gitproc, resource: /sources/gitlab-procurement.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
x-revops-relations:
  - { rel: implements, to: /areas/procurement-security-review.md }
  - { rel: implements, to: /failure-modes/single-threaded-deals.md }
  - { rel: implements, to: /failure-modes/security-review-found-late.md }
  - { rel: applies_to, to: /segments/enterprise.md }
  - { rel: applies_to, to: /segments/mid-market.md }
  - { rel: applies_to, to: /segments/complex-deal.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "the account executive gathers it; the deal desk checks it before booking" }
---

# Who signs at the buyer: signing authority checklist

## Purpose

This checklist finds out during qualification who at the buyer may sign, and checks the signature again at booking. Pair it with [Booking rules](booking-rules.md).

Organisations write down who may sign, and up to what amount:

- One US public university's policy lets only people with written delegated authority sign contracts binding it, bars them from sub-delegating, and says a contract signed in breach of the policy is not binding on the university and may leave the signer personally liable.[^clemson]
- Another sets each signatory's limits in a written delegation letter that lasts three years, gives departments authority only up to $5,000 for goods and services, and treats contracts signed without authority as taken at the signer's personal financial risk.[^gmu]
- One public company, as a buyer, routes purchases through a request that can take from 5 days to more than 3 weeks, with separate legal, security and privacy reviews.[^gitproc]

In US agency law a buyer can still be bound by someone a seller reasonably believed had authority, and limits the buyer set internally don't defeat that apparent authority if the seller didn't know of them.[^lii] The pack's reasoning: with a public body whose published rules say a contract signed without authority is not binding, like the first policy above, don't rely on apparent authority. No published private-company signing policy was found for this page, so the table is written to be filled in from what the buyer tells you.

## Template

### 1. Ask in qualification

| Question | Answer | Source of answer |
|---|---|---|
| Who signs a contract of this value and term? (name, title) | | buyer's champion, then confirmed in writing |
| Is there a written delegation or signing limit? Up to what amount? | | buyer's procurement or legal |
| Does this purchase need a PO, a tender or a procurement request first? | | procurement |
| Which reviews run before signature (legal, security, privacy, finance)? How long does each take? | | procurement |
| Will they sign our paper or require theirs? | | legal |
| Who signs for a public body: an officer, a board, a minister? | | buyer's published policy |

A consultant advises knowing who signs before entering procurement.[^abel] See [Single-threaded deals](../failure-modes/single-threaded-deals.md) and [Security review found late](../failure-modes/security-review-found-late.md).

### 2. Check at booking

| Check | Pass when |
|---|---|
| Signer matches the person named in qualification, or their delegate in writing | yes |
| Title and date filled in, and the company name is the contracting entity | yes; one company's deal desk rejects order forms missing any of name, title, company or date[^gitorder] |
| Amount is inside the signer's stated limit | yes, or a second signer is present |
| PO issued where the buyer requires one | yes[^gitorder] |
| Signature dated inside the booking period | yes |

## How to adapt

- **Small private buyers:** one question in qualification may be enough; row 2 still applies.
- **Public sector and universities:** look for the buyer's published signature-authority or delegation policy and match the signer against it.
- **Enterprise with a procurement portal:** the portal's approval chain is the signing record; ask for the approval or PO number.
- **Outside the US:** company law on who may bind a company differs by country; ask the buyer's legal team rather than assume.

## Pitfalls

- Treating the champion as the signer.
- Learning about the PO or tender requirement after the forecast call has committed the deal.
- Accepting a signature from someone above their limit and finding out at collection.
- Relying on apparent authority with a public body whose rules say otherwise.

[^clemson]: Clemson University, contract signature authority policy, 3.2 and 3.5.
[^gmu]: George Mason University, Policy 1147, signature authority for university contracts.
[^lii]: Cornell Legal Information Institute, apparent authority.
[^gitorder]: GitLab Handbook, sales order processing (booking requirements).
[^gitproc]: GitLab Handbook, procurement.
[^abel]: Lenny's Podcast, Jen Abel on founder-led sales, 2024.
