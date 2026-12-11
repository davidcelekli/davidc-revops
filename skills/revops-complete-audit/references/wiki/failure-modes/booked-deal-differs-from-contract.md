---
type: Failure Mode
title: "Booked deal differs from the contract"
description: "The won opportunity, the billing schedule and the signed paper disagree, because terms were changed after approval, added by hand, or agreed outside the contract, and nobody compares them."
status: stable
tags: [closed-won, order-management, billing, revenue-recognition]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: glorder, resource: /sources/gitlab-order-processing.md }
  - { id: glkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: gldd, resource: /sources/gitlab-deal-desk.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: worldcc, resource: /sources/worldcc-contract-mgmt-2025.md }
  - { id: worldccterms, resource: /sources/worldcc-negotiated-terms-2024.md }
  - { id: ifrs15, resource: /sources/ifrs15-standard-page.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/closed-won-handoff.md }
  - { rel: occurs_in, to: /connective/data-model.md }
  - { rel: signalled_by, to: /metrics/booking-accuracy.md }
  - { rel: fix_verified_by, to: /metrics/booking-accuracy.md }
  - { rel: applies_to, to: /segments/enterprise.md }
  - { rel: applies_to, to: /segments/mid-market.md }
  - { rel: applies_to, to: /segments/complex-deal.md }
---

# Booked deal differs from the contract

## What happens

The opportunity is edited apart from the quote, a quote changes after it was approved, a rep adds a term by hand on the order form, or a promise is made by email or side letter.[^operator][^glorder] Nobody compares the booked deal with the signed paper, so bookings, commission, billing and revenue rest on terms the customer didn't sign, or miss terms it did. Manual quote-to-contract data transfer and bypassed approvals are named causes of revenue leakage.[^mgi]

The public cautionary case is Evolv. It reported material weaknesses that included recognising revenue without considering terms outside its sales agreements, and poor information flow from sales to finance.[^evolv] Identifying the contract is the first of the five revenue-recognition steps, so a wrong contract record carries into every later step.[^ifrs15]

## Signal

- Quote and opportunity amounts or products don't match.[^operator]
- Bookings reversed after month end, or [Booking accuracy](../metrics/booking-accuracy.md) below target.[^glkpi]
- Invoices disputed on price, scope or delivery, the most disputed contract terms in one survey.[^worldccterms]

## How to check

- Ask CWH-Q02, CWH-Q03 and CWH-Q08.
- Take a sample of won deals (for example 20 from last quarter) and compare the opportunity, the billing schedule and the signed paper line by line, using Part A of the [Closed-won handoff package](../templates/closed-won-handoff-package.md). Count deals with any difference.
- Run a report of quotes whose total or lines differ from their opportunity.[^operator]

## Fix

- **One source for the deal:** the approved quote syncs to the opportunity; reps can't edit products or amounts on the opportunity directly.[^operator]
- **Re-approval on change:** any change to an approved quote goes back through approval.[^glorder]
- **An order check at close:** order management or finance compares every won deal with the signed paper and records the result; GitLab targets 95% approved without rejection.[^glkpi]
- **Side terms surface before signing:** a deal-desk rule that all financially significant terms go through it, plus rep certification at close. Evolv's fix included both.[^evolv]
- **Future-feature promises need approval** before legal drafts them.[^gldd]
- **Billing generated from the booking,** not retyped from the PDF.[^mgi]
- Owner: RevOps for the sync and rules; finance or order management for the check. Common snag: the check becomes a quarter-end bottleneck and deals are waved through, so check during the quarter.[^unsourced]

## How to verify the fix

Booking accuracy rises to target and stays there, fewer bookings are reversed after month end, and a repeat sample shows no differences between opportunity, billing and paper.[^glkpi]

## What good looks like

- Every won deal has a recorded order check, and the first-time pass rate is tracked against a target.[^glkpi]
- No won opportunity differs from its synced, approved quote.[^operator][^glorder]
- Reps certify at close that no terms sit outside the signed paper.[^evolv]
- **By company type:** mid-market order forms carry hand-added terms[^operator] that need a check whenever one is added;[^unsourced] enterprise redlines, where limitation of liability and price are the most negotiated terms in one survey, need a person to read the signed paper.[^worldccterms]

## Varies by segment

Common where reps add terms by hand to order forms, as in some mid-market teams, and in enterprise deals with redlines.[^operator] Physical-product deals carry extra risk, as Evolv's did.[^evolv] Contract value lost from all causes averages 8.6% in one contract-management body's figures.[^worldcc]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed March 2026.
[^glorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^glkpi]: GitLab Handbook, "Deal desk and order management KPI results", modified 2024-08-16.
[^gldd]: GitLab Handbook, "Deal Desk", modified 2026-10-12.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^worldcc]: World Commerce & Contracting, contract management whitepaper, August 2025.
[^worldccterms]: World Commerce & Contracting, "Most negotiated terms", 2024.
[^ifrs15]: IFRS Foundation, "IFRS 15 Revenue from Contracts with Customers", issued 2014-05 (standard).
