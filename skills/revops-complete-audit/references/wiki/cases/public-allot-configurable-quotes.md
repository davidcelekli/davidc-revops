---
type: Case Study
title: "Allot: Product compatibility and margin at quote approval"
description: "The vendor sold configurations involving part combinations and commercial approval."
status: stable
tags: [case, public]
x-revops-case-profile: {}
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/allot-configurable-quotes.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/cpq-quoting.md }
  - { rel: illustrates, to: /areas/deal-desk.md }
  - { rel: illustrates, to: /areas/closed-won-handoff.md }
  - { rel: illustrates, to: /failure-modes/custom-deal-without-feasibility-check.md }
---

# Allot: Product compatibility and margin at quote approval

## Situation

The vendor sold configurations involving part combinations and commercial approval.[^public-record]

## What was wrong

Downstream teams had to correct some approved quotes because the products could not ship together. Margin information was prepared outside the quote flow.[^public-record]

## What changed

Configuration, pricing, profitability and approvals moved into CPQ rules maintained by the business applications team.[^public-record]

## Results

The vendor reports faster approvals and improved quote accuracy. Its customer story does not separate the effect of each rule.[^public-record]

## Lessons

**Check to apply.** Replay an invalid bill of materials, stale component cost and low-margin override. Confirm incompatible products are blocked and changed pricing receives appropriate reapproval.

**Evidence boundary.** The vendor took part in or sells into this workflow. Its customer account is evidence of the reported process. Outcomes and counterfactuals need independent verification.[^public-record]

## How it transfers

- **What carries over:** Product compatibility and margin checks sit inside the quote approval flow as rules, so an incompatible configuration or a low-margin quote is stopped before approval instead of being corrected downstream.[^public-record]
- **What was specific to this case:** The company sold configurable combinations of parts, and its business applications team maintained the CPQ rules; the account comes from the CPQ vendor and does not separate the effect of each rule.[^public-record]
- **For a smaller or differently priced company:** Replace CPQ rules, in a company with a short price list and no configurable bundles, with a written list of products that can't be sold together and a margin floor checked in the quote template; replay one invalid and one low-margin quote each quarter.

[^public-record]: [Source notes and original publication](../sources/allot-configurable-quotes.md).
