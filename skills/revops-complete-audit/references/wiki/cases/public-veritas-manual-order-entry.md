---
type: Case Study
title: "Public case: VERITAS reports a material weakness from manual orders keyed by hand (2005)"
description: "VERITAS Software reported a material weakness for 2004 because information on manual customer orders was keyed into its order system without validation, causing revenue recognition errors."
status: draft
tags: [case, public, cpq, revenue-recognition]
x-revops-case-profile: { offering: software-platform, industry: "software", ownership: public, era: 2005 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: veritas, resource: /sources/veritas-fy2004-10k.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/quote-order-mismatch.md }
  - { rel: illustrates, to: /areas/closed-won-handoff.md }
  - { rel: illustrates, to: /areas/finance-revenue-recognition.md }
  - { rel: illustrates, to: /metrics/booking-accuracy.md }
---

# Public case: VERITAS reports a material weakness from manual orders keyed by hand (2005)

This is a public case, read in VERITAS Software's annual report for 2004. The facts are the company's own findings on its internal controls; the filing gives no count or size of the errors.

## Situation

VERITAS Software sold software products and services. In its 10-K for 2004, filed in April 2005, management reported its assessment of internal control over financial reporting, with an attestation from its auditor.[^veritas]

## What was wrong

- Management found deficiencies that caused errors in software revenue recognition and that, together, were a material weakness as of 31 December 2004.[^veritas]
- The first was manual order entry: review procedures, with validation by qualified staff, were not adequate to make sure the information on manual customer orders was entered correctly into the order processing system.[^veritas]
- The second was weak review of multiple-element software arrangements against the revenue rules.[^veritas]

## What changed

The company planned three steps for 2005: more experienced accounting staff, with a compliance desk to find non-standard transactions and hold them until reviewed; more automated controls in the order processing system; and wider use of standard terms and review templates.[^veritas] The filing lists plans only. The company was then expecting to merge with Symantec, and the filing doesn't report the outcome.[^veritas]

## Results

Management concluded that internal control over financial reporting was not effective at the end of 2004.[^veritas] The filing doesn't give the number or value of orders entered wrongly.

## Lessons

- Every time a person retypes an order from a document into a system, the deal can change on the way. Here the retyping was enough, with weak review of complex deals, for the controls to fail.[^veritas]
- The planned fix moved checks into the system and towards standard terms, and put a desk in the path of non-standard deals; that is the same direction as quoting from the opportunity with approved templates.[^veritas]
- **Check to apply:** take ten recent won deals and trace each from the document the customer signed to the order and the invoice; count the fields a person typed by hand and the ones that differ.
- **Evidence boundary:** the filing shows manual orders keyed into the order system without validation, and the revenue errors that followed. It doesn't say where quotes were built, whether a CRM was involved, or how large the errors were.

## How it transfers

- **What carries over:** Each time a person retypes an order from the customer's document into a system, the deal can change on the way; the planned fix was validation of manual orders, automated controls in the order system and standard terms.[^veritas]
- **What was specific to this case:** VERITAS reported a material weakness in its 10-K for 2004, with an auditor attestation, from manual order entry combined with weak review of multiple-element software arrangements.[^veritas]
- **For a smaller or differently priced company:** Trace ten won deals from the signed document to the order and the invoice and count the fields typed by hand and the ones that differ; a smaller company without a separate order system compares the CRM deal with the invoice instead.

[^veritas]: VERITAS Software, Form 10-K for fiscal 2004, 2005-04-06.
