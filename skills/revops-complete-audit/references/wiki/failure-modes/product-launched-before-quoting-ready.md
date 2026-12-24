---
type: Failure Mode
title: "Product launched before it can be quoted"
description: "A new product or bundle goes on sale before its terms, pricing, CRM and CPQ products, price book entries, calculators, order forms and billing set-up exist."
status: stable
tags: [cpq, quoting, product-launch]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: gdpr, resource: /sources/gdpr-art-28.md }
  - { id: deloitte, resource: /sources/deloitte-asc606-2025.md }
  - { id: insq2, resource: /sources/inspire-q2-2025-10q.md }
  - { id: insprel, resource: /sources/inspire-q2-2025-results-release.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/cpq-quoting.md }
  - { rel: signalled_by, to: /metrics/quote-data-integrity.md, note: "quotes with blank product or price after a launch" }
  - { rel: signalled_by, to: /metrics/quote-turnaround-time.md, note: "quotes for the new product wait on manual pricing" }
  - { rel: fix_verified_by, to: /metrics/quote-data-integrity.md }
  - { rel: causes, to: /failure-modes/quotes-outside-the-crm.md }
---

# Product launched before it can be quoted

## What happens

The product team announces a new product, bundle or pricing option. Sales can sell it, but RevOps,
legal, finance and billing aren't ready. In the operator's company, launches were coordinated with
RevOps to prevent exactly this.[^operator]

- There's no product record or price book entry, so reps quote it as a free-text line, a
  "miscellaneous" product, or in a spreadsheet.[^operator]
- There's no pricing calculator, so each rep works out a price differently.[^operator]
- Contract terms don't cover the product, so legal writes one-off language deal by deal.[^operator] A
  public deal-desk handbook makes any deal that depends on a future release a multi-approver
  exception before legal drafts contract language.[^gitdd]
- Billing has no plan or rate for it, so it is invoiced late, by hand, or not at all. An analyst
  firm names handoffs between systems bridged by hand as a cause of revenue leakage.[^mgi]

A public example of the wider gap, though not of quoting tools: [Inspire Medical
Systems](../cases/public-inspire-launch-before-contracting.md) fully launched its Inspire V device in
the U.S. in May 2025, but a physician and centre had to meet training, contracting and onboarding
criteria before they could buy it.[^insq2] In August 2025 the company cut its 2025 revenue guidance
to $900–910 million from $940–955 million, saying the launch was slower than expected; the filings
don't say how much of that came from the contracting step.[^insprel]

## Signal

- Quotes with a blank or placeholder product, or a zero or manual price, rising after a launch.[^operator]
- Won deals for the new product with no invoice, or an invoice raised by hand.[^unsourced]
- Customers who want the new product but can't yet order it, because contracting or onboarding steps are unfinished, as Inspire's centres couldn't in 2025.[^insq2]

## How to check

- Ask CPQ-Q07 and CPQ-Q08.
- For the last two launches, list the on-sale date and the dates the product record, price book
  entry, calculator, order-form template, contract terms and billing plan went live. Any date after
  the on-sale date is a gap, and so are quotes with blank product or price in the first 90 days
  (see [Quote data integrity](../metrics/quote-data-integrity.md)).[^unsourced]

## Fix

- Bring RevOps into every launch plan, as in the operator's company,[^operator] with a go/no-go
  before the product goes on sale.[^unsourced]
- Use the written launch checklist under "New-product launch readiness" on
  [CPQ and quoting](../areas/cpq-quoting.md): legal terms, pricing, product and price book records,
  calculator, order form and quote template, billing plan, and sales training.[^operator] Include
  revenue treatment: whether the product is a new performance obligation.[^deloitte]
- Owner: the product owner runs the launch; RevOps owns the quoting readiness items, as in the
  operator's company.[^operator]
- What usually goes wrong: launch dates are set without RevOps, then held fixed. Get RevOps in when
  the date is set, not the week before.[^unsourced]

## How to verify the fix

- At the next launch every checklist item is ready by the on-sale date, and quotes for the new
  product in the first 90 days have no blank product or price
  ([Quote data integrity](../metrics/quote-data-integrity.md)).[^unsourced]

## What good looks like

- No product can be sold until it exists in the catalogue and price book.[^operator]
- Legal has decided, before launch, whether the product changes the standard terms.[^operator]
- Billing can invoice the product on day one without a manual step.[^operator]
- **By company type:** usage-priced and data products need metering or delivery set-up and a
  calculator, because price depends on variables.[^operator] Products touching personal data may need
  new data-processing terms, since a processing contract must state the types of data and purpose.[^gdpr]

## Varies by segment

Worse where products change often (early-stage companies, data and API products with custom
bundles) and where billing depends on metering. Lighter for a seat-priced add-on on an existing
plan.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitdd]: GitLab Handbook, "Deal Desk", modified 2026-10-12.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^gdpr]: EU General Data Protection Regulation, Article 28, 2016.
[^deloitte]: Deloitte, summary of ASC 606, 2025-11.
[^insq2]: Inspire Medical Systems, Form 10-Q for the quarter ended 30 June 2025, 2025-08-04.
[^insprel]: Inspire Medical Systems, second quarter 2025 results release (Form 8-K exhibit), 2025-08-04.
