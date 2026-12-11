---
type: Failure Mode
title: "Overdue invoices not chased"
description: "First invoices go out late and overdue balances sit with no owner, so cash arrives weeks after it should."
status: stable
tags: [billing, collections]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: upflow, resource: /sources/upflow-b2b-payments-2024.md }
  - { id: stripe, resource: /sources/stripe-billing-analytics.md }
  - { id: gitproc, resource: /sources/gitlab-procurement.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: forrester, resource: /sources/forrester-salesforce-revops-maturity-2021.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/billing-collections.md }
  - { rel: signalled_by, to: /metrics/days-sales-outstanding.md }
  - { rel: fix_verified_by, to: /metrics/days-sales-outstanding.md }
---

# Overdue invoices not chased

## What happens

Nobody owns collections. The first invoice waits until someone notices a deal closed, overdue invoices aren't reviewed, and accounts with unpaid balances renew or churn without anyone in sales or customer success knowing.[^unsourced] Cash comes in later than the payment terms say. One root cause is organisational: a vendor-commissioned study found billing operations and finance are often left out of RevOps changes, so the CRM-to-billing link nobody owns is the one that breaks.[^forrester] Another is manual: invoice schedules retyped from contracts.[^operator][^mgi]

## Signal

- [Days sales outstanding](../metrics/days-sales-outstanding.md) well above the payment terms; one vendor's SaaS median is about 59 days and top quartile 38.[^upflow]
- The ageing report, which groups unpaid balances by age, isn't reviewed, and nobody can name the owner of an invoice 30 days overdue.[^stripe]
- New enterprise customers' first invoices held because the seller isn't yet set up as a supplier in the buyer's systems.[^gitproc]

## How to check

Ask BIL-Q02 and BIL-Q08. Pull the ageing report, count invoices over 60 days overdue, and ask who owns each.[^stripe]

## Fix

- Name an owner for collections, even part-time, and review the ageing report weekly.[^stripe][^unsourced]
- Trigger billing set-up from closed won (CWH-H03), so the first invoice goes out on its date.[^operator][^unsourced]
- Move small accounts to card or direct debit: in one vendor's data, payers with card over 40% of the mix had a median delay of about one day, against about 15 days under 20%.[^upflow]
- Price payment terms beyond net 30 at the deal desk, as PostHog does.[^phrules]
- Send the buyer's supplier forms (tax, banking) with the contract, because a buyer can't pay a supplier it hasn't set up.[^gitproc]
- Route overdue accounts to the account owner in customer success (BIL-H02).
- Owner: finance for collections; RevOps for the closed-won trigger.

## How to verify the fix

DSO falls toward the target over two quarters, and the share of receivables over 60 days overdue falls.[^unsourced]

## What good looks like

- A named collections owner and a weekly ageing review.[^stripe][^unsourced]
- DSO reported monthly, method stated, against a target near the payment terms.[^upflow][^unsourced]
- First invoices generated from the booked deal and sent on the schedule's first date.[^operator][^unsourced]
- **By company type:** card-heavy sellers chase failed payments; enterprise sellers chase purchase orders and supplier set-up.[^upflow][^gitproc]

## Varies by segment

Card-heavy [SMB](../segments/smb.md) and [product-led](../segments/plg.md) businesses see short payment delays.[^upflow] [Enterprise](../segments/enterprise.md) sellers face supplier set-up and purchase-order rules at the buyer.[^gitproc]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^upflow]: Upflow, "State of B2B payments 2024", 2024-07-12 (vendor).
[^stripe]: Stripe, "Billing analytics" documentation, undated (vendor).
[^gitproc]: GitLab Handbook, "Procurement", modified 2026-11-04.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^forrester]: Forrester for Salesforce, "The Revenue Operations Maturity Index", 2021 (vendor-commissioned survey).
