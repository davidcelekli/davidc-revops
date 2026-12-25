---
type: Metric
title: "Bad debt rate"
description: "Receivables written off as uncollectable over the trailing 12 months, as a share of invoiced revenue in the same window."
status: draft
tags: [billing, collections, finance]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.contract-to-cash.bad_debt_rate
x-revops-synonyms: ["bad debt ratio", "write-off rate", "bad debt expense ratio"]
x-revops-hint: "Trailing 12 months: write-offs (or, stated as such, the credit-loss provision) ÷ invoiced revenue; never divide by billings that include unbilled or not-yet-recognised amounts, and don't mix provision with write-offs."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: trailing_12m, cohort: none, grain: invoice, excludes: [unbilled_amounts], splits: [segment, region], direction: lower_better }
sources:
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: zoom10k, resource: /sources/zm-10k-fy2026.md }
  - { id: salesforce, resource: /sources/salesforce-10k-fy2026.md }
  - { id: twilio10k, resource: /sources/twilio-10k-2025.md }
  - { id: atradius, resource: /sources/atradius-us-payment-practices-2024.md }
  - { id: bdo, resource: /sources/bdo-cecl-non-financial-2022.md }
  - { id: rsm, resource: /sources/rsm-asu-2025-05.md }
  - { id: kellogg, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: accttools, resource: /sources/accountingtools-cei-2026.md }
  - { id: upflow, resource: /sources/upflow-b2b-payments-2024.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/billing-collections.md }
  - { rel: measures, to: /areas/finance-revenue-recognition.md, note: "the allowance and the provision are accounting estimates" }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "finance owns the allowance and write-offs; RevOps reports the rate next to collections and churn data" }
---

# Bad debt rate

## Definition

The share of invoiced revenue a company gives up as uncollectable. Two figures are both called bad debt: the **provision** (the expense charged to build the allowance for credit losses) and the **write-off** (a receivable removed against that allowance once collection has failed).[^salesforce][^twilio10k] They differ in any year when the allowance grows or shrinks.[^zoom10k]

## Formula

- **Write-off basis (used here):** receivables written off in the trailing 12 months, net of recoveries ÷ invoiced revenue in the same 12 months × 100.[^unsourced]
- **Provision basis (say so if used):** credit-loss provision charged to the income statement ÷ revenue. Public filings give the inputs for both; HubSpot's table shows the amount charged to the statement of operations and the deductions taken from the allowance.[^hubspot]
- **Numerator:** write-offs of invoiced amounts. Companies write off when collection efforts are exhausted or the balance is judged uncollectable.[^salesforce][^twilio10k]
- **Denominator:** revenue that was invoiced in the window. Leave out amounts not yet invoiced.[^unsourced]
- **Window:** trailing 12 months, so a single large write-off doesn't swing a month.[^unsourced]
- **Excluded:** unbilled amounts; credits and refunds for disputes, which are revenue reductions, not credit losses (Zoom keeps such "other reserves" apart, against deferred revenue).[^zoom10k]

## When and how it is measured

Monthly from the finance system's allowance roll-forward (opening balance, provision, write-offs, closing balance), as filed by HubSpot and Zoom.[^hubspot][^zoom10k] Under the current expected credit loss model (CECL, ASC 326), the allowance is booked for expected losses from the day a receivable is recorded, using history, current conditions and forecasts, often through an ageing matrix with a loss rate for each bucket.[^bdo] Since ASU 2025-05, companies may assume balance-sheet-date conditions persist for current receivables, so no macroeconomic forecast is needed; it applies to annual periods beginning after 2025-12-15.[^rsm] Split by segment and region.

For churn reporting, a customer lost through non-payment is counted when the receivable is written off, for example at 90 days past due, not when the invoice first goes late.[^kellogg]

## Benchmarks

