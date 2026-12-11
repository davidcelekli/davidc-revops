---
type: Template
title: "Discount approval matrix"
description: "Who may approve which discount, term, payment term or non-standard clause, and how fast, as a fill-in table."
status: stable
tags: [template, deal-desk, approvals]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: sfappr, resource: /sources/salesforce-advanced-approvals.md }
  - { id: informs, resource: /sources/informs-central-pricing-2015.md }
  - { id: sourcegraph, resource: /sources/sourcegraph-handbook-ops.md }
x-revops-relations:
  - { rel: implements, to: /areas/deal-desk.md }
  - { rel: implements, to: /areas/cpq-quoting.md }
  - { rel: implements, to: /failure-modes/unclear-discount-authority.md }
  - { rel: implements, to: /failure-modes/early-discounting.md }
  - { rel: implements, to: /failure-modes/side-terms-outside-deal-desk.md }
  - { rel: implements, to: /metrics/average-discount-by-band.md }
  - { rel: implements, to: /metrics/deal-desk-turnaround-time.md }
  - { rel: applies_to, to: /segments/mid-market.md }
  - { rel: applies_to, to: /segments/enterprise.md }
  - { rel: applies_to, to: /segments/complex-deal.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "deal desk or sales operations writes it; finance signs it off" }
---

# Discount approval matrix

## Purpose

A discount approval matrix says, in one table, who may approve each kind of deviation from standard price and terms. It makes discount authority clear before a quote goes out, not after. Approve non-standard elements before the quote is sent, and approve again if an approved quote changes.[^gitorder]

Use it with the [Deal desk intake form and SLA](deal-desk-intake-form.md) and the rules on [Deal desk](../areas/deal-desk.md).

## Template

All bands and approvers below are defaults to adapt. They are not benchmarks.

### 1. Discount bands (off list price, per line or blended, say which)

| Band | Discount | Approver | Service level | Notes |
|---|---|---|---|---|
| A | 0 to ___% | Rep (no approval) | none | within the rep's own authority |
| B | ___% to ___% | Sales manager | same business day | |
| C | ___% to ___% | Sales VP or regional leader | 1 business day | deal desk prepares the case |
| D | above ___% | Sales VP **and** finance (CFO above ___) | 2 business days | margin check required |

### 2. Other non-standard elements

| Element | Standard | Needs approval from | Notes |
|---|---|---|---|
| Payment terms | net ___ | finance above net ___ | GitLab's published standard is net 30; other terms need approval under its matrix.[^gitdd] |
| Billing frequency | annual upfront | finance for quarterly or monthly | |
| Term length | 12 months | sales VP for multi-year price locks | |
| Ramped multi-year | ramp periods of 12 months | deal desk and finance | GitLab treats ramp periods that aren't 12 months as non-standard.[^gitdd] |
| Renewal uplift waived or capped | uplift of ___% | sales VP | |
| Free months or extended trial | none | sales VP | |
| Future product or feature commitment | not allowed | product leader, legal and an executive | GitLab requires several stakeholders, including executives, before legal drafts such language.[^gitdd] |
| Non-standard legal clause (liability, indemnity, termination for convenience) | standard paper | legal, using the fallback playbook | |
| Custom product or delivery | catalogue only | product or engineering feasibility review | |
| Customer's own paper | not accepted below ___ deal size | legal | |

### 3. Rules that sit around the table

- An approval request carries the reason for the discount, the previous discount and what the company gets in return.[^gitorder]
- Approvals stack: a deal needing several approvals moves only when all are given.
- Approval is recorded on the opportunity or quote, never in a chat message alone.
- A changed quote is re-approved.[^gitorder]
- Approvals run in a set order and can be routed by the CRM or CPQ tool. One vendor's example chain (Salesforce, shown only as a common example) sends discounts above 25% to the sales manager and above 50% to a senior sales leader, with legal review in parallel.[^sfappr]
- Turnaround is measured. As published examples, GitLab targets a first response within 6 business hours and Sourcegraph one business day.[^gitdd][^sourcegraph]

## How to adapt

- **Small or early-stage company:** one band above the rep, owned by the founder or CEO, is enough. Write it down anyway.
- **Mid-market vs enterprise:** use different band edges, because typical discounts and deal sizes differ. Keep one table per segment.
- **Usage-based pricing:** add rows for commit size, overage rate, credit rollover and price of additional credits, since those are where value leaks.
- **Many products:** set bands on the blended discount, plus a floor per product so one heavily discounted line can't hide in a bundle.
- **Who sets price:** in one published study, some salespeople given pricing discretion gave larger discounts than needed, and centrally optimised prices could earn about 20% more.[^informs] Treat that as a reason to keep authority bands tight, not as proof for your company.

## Pitfalls

- Bands set so low that almost every deal needs approval: the desk becomes a queue and reps learn to game it.
- Bands that nobody measures: track [average discount by band](../metrics/average-discount-by-band.md) every quarter.
- Approvals given in chat and never recorded, so finance books a different deal from the one approved.
- Matrix only covers price. Payment terms, ramps and clauses often cost more than the headline discount.
- No re-approval when the quote changes after approval.

[^gitdd]: GitLab Handbook, Deal Desk.
[^gitorder]: GitLab Handbook, sales order processing.
[^sfappr]: Salesforce Trailhead, configure sales approval steps.
[^informs]: INFORMS, central pricing study, 2015.
[^sourcegraph]: Sourcegraph Handbook, deal desk and forecasting.
