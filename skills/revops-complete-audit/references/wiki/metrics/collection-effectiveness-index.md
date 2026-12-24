---
type: Metric
title: "Collection effectiveness index (CEI)"
description: "Of the receivables that could have been collected in a month, the share that was: a measure of collection quality to read beside DSO."
status: draft
tags: [billing, collections, finance]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.contract-to-cash.collection_effectiveness_index
x-revops-synonyms: ["CEI"]
x-revops-hint: "Monthly: (beginning receivables + credit sales − ending total receivables) ÷ (beginning receivables + credit sales − ending current receivables) × 100; the denominator subtracts current (not yet due) receivables, not total."
x-revops-spec: { kind: ratio, unit: percent, aggregation: formula, window: month, cohort: none, grain: invoice, excludes: [unbilled_amounts], inputs: [], direction: higher_better }
sources:
  - { id: crfdef, resource: /sources/crf-nsdtr-definitions.md }
  - { id: crfq3, resource: /sources/crf-nsdtr-results-q3-2026.md }
  - { id: accttools, resource: /sources/accountingtools-cei-2026.md }
  - { id: versapay, resource: /sources/versapay-cei-2023.md }
  - { id: allianz, resource: /sources/allianz-trade-cei.md }
  - { id: stripe, resource: /sources/stripe-billing-analytics.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/billing-collections.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "finance or the credit team owns collections and the figure; RevOps reports it next to DSO and billing data" }
---

# Collection effectiveness index (CEI)

## Definition

Of everything that was collectable in a period (what was owed at the start plus what was invoiced on credit during it, less what is not yet due at the end), the share actually collected.[^accttools][^crfdef] A result near 100% means almost everything due was collected.[^accttools] It measures how well collections work; [days sales outstanding](days-sales-outstanding.md) measures how fast cash arrives.[^versapay][^allianz]

## Formula

- **Formula:** (beginning total receivables + credit sales in the month − ending total receivables) ÷ (beginning total receivables + credit sales in the month − ending current receivables) × 100.[^accttools][^versapay]
- **Numerator:** what was collected: opening receivables plus new credit invoices, less what is still open at the end.[^accttools]
- **Denominator:** what was collectable: the same, less only the receivables that are current (not yet due) at the end.[^accttools]
- **Window:** one month here. The Credit Research Foundation computes a quarterly version using a month of average sales (quarterly credit sales ÷ 3), so its figures are not monthly CEI.[^crfdef]
- **Excluded:** cash and card sales settled at purchase, which never become receivables,[^accttools] and amounts not yet invoiced.[^unsourced]

## When and how it is measured

Monthly from the receivables ledger and its ageing report, which splits balances into current and past-due buckets.[^stripe] It needs three numbers per month: opening receivables, credit invoices raised, and closing receivables split into current and overdue.[^crfdef] Report it with DSO, the ageing report and the [bad debt rate](bad-debt-rate.md), because each misses something the others catch.[^accttools]

## Benchmarks

The only dated survey found is the Credit Research Foundation's, which uses its quarterly variant and samples trade creditors in general, not software companies.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| US trade creditors, independent median | 84.01 | Q3 2026; CRF members; respondent count and mix not stated; quarterly variant | Credit Research Foundation[^crfq3] | survey |
| same, prior quarter | 79.35 | Q2 2026; same | Credit Research Foundation[^crfq3] | survey |
| same, a year earlier | 81.00 | Q3 2025; same | Credit Research Foundation[^crfq3] | survey |
| Rule of thumb | 80% or above good; near 100% ideal but often unrealistic | 2023; one receivables-software vendor | Versapay[^versapay] | vendor |
| Rule of thumb | close to 100% | undated; trade-credit insurer; different denominator | Allianz Trade[^allianz] | vendor |

**Where sources disagree.** Allianz Trade divides by beginning receivables plus credit sales, without subtracting ending current receivables, so its CEI reads lower than the standard formula on the same ledger.[^allianz][^accttools] The CRF median (79–84 over the last year) sits around Versapay's 80% "good" line, so 80% is a median, not a stretch target.[^crfq3][^versapay]

## What good looks like

- CEI is computed monthly on the standard denominator (ending current receivables subtracted), with the formula written next to the figure.[^accttools][^allianz]
- It sits at or above about 80%, near the Credit Research Foundation's median of 79–84 over the last four quarters reported.[^crfq3][^versapay]
- It is reported beside DSO: a high CEI with a low DSO means effective, quick collection; a low CEI with a high DSO points to a collections problem.[^allianz]
- Write-offs in the month are shown next to it, so a jump in CEI from writing debts off is not read as better collection.[^accttools]
- **By company type:** card-collected self-serve revenue never enters receivables, so CEI describes only the invoiced book;[^accttools] enterprise sellers that invoice annually in advance have large current balances in renewal months, which the denominator removes but DSO does not.[^unsourced]

## Pitfalls

- **Wrong denominator.** Dropping the "− ending current receivables" term (as one insurer's formula does) gives a lower, different number.[^allianz]
- **Write-offs inflate it.** Every fall in receivables counts as collected, so writing off bad debt raises CEI.[^accttools]
- **It hides ageing.** CEI says nothing about how old the remaining overdue balances are; read the ageing report.[^accttools][^stripe]
- **Quarterly and monthly figures don't compare.** The CRF's version is reported quarterly and uses a month of average sales; don't benchmark a monthly CEI against it without saying so.[^crfdef]
- **Not a substitute for DSO.** CEI measures how much of what was due was collected; DSO measures how many days of sales are outstanding. Track both.[^versapay][^allianz]

[^crfdef]: Credit Research Foundation, "Directions, formulas and definitions for completion of the NSDTR", undated.
[^crfq3]: Credit Research Foundation, "National Summary of Domestic Trade Receivables: results summary", third quarter 2026.
[^accttools]: Bragg, "Collection effectiveness index", AccountingTools, 2026-07-11.
[^versapay]: Versapay, "Collection effectiveness index (CEI)", 2023-02-08 (vendor).
[^allianz]: Allianz Trade, "Collection effectiveness index", undated (trade-credit insurer).
[^stripe]: Stripe, "Billing analytics" documentation, undated (vendor).
[^unsourced]: The agent's reasoning; needs a source.
