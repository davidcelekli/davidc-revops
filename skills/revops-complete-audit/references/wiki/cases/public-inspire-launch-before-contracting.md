---
type: Case Study
title: "Public case: Inspire Medical cuts its outlook after launching a device centres could not yet buy (2025)"
description: "Inspire Medical Systems fully launched Inspire V in May 2025 while centres still had to complete training, contracting and onboarding before buying it; in August it cut its 2025 revenue outlook, saying the launch was slower than expected."
status: draft
tags: [case, public, cpq, planning]
x-revops-case-profile: { offering: physical-product, complexity: complex-deal, industry: "medical devices", ownership: public, era: 2025 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: insprel, resource: /sources/inspire-q2-2025-results-release.md }
  - { id: insq2, resource: /sources/inspire-q2-2025-10q.md }
  - { id: insq3, resource: /sources/inspire-q3-2025-10q.md }
  - { id: ins10k, resource: /sources/inspire-fy2025-10k.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/product-launched-before-quoting-ready.md, note: "launch ran ahead of customer contracting and of settled billing codes; no evidence on quoting tools" }
  - { rel: illustrates, to: /areas/cpq-quoting.md }
---

# Public case: Inspire Medical cuts its outlook after launching a device centres could not yet buy (2025)

This is a public case, read in Inspire Medical Systems' SEC filings. The facts are the company's own account; the filings give no counts of centres affected or of sales lost.

## Situation

Inspire Medical Systems sells an implanted neurostimulation device for obstructive sleep apnoea, mainly to hospitals and ambulatory surgery centres; 95.8% of its revenue in the first half of 2025 came from the U.S. It fully launched its new generation, Inspire V, in the U.S. in May 2025.[^insq2]

## What was wrong

- Customers could not buy the product as soon as it went on sale: a physician and centre had to meet training, contracting and onboarding criteria before they could purchase and implant Inspire V.[^insq2]
- Patients and physicians waited for Inspire V rather than take the older device, and some customers used up Inspire IV stock before buying the new one.[^insq2]
- How centres would bill payers for the new procedure was unsettled. Inspire V was billed under a different procedure code from Inspire IV in 2025, and the company described continuing confusion over coding and reimbursement among Medicare, its contractors and other payers.[^ins10k]

## What changed

The company pushed out the timeline for completing the transition.[^insprel] In November 2025 it expected delays to last through the end of 2025 or early 2026, while centres completed the criteria.[^insq3] By February 2026 it expected the coding to move to the older code with a modifier, and said confusion would last until there was public guidance and enough processed claims.[^ins10k] The filings don't describe a change to how launches are prepared.

## Results

- In August 2025 the company cut its full-year revenue guidance to $900–910 million, from $940–955 million, saying the launch was going slower than expected.[^insprel]
- Revenue for 2025 came in at $912.0 million, up 13.6% on 2024.[^ins10k] The filings don't say how much of the gap to the prior guidance came from the launch.

## Lessons

- A launch date means little if customers can't sign for the product yet. Here the product went on sale while centres still had contracting and onboarding steps to complete, and the payer coding for the procedure was still unsettled.[^insq2][^ins10k]
- An old product's inventory and a waiting customer base slow the switch even after the paperwork is ready.[^insq2]
- **Check to apply:** for the last launch, list the on-sale date beside the dates when the contract terms, order form, price book entry and the customer's billing or reimbursement path were ready, and count the customers who could actually place an order in the first 30 days.
- **Evidence boundary:** the filings show that contracting, onboarding and payer coding lagged the launch and that guidance was cut. They say nothing about Inspire's quoting tools, price books or its own invoicing, and the billing problem sat with centres and payers, not with Inspire's billing.

## How it transfers

- **What carries over:** A launch date only counts once customers can actually buy: the contract terms, onboarding steps and the customer's billing path need to be ready by the on-sale date.[^insq2][^ins10k]
- **What was specific to this case:** Inspire sold an implanted device mainly to U.S. hospitals and surgery centres, which had to meet training, contracting and onboarding criteria before buying; they also had to bill payers under a procedure code that was still unsettled, and they held stock of the older device.[^insq2][^ins10k]
- **For a smaller or differently priced company:** Run the same check on the last launch at a software or smaller company: put the on-sale date beside the dates the price book entry, order form and billing setup were live, and count customers who could place an order in the first 30 days.

[^insprel]: Inspire Medical Systems, second quarter 2025 results release (Form 8-K exhibit), 2025-08-04.
[^insq2]: Inspire Medical Systems, Form 10-Q for the quarter ended 30 June 2025, 2025-08-04.
[^insq3]: Inspire Medical Systems, Form 10-Q for the quarter ended 30 September 2025, 2025-11-03.
[^ins10k]: Inspire Medical Systems, Form 10-K for fiscal 2025, 2026-02-13.
