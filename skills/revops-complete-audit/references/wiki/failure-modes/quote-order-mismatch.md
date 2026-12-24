---
type: Failure Mode
title: "Quote, order and invoice don't match"
description: "The signed quote, the opportunity, the order, what is provisioned and what is invoiced disagree, so revenue leaks or customers are billed wrongly."
status: stable
tags: [cpq, quoting, billing, data-quality]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: worldcc, resource: /sources/worldcc-contract-mgmt-2025.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: gitkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: deloitte, resource: /sources/deloitte-asc606-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: pricelever, resource: /sources/baker-marn-zawada-pricing-2010.md }
  - { id: veritas, resource: /sources/veritas-fy2004-10k.md }
  - { id: synorder, resource: /sources/sec-synchronoss-bandini-order-2022.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/cpq-quoting.md }
  - { rel: occurs_in, to: /connective/handoffs.md }
  - { rel: signalled_by, to: /metrics/quote-data-integrity.md, note: "quote and opportunity mismatches" }
  - { rel: fix_verified_by, to: /metrics/quote-data-integrity.md }
---

# Quote, order and invoice don't match

## What happens

As a deal moves from quote to contract, order, provisioning and invoice:

- The rep edits the quote after approval, or signs a different version from the one in the system.[^gitorder]
- The opportunity amount is typed by hand and doesn't match the quote.[^operator]
- Side terms agreed by email never reach finance. One public company reported a material weakness
  (a serious gap in its financial controls) from revenue recognised without considering terms
  outside the contract.[^evolv]
- Prices move between agreements negotiated together. At
  [Synchronoss](../cases/public-synchronoss-side-letters.md), an SEC order found that an employee
  switched values between a licence and an audit services agreement shortly before signature in 2016,
  so the licence carried $6.15 million and the audit services $600,000, with the customer's total
  unchanged (settled findings, neither admitted nor denied).[^synorder]
- Manual orders are keyed into the order system. [VERITAS](../cases/public-veritas-manual-order-entry.md)
  reported a material weakness at 31 December 2004 partly because manual customer orders were not
  adequately reviewed to make sure they were entered correctly into its order system.[^veritas]
- The provisioning team retypes delivery details by hand and sets up a different product, quantity
  or start date.[^operator]
- Billing charges the wrong rate, misses a ramp step, or never bills usage run through spreadsheets.[^mgi]

An analyst firm frames revenue leakage at 3–5% or more of revenue, with manual transfer between
quote and contract as one cause.[^mgi] A contracting association reports average value lost through
poor contract management of 8.6%.[^worldcc] Neither is a measured rate for quote mismatches alone.
Pricing research shows how far such gaps can go: in one disguised manufacturer, routine discounts,
bonuses, financing and freight cut the base price 25%, and about a quarter of orders fell below
break-even.[^pricelever]

## Signal

- Opportunities whose amount, products, term or start date differ from the primary quote.[^operator]
- Orders sent back by finance for correction before booking.[^gitkpi]
- Won deals with nothing provisioned, or provisioned with different parameters.[^operator]
- Invoices disputed or credit notes issued for price or quantity errors.[^unsourced]
- Manual customer orders entered into the order system without adequate review by qualified staff, the gap VERITAS reported.[^veritas]

## How to check

- Ask CPQ-Q09.
- Run the mismatch checks in [Quote data integrity](../metrics/quote-data-integrity.md) on the last
  two quarters of won deals.[^operator]
- For ten won deals, compare the signed quote line by line with the order, the provisioned set-up and
  the first two invoices.[^unsourced]
- Check the first-pass approval rate of orders submitted to finance; one public company targets 95%.[^gitkpi]

## Fix

- One record carries the deal: the signed primary quote. The opportunity amount and products are set
  from it, and the order is generated from it.[^operator]
- Lock approved quotes; any change is a new version that goes through approval again.[^gitorder]
- Capture every commercial term on the quote or order form, never in email, and have reps attest
  that no side terms exist before booking.[^evolv]
- Pass billing, delivery and provisioning parameters from the won deal to billing and the product
  by integration.[^operator]
- Reconcile monthly (won quotes against orders, orders against invoices, committed against billed
  usage), with RevOps owning quote-to-order and finance or billing operations order-to-invoice.[^unsourced]
- What usually goes wrong: each team fixes its own copy and the source quote is never corrected, so
  the next renewal starts from wrong numbers.[^unsourced]

## How to verify the fix

- Quote–opportunity mismatches on won deals fall towards zero ([Quote data integrity](../metrics/quote-data-integrity.md)).[^unsourced]
- Finance's first-pass approval rate on orders rises.[^gitkpi]

## What good looks like

- The won opportunity's amount, products, term and dates equal the signed primary quote.[^operator]
- Approved quotes can't be edited without a new approval.[^gitorder]
- All financially significant terms reach finance before signature.[^evolv]
- Each distinct promise in the contract maps to a billable item and a revenue line, following the
  revenue standard's step of identifying performance obligations.[^deloitte]
- **By company type:** usage-priced companies also reconcile commitments and overage with metered
  use, since revenue is recognised as customers consume.[^snowflake]

## Varies by segment

Most costly with multi-year ramps, usage commitments with overage, data products with custom
delivery parameters and partner resale, where more numbers pass between more systems.[^operator]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^worldcc]: World Commerce & Contracting, contract management whitepaper summary, 2025-08.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed March 2026.
[^gitorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^gitkpi]: GitLab Handbook, "Deal desk and order management KPI results", modified 2024-08-16.
[^deloitte]: Deloitte, summary of ASC 606, 2025-11.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^pricelever]: Baker, Marn and Zawada (McKinsey), pricing article in IndustryWeek, 2010.
[^veritas]: VERITAS Software, Form 10-K for fiscal 2004, 2005-04-06.
[^synorder]: US Securities and Exchange Commission, "In the Matter of Marc Bandini" (Exchange Act Release No. 95051), 2022-06-07 (settled findings).
