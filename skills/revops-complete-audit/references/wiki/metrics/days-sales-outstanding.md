---
type: Metric
title: "Days sales outstanding (DSO)"
description: "How many days of sales are sitting unpaid in accounts receivable: the average time invoices take to turn into cash."
status: stable
tags: [billing, collections, finance]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.contract-to-cash.days_sales_outstanding
x-revops-synonyms: ["DSO", "debtor days"]
x-revops-hint: "State the method: simple is month-end receivables / billed sales in the month x days; countback walks back months of billed sales; leave out amounts not yet invoiced and card payments settled at purchase."
x-revops-spec: { kind: duration, unit: days, aggregation: formula, clock: calendar, window: month, cohort: none, grain: company, excludes: [unbilled_amounts, paid_at_purchase], inputs: [], direction: lower_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: upflow, resource: /sources/upflow-b2b-payments-2024.md }
  - { id: stripe, resource: /sources/stripe-billing-analytics.md }
  - { id: cpaper, resource: /sources/common-paper-benchmark.md }
  - { id: salesforce, resource: /sources/salesforce-10k-fy2026.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: gitproc, resource: /sources/gitlab-procurement.md }
x-revops-relations:
  - { rel: measures, to: /areas/billing-collections.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "finance owns collections and the figure; RevOps reports it next to billing and deal data" }
---

# Days sales outstanding (DSO)

## Definition

Days sales outstanding (DSO) is how many days of sales are still unpaid in accounts receivable at the end of a period: how long, on average, invoices take to become cash.[^upflow]

## Formula

- **Simple method:** accounts receivable at period end ÷ billed sales in the period × days in the period.[^unsourced]
- **Countback method:** start from the latest month and count back the days of billed sales it takes to add up to the receivable balance. Upflow's benchmark uses it.[^upflow] It handles uneven billing better, which matters when annual invoices bunch in one quarter.[^unsourced]
- **Window and exclusions:** monthly, with a trailing three-month view; leave out amounts not yet invoiced and card payments settled at purchase. State the method, because the two give different answers.[^unsourced]

## When and how it is measured

From the billing or finance system's receivables and billed sales, at month end. Read it with the ageing report, which groups unpaid balances by how long they have been outstanding.[^stripe]

## Benchmarks

This table is the wiki's single home for DSO and payment-term figures.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| All industries, median | 56 days | 500+ organisations on one vendor's platform, countback method; data period not stated; published 2024-07 | Upflow[^upflow] | vendor |
| SaaS, median | about 59 days | same | Upflow[^upflow] | vendor |
| SaaS, top quartile | 38 days | same | Upflow[^upflow] | vendor |
| Payment delay when card is over 40% of the payment mix | about 1 day median, against about 15 days when card is under 20% | same | Upflow[^upflow] | vendor |
| Standard payment term in signed agreements | 30 days from invoice in 62% | smaller technology companies on one vendor's templates, 2024 | Common Paper[^cpaper] | vendor |
| Typical terms at one large enterprise seller | 30 days, invoiced annually in advance | fiscal 2026 | Salesforce 10-K[^salesforce] | filing |

## What good looks like

- DSO is reported monthly, with the method stated, against a target.[^upflow][^unsourced]
- For a SaaS company invoicing on net 30, one vendor's median is about 59 days and top quartile 38.[^upflow]
- Every invoice in the oldest ageing bands has a named owner.[^stripe][^unsourced]
- Payment terms beyond the standard are priced, so long terms are rare; PostHog lowers the discount for each 15 days beyond net 30.[^phrules]
- **By company type:** card-heavy payment mixes show a median delay of about a day in one vendor's data.[^upflow] Enterprise sellers invoicing annually in advance on 30-day terms, as Salesforce does, see swings when renewals bunch.[^salesforce][^unsourced] Supplier set-up at the buyer can hold the first invoice of any new enterprise customer.[^gitproc]

## Pitfalls

- Annual invoicing in one quarter inflates that quarter's DSO with no change in payment behaviour; compare like quarters.[^salesforce][^unsourced]
- A falling DSO can hide write-offs; read it with bad-debt write-offs.[^unsourced]
- Card-collected revenue flatters DSO; report invoiced and card revenue apart.[^upflow][^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^upflow]: Upflow, "State of B2B payments 2024", 2024-07-12 (vendor).
[^stripe]: Stripe, "Billing analytics" documentation, undated (vendor).
[^cpaper]: Common Paper, contract benchmark, second edition, 2024 (vendor).
[^salesforce]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^gitproc]: GitLab Handbook, "Procurement", modified 2026-11-04.
