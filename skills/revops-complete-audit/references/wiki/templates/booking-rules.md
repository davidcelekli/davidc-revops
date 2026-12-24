---
type: Template
title: "Booking rules: when a deal counts as booked"
description: "A fill-in policy for when an opportunity may be marked closed won and counted as a booking: the paper required, who checks it, the date it books on and quarter-end cut-off."
status: draft
tags: [template, closed-won, deal-desk, revenue-recognition]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-24T00:00:00Z" }
sources:
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: pwc, resource: /sources/pwc-viewpoint-identifying-contract-2025.md }
  - { id: ifrs15eu, resource: /sources/eu-ifrs15-regulation-2016-1905.md }
  - { id: secca, resource: /sources/sec-computer-associates-2004.md }
x-revops-relations:
  - { rel: implements, to: /areas/closed-won-handoff.md }
  - { rel: implements, to: /failure-modes/booked-deal-differs-from-contract.md }
  - { rel: implements, to: /failure-modes/side-terms-outside-deal-desk.md }
  - { rel: implements, to: /metrics/booking-accuracy.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "deal desk or order management applies it; finance owns the policy" }
---

# Booking rules: when a deal counts as booked

## Purpose

A booking rule says exactly when a won deal may be recorded as an order and counted against quota and plan. The [glossary](../glossary.md#booking) defines a booking; this page is the rule a company writes to decide one.

Two different questions must stay apart:

- **When does a contract exist for revenue?** The accounting standards answer that. Under both ASC 606 and IFRS 15 a contract is accounted for only when five criteria hold: the parties have approved it (in writing, orally or by customary practice) and are committed; each party's rights and the payment terms can be identified; it has commercial substance; and collection is probable.[^ifrs15eu][^pwc] A contract can exist without a signature, and revenue is generally not delayed only for lack of a written contract when approval and commitment are otherwise evidenced.[^pwc]
- **When does a deal count as booked?** The company decides that, usually more strictly. A company that normally gets signed paper should ask why a deal departed from that practice.[^pwc] One public company books a deal only with an order form the customer has signed with full name, title, company and date, or a signed master agreement, or a refusal to sign that Legal has approved and documented alongside a purchase order.[^gitorder]

## Template

All values below are defaults to adapt.

### 1. Paper required to book

| Deal type | Paper required | Accepted exceptions | Approver of exception |
|---|---|---|---|
| New business | order form signed by the customer (name, title, company, date) | signed master agreement already in place | Legal and finance |
| Add-on or upgrade | order form, or written order under the master agreement | | |
| Renewal | signed renewal order, or auto-renewal under the contract's own terms | | |
| Master agreement with no purchase commitment | not bookable until a non-cancellable order or PO arrives[^pwc] | none | |
| Customer refuses to sign the order form | documented refusal plus a correctly issued PO[^gitorder] | | Legal |

### 2. Who checks before closed won

| Check | Owner | Rejects when |
|---|---|---|
| Signature complete and by someone able to sign (see [Who signs at the buyer](buyer-signing-authority-checklist.md)) | deal desk or order management | any field missing |
| Booked amounts, term and products match the signed paper | deal desk | any difference, see [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md) |
| No terms outside the paper (side letters, emails) | deal desk and finance | any, see [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md) |
| Billing details present | billing operations | missing billing contact, PO or tax details |

In one public company's process an opportunity becomes closed won only after both order management and billing operations approve it, not when the rep submits it.[^gitorder]

### 3. Dates and cut-offs

| Rule | Default |
|---|---|
| Booking date | the date the deal desk approves a complete submission |
| Earliest close relative to service start | no more than ___ days before the start date (one company uses 30)[^gitorder] |
| Quarter-end cut-off | submitted complete by ___ local time on the last day; incomplete submissions roll to the next period[^gitorder] |
| Lock after period end | closed deals lock on day ___ of the next month (one company uses the 5th)[^gitorder] |
| Signature dated after the period end | never booked into the earlier period |

## How to adapt

- **Early-stage company:** the founder may be the deal desk; keep tables 1 and 3 anyway.
- **Usage-based or pay-as-you-go:** decide whether a commitment with no minimum counts as a booking at all, and book only the committed amount; see [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md).
- **Public-sector buyers:** ask which document binds the buyer (order form, contract or PO) and make that the required paper; see [Who signs at the buyer](buyer-signing-authority-checklist.md).
- **Marketplace or partner sales:** book on the marketplace's accepted private offer or the partner's order, and record which.

## Pitfalls

- Treating the accounting test and the booking rule as the same thing, either way round. The standards don't say "no signature, no contract",[^pwc] and a company may still require one to book.
- Allowing quarter-end exceptions by message. One enforcement case alleged a company kept its books open after quarter end and obtained contracts with backdated signatures to record revenue in the earlier quarter.[^secca] See [Computer Associates](../cases/public-computer-associates-unsigned-contracts.md).
- No lock date, so last quarter's bookings keep moving after the board deck is sent.
- Counting a master agreement as a booking before any order is placed.

[^gitorder]: GitLab Handbook, sales order processing (booking requirements and bookings policy).
[^pwc]: PwC Viewpoint revenue guide, 2.6 Identifying the contract, 2025 (US GAAP).
[^ifrs15eu]: Commission Regulation (EU) 2016/1905 adopting IFRS 15, paragraph 9.
[^secca]: SEC press release 2004-134, Computer Associates.