Few software companies disclose the inputs, and none publishes the ratio itself. The ratios below are computed by this wiki from the filed tables, on revenue (filings don't give invoiced amounts).

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| HubSpot (SMB and mid-market software) | provision 0.80% and deductions 0.77% of revenue (2024: 0.76% and 0.73%; 2023: 0.87% and 0.77%) | 2025; one company; computed from the filing | HubSpot 10-K[^hubspot] | filing |
| Zoom (enterprise and self-serve) | provision 0.35% and write-offs 0.41% of revenue (fiscal 2025: 0.48% and 0.66%) | fiscal year to 2026-01-31; one company; computed from the filing | Zoom 10-K[^zoom10k] | filing |
| US companies selling on trade credit, all industries | bad debts averaged 8% of B2B credit sales | fieldwork mid-2024; sample not stated on the page read; trade-credit insurer | Atradius[^atradius] | vendor |
| CECL worked example | loss rate on current (not yet due) receivables 1.5%, against 0% under the old model | 2022 illustration, not data | BDO[^bdo] | practitioner |

**Where sources disagree.** Atradius's 8% is about ten times the software filings' rates (under 1%); it measures a cross-industry trade-credit sample, often goods sold on terms to smaller buyers, and comes from a credit insurer.[^atradius][^hubspot][^zoom10k]

### Named companies and their definitions

| Company | Type/lens | Metric as named | Their definition | Value | As of |
|---|---|---|---|---|---|
| HubSpot | SMB and mid-market, freemium | Allowance for doubtful accounts roll-forward | Charged to statement of operations $24.9M; deductions $24.2M; closing allowance $6.8M; revenue $3,131M | 0.80% / 0.77% of revenue (computed) | 2025[^hubspot] |
| Zoom | Seat-based, enterprise and self-serve | Allowance for credit loss roll-forward | Expected losses from write-off history, ageing, payment patterns and specific reserves, adjusted for current conditions; provision $16.9M, write-offs $19.8M, revenue $4,869M | 0.35% / 0.41% of revenue (computed) | fiscal 2026[^zoom10k] |
| Salesforce | Enterprise, sales-led | Allowance for credit losses (policy only) | From loss history, ageing of past-due billings and delinquent-account risk, adjusted for current conditions and forecasts; bad debt expense only up to revenue recognised, any excess against unearned revenue | not disclosed | fiscal 2026[^salesforce] |
| Twilio | API, mostly usage | Allowance for doubtful accounts (policy only) | From history, credit quality and age of balances, with specific allowances for impaired customers; written off when judged uncollectable | not disclosed | 2025[^twilio10k] |

## What good looks like

- The rate is reported on a stated basis (write-off or provision) and the allowance roll-forward reconciles: opening balance + provision − write-offs = closing balance.[^hubspot][^zoom10k]
- For B2B software, write-offs stay under about 1% of revenue, as at HubSpot and Zoom in their latest years.[^hubspot][^zoom10k]
- The allowance is set from an ageing matrix with a loss rate per bucket, including a non-zero rate on current receivables.[^bdo]
- Write-offs follow a written rule (collection exhausted, or a days-past-due trigger), and non-payment churn is booked on the same date.[^salesforce][^kellogg]
- **By company type:** SMB-heavy and self-serve sellers carry higher rates (HubSpot 0.77% of revenue written off) than mixed enterprise books (Zoom 0.41%);[^hubspot][^zoom10k] enterprise sellers invoicing annually in advance can bill well ahead of revenue, so their bad debt expense is capped at revenue recognised.[^salesforce] Card-heavy payment mixes show a median payment delay of about a day in one vendor's data, so less sits in receivables to go bad.[^upflow]

## Pitfalls

- **Provision is not write-off.** Zoom's fiscal 2025 write-offs ($30.9M) ran well above its provision ($22.2M) as the allowance fell; quote one or the other, never a mix.[^zoom10k]
- **Billings in the denominator.** Annual-in-advance invoices include amounts not yet earned; Salesforce books excess allowance against unearned revenue, not expense. Use invoiced revenue.[^salesforce]
- **Credits counted as bad debt.** Service credits are variable consideration that affects revenue, not credit losses; Zoom also keeps reserves other than its credit-loss allowance as reductions of receivables against deferred revenue.[^zoom10k]
- **Write-offs flatter collection metrics.** A write-off reduces receivables, so DSO falls and the collection effectiveness index can rise with no cash collected; read [DSO](days-sales-outstanding.md) and the [collection effectiveness index](collection-effectiveness-index.md) next to this rate.[^accttools]
- **Churn booked twice or never.** A customer lost to non-payment should leave ARR when the receivable is written off, once.[^kellogg] See [logo churn rate](logo-churn-rate.md).
- **Method changes.** CECL (and the ASU 2025-05 expedient) changes the provision's timing, not the eventual write-offs; compare write-offs across a change.[^bdo][^rsm]

[^hubspot]: HubSpot, 10-K for 2025, filed 2026-02-11; allowance roll-forward (XBRL report R49) and results of operations.
[^zoom10k]: Zoom, 10-K for fiscal 2026, filed 2026-02-27; allowance roll-forward (report R42), accounting policies (R27), statement of operations (R5).
[^salesforce]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02; accounting policies (report R27).
[^twilio10k]: Twilio, 10-K for 2025, filed 2026; accounting policies (report R34).
[^atradius]: Atradius, "B2B payment practices trends, United States 2024", 2024 (trade-credit insurer).
[^bdo]: BDO, "CECL for non-financial institutions", 2022-08-23.
[^rsm]: RSM, "Amended guidance for measuring credit losses on short-term receivables", 2025-08-18.
[^kellogg]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^accttools]: Bragg, "Collection effectiveness index", AccountingTools, 2026-07-11.
[^upflow]: Upflow, "State of B2B payments 2024", 2024-07-12 (vendor).
[^unsourced]: The agent's reasoning; needs a source.
