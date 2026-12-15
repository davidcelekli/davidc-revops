---
type: Case Study
title: "Gina Tricot: Sales and inventory reporting definitions"
description: "A fashion retailer needed coordinated decisions across retail and ecommerce."
status: stable
tags: [case, public]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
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

[^public-record]: [Source notes and original publication](../sources/gina-tricot-reporting.md).
