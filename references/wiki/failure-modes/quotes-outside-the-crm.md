---
type: Failure Mode
title: "Quotes built outside the CRM"
description: "Quotes are made in documents, spreadsheets or a tool that isn't tied to the opportunity, so prices, products and approvals can't be checked and data is retyped downstream."
status: stable
tags: [cpq, quoting, data-quality]
x-revops-severity: high
x-revops-effort: L
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: lemkin, resource: /sources/saastr-confounding-discounting.md }
  - { id: informs, resource: /sources/informs-central-pricing-2015.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/cpq-quoting.md }
  - { rel: signalled_by, to: /metrics/quote-data-integrity.md, note: "quotes with no opportunity; won deals with no quote" }
  - { rel: fix_verified_by, to: /metrics/quote-data-integrity.md }
  - { rel: causes, to: /failure-modes/quote-order-mismatch.md }
---

# Quotes built outside the CRM

## What happens

Reps build quotes in a document, a spreadsheet, or a quoting tool that isn't linked to the CRM
opportunity. In the operator's experience this is how most companies quote.[^operator]

- Prices are typed by hand, so reps' discretion decides the price. A study of an auto lender found
  some salespeople with pricing discretion gave larger discounts than needed.[^informs]
- Nobody can tell from the CRM which quote the customer saw, or whether it was approved; approval
  can be bypassed, which an analyst firm names as a leakage cause.[^mgi]
- After the deal is won, someone retypes products, prices and delivery details into billing and
  provisioning.[^operator] The same firm names manual transfer between quote and contract, and
  handoffs between systems bridged by hand, as causes of revenue leakage (revenue earned but never
  billed or collected).[^mgi]

## Signal

- Won opportunities with no quote record attached.[^operator]
- Quote records, where they exist, that aren't linked to any opportunity.[^operator]

## How to check

- Ask CPQ-Q01 and CPQ-Q02.
- Pull won opportunities for the last two quarters and count how many have a linked primary quote
  whose total matches the amount. See [Quote data integrity](../metrics/quote-data-integrity.md).[^operator]
- Trace five recent won deals from the signed quote to the invoice, noting every place a person
  retyped a number.[^unsourced]

## Fix

- Quote from the opportunity: an action on the opportunity creates the quote, so every quote has an
  opportunity and inherits its account, currency and owner.[^operator]
- The quoting tool reads products and list prices from one catalogue and price book owned by RevOps;
  reps can't type a product or list price.[^operator] Reps decide nothing outside a small discount
  range; start with bright-line rules, then build them into CPQ.[^lemkin]
- The primary quote's lines sync back to the opportunity and set the amount; late stages are blocked
  without products.[^sfval]
- Approval happens on the quote record before sending; a changed quote needs approval again.[^gitorder]
- Pass products, prices, terms and delivery parameters from the won opportunity to billing and
  provisioning by integration.[^operator]
- Owner: RevOps, with sales leadership enforcing "no quote, no deal".[^unsourced]
- What usually goes wrong: a tool that can't price the product (custom bundles, usage pricing)
  pushes reps back to spreadsheets, so build calculators first.[^operator] Old templates left in use
  for "special" deals mean the riskiest deals stay outside the tool; retire them.[^unsourced]

## How to verify the fix

- Won deals with a linked primary quote approach 100%, and quotes with no opportunity fall to zero
  ([Quote data integrity](../metrics/quote-data-integrity.md)), and sampled deals show no retyping
  between the signed quote and billing.[^unsourced]

## What good looks like

- Every quote sent to a customer exists in the quoting system and is linked to one opportunity.[^operator]
- Products and list prices on quotes come only from the catalogue and price book.[^operator]
- Non-standard quotes carry an approval record dated before they were sent.[^gitorder]
- Financially significant terms reach finance before signature.[^evolv]
- **By company type:** mid-market and enterprise companies with many products, bundles or usage
  pricing need a CPQ tool tied to the CRM.[^operator]

## Varies by segment

Low risk where a few fixed-price plans are sold self-serve. High risk with custom bundles, usage
pricing, multi-year ramps or data products whose delivery parameters vary per deal, because each
adds numbers someone must retype.[^operator]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^gitorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^sfval]: Salesforce Help, "Sample opportunity management validation rules", undated.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed March 2026.
[^lemkin]: Lemkin, "The confounding logic of discounting", SaaStr (practitioner), c. 2015.
[^informs]: INFORMS, "Setting prices centrally yields higher profits than local pricing", press release, 2015-08-13.
