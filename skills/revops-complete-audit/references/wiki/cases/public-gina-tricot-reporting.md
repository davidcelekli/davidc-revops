---
type: Case Study
title: "Gina Tricot: Sales and inventory reporting definitions"
description: "A fashion retailer needed coordinated decisions across retail and ecommerce."
status: stable
tags: [case, public]
x-revops-case-profile: { offering: physical-product, industry: "fashion retail" }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/gina-tricot-reporting.md }
x-revops-relations:
  - { rel: illustrates, to: /connective/reporting-dashboards.md }
  - { rel: illustrates, to: /connective/data-model.md }
  - { rel: illustrates, to: /failure-modes/conflicting-metric-definitions.md }
---

# Gina Tricot: Sales and inventory reporting definitions

## Situation

A fashion retailer needed coordinated decisions across retail and ecommerce.[^public-record]

## What was wrong

Marketing, sales, inventory and revenue information sat in separate sources without one reporting view.[^public-record]

## What changed

The company brought the information into a common analytics stack and shared dashboard layer.[^public-record]

## Results

The vendor reports changes in decision speed and reporting culture. It does not establish causal revenue lift.[^public-record]

## Lessons

**Check to apply.** Recompute one retail metric and one ecommerce metric from source transactions. Validate attribution and refund windows and confirm the same grain and definitions before using a cross-channel rollup.

**Evidence boundary.** The vendor took part in or sells into this workflow. Its customer account is evidence of the reported process. Outcomes and counterfactuals need independent verification.[^public-record]

## How it transfers

- **What carries over:** Marketing, sales, inventory and revenue figures from separate sources need one set of definitions and one grain before a cross-channel report can be trusted.[^public-record]
- **What was specific to this case:** A fashion retailer selling through stores and ecommerce, described by its analytics vendor, which reports changes in decision speed but does not establish causal revenue lift.[^public-record]
- **For a smaller or differently priced company:** Recompute one revenue figure from raw transactions in each source system and reconcile refunds and returns; a subscription company does the same by comparing bookings in the CRM with invoices in billing.

[^public-record]: [Source notes and original publication](../sources/gina-tricot-reporting.md).
