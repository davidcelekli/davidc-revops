---
type: Metric
title: "Unbilled usage rate"
description: "Share of metered, billable usage in a period that has no matching invoice line at the contract rate."
status: stable
tags: [billing, usage-based, revenue-leakage]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.contract-to-cash.unbilled_usage_rate
x-revops-synonyms: []
x-revops-hint: "Value at contract rates of billable usage with no invoice line, plus underbilled shortfall / all billable usage value in the month; run after arrears billing closes and leave out prepaid drawdown."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: month, cohort: none, grain: usage_line, excludes: [non_billable_usage], direction: lower_better }
sources:
  - { id: metering, resource: /sources/stripe-meter-event-recording.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: awspo, resource: /sources/aws-marketplace-private-offers-docs.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: stripe, resource: /sources/stripe-billing-analytics.md }
x-revops-relations:
  - { rel: measures, to: /areas/billing-collections.md }
  - { rel: measures, to: /areas/closed-won-handoff.md }
  - { rel: owned_by, to: /roles/business-systems-analyst.md, note: "the metering-to-invoice join; billing operations in finance acts on the gap" }
  - { rel: applies_to, to: /segments/usage-based.md }
  - { rel: applies_to, to: /segments/hybrid-pricing.md }
  - { rel: applies_to, to: /segments/api-product.md }
---

# Unbilled usage rate

## Definition

The share of billable usage that the product metered in a period but billing never charged for, or charged at the wrong rate. Billable usage means usage above a commitment, pay-as-you-go use, or credits drawn beyond a balance. Usage billed through spreadsheets is one named cause of revenue leakage.[^mgi]

## Formula

This wiki's suggested definition:[^unsourced]

- **Numerator:** value, at the contract rate, of billable usage with no matching invoice line, plus the shortfall where it was billed at a lower rate.
- **Denominator:** value of all billable usage in the period, at contract rates.
- **Window:** monthly, after the billing run for the period closes.
- **Excluded:** usage inside a prepaid commitment (drawn down, not invoiced) and usage a contract makes free.

## When and how it is measured

Join metered usage by account and product to the contract rates loaded in billing, then to invoice lines. Run it after usage billed in arrears has been invoiced; Datadog, for example, bills overage monthly in arrears.[^datadog] Note that some billing tools leave metered usage out of their recurring-revenue reports, so it has to be joined separately.[^stripe]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Revenue leakage of all kinds, not usage alone | framed as at least 3–5% of revenue | analyst summary of a paywalled report, 2025-12 | MGI Research[^mgi] | research |

No published rate for unbilled usage itself was found.

## What good looks like

- The rate is measured monthly and reported to finance.[^unsourced]
- Every usage contract has its rate, commitment and overage rate loaded before the start date, so nothing is billed at list by default.[^operator][^unsourced]
- Private offers and discounted rates have tracked end dates; on AWS Marketplace, usage reverts to public rates when a private offer ends.[^awspo]
- Credit limits are enforced in the product before overage is billed, as Figma planned from March 2026.[^figma]
- **By company type:** hybrid-pricing businesses that grant credits with seats need it once limits are enforced.[^figma] Fixed-fee seat subscriptions don't meter billable usage.

Before valuing an unbilled balance, verify the executed tariff schedule, unit definition and overage trigger, even when the prepaid minimum is zero. If the applicable rate is unresolved, report accepted units and status separately from dollars. Any dollar scenarios should name the rate assumption. Separate usage awaiting an invoice within terms from overdue billing, and reconcile late events without replaying retries.[^unsourced]

## Pitfalls

- **The meter and invoice can disagree temporarily or permanently:** reconcile on the same service period and invoice-finalization state. Track retry duplicates and accepted late events separately. For example, Stripe can accept an event and update a meter summary after the invoice has finalized, without adding it to that invoice or the next one.[^metering]

- Usage that was never metered doesn't show up at all; audit the meter against the contract's billable units.[^unsourced]
- Credit notes issued later can hide the shortfall; count the net amount, and compare a low month with the next, since usage can arrive late.[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^datadog]: Datadog, 10-K for the year ended 2025-12-31.
[^awspo]: AWS, "Preparing a private offer for your AWS Marketplace product", undated.
[^figma]: Figma, 10-K for the year ended 2025-12-31, filed 2026-02-18.
[^stripe]: Stripe, "Billing analytics" documentation, undated (vendor).
[^metering]: Stripe Billing meter event recording.
