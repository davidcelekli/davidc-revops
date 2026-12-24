---
type: Case Study
title: "YourSurprise: Currency flows and treasury consolidation"
description: "An international retailer received and spent money in several currencies."
status: stable
tags: [case, public]
x-revops-case-profile: { offering: physical-product, industry: "retail" }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/yoursurprise-currency.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/billing-collections.md }
  - { rel: illustrates, to: /areas/finance-revenue-recognition.md }
---

# YourSurprise: Currency flows and treasury consolidation

## Situation

An international retailer received and spent money in several currencies.[^public-record]

## What was wrong

The finance team faced scattered workflows, conversion costs and constraints from its existing bank.[^public-record]

## What changed

The company consolidated parts of its treasury workflow and used local currency accounts and FX tools for selected flows.[^public-record]

## Results

The vendor reports savings and operating improvements. It does not publish a legal-entity AR reconciliation design or aging result.[^public-record]

## Lessons

**Check to apply.** Reconcile opening and ending balances by entity and currency. Document reporting FX rules, rate dates and intercompany movements before calculating a comparable aging or cash position.

**Evidence boundary.** The vendor took part in or sells into this workflow. Its customer account is evidence of the reported process. Outcomes and counterfactuals need independent verification.[^public-record]

## How it transfers

- **What carries over:** Consolidate treasury workflows and hold local currency accounts for selected flows; an audit of such a setup reconciles balances by entity and currency before comparing aging.[^public-record]
- **What was specific to this case:** An international retailer receiving and spending money in several currencies, constrained by its existing bank; the account comes from the FX vendor and gives no AR reconciliation or aging result.[^public-record]
- **For a smaller or differently priced company:** A company billing in one currency can skip this. One that bills a few customers abroad should check that invoice, payment and FX rate date sit in the same currency in the ledger before reading aging.

[^public-record]: [Source notes and original publication](../sources/yoursurprise-currency.md).
