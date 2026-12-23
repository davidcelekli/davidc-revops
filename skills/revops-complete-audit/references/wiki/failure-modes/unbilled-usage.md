---
type: Failure Mode
title: "Usage delivered but not billed"
description: "The product meters usage above a commitment or on pay-as-you-go, but billing never invoices it, or invoices it at the wrong rate."
status: stable
tags: [billing, usage-based, revenue-leakage]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: awspo, resource: /sources/aws-marketplace-private-offers-docs.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: zendesk, resource: /sources/zendesk-outcome-pricing-2024.md }
  - { id: metronome, resource: /sources/metronome-state-ubp-2025.md }
  - { id: mfp, resource: /sources/mfp-jackson-siemens-settlement-2020.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/billing-collections.md }
  - { rel: occurs_in, to: /areas/closed-won-handoff.md }
  - { rel: signalled_by, to: /metrics/unbilled-usage-rate.md }
  - { rel: fix_verified_by, to: /metrics/unbilled-usage-rate.md }
  - { rel: applies_to, to: /segments/usage-based.md }
  - { rel: applies_to, to: /segments/hybrid-pricing.md }
  - { rel: applies_to, to: /segments/api-product.md }
---

# Usage delivered but not billed

## What happens

A customer uses more than its commitment, or uses a pay-as-you-go product, and the product counts it. But the contract rate was never loaded in billing, the meter isn't mapped to an invoice line, or usage reaches invoices by hand through a spreadsheet. The usage is billed late, at list price, or not at all.[^mgi] An analyst firm names spreadsheet usage billing and handoffs between systems bridged by hand as causes of revenue leakage, which it frames at 3–5% or more of revenue.[^mgi] Exposure is growing: 85% of SaaS companies in one vendor survey use some usage pricing.[^metronome]

In [Jackson, Mississippi](../cases/public-jackson-water-unbilled.md), where the city runs the water utility, residents reported getting no bills for months or years after new meters and a new billing system came under one contract, signed at the end of 2012.[^mfp] The city's lawsuit claimed the supplier had never successfully paired such meter and billing systems before; the supplier disputed the city's account.[^mfp]

## Signal

- Metered usage for an account has no matching invoice line for the period, or overage invoices appear in some months and not others.[^unsourced]
- Usage invoices are built in a spreadsheet before they reach the billing tool.[^mgi]
- Customers on expired private offers are still billed the discounted rate, or surprised by public rates.[^awspo]
- After a new meter or billing system goes live, some active accounts get no invoice while others get unusually high ones, as residents reported in Jackson.[^mfp]

## How to check

Ask BIL-Q03 and CWH-Q07. Take the ten largest usage accounts and compare last quarter's metered billable usage with invoiced amounts at contract rates. Measure the gap as the [Unbilled usage rate](../metrics/unbilled-usage-rate.md).

## Fix

- Load the commitment, contract rate, overage rate and rollover rule into billing at provisioning, from the booked deal.[^operator][^unsourced]
- Bill overage on a fixed monthly cycle in arrears from metered data, as Datadog does.[^datadog]
- Reconcile metered usage to invoice lines every month and report the gap.[^mgi][^unsourced]
- Show customers their usage before the invoice, so they spot errors too, as Zendesk's dashboard does.[^zendesk]
- Owner: billing operations, with RevOps owning the contract-rate data and engineering the meter.[^unsourced]
- Common snag: enforcing limits that were never enforced. Figma added AI credits to seats in 2025 and planned to enforce limits only from March 2026.[^figma]

## How to verify the fix

The unbilled usage rate falls to near zero for automated accounts and stays there for three billing cycles.[^unsourced]

## What good looks like

- Every billable unit the product meters maps to one invoice line and one contract rate, and none reaches an invoice through a spreadsheet.[^mgi][^unsourced]
- Private offer and discount end dates are tracked.[^awspo]
- **By company type:** [hybrid pricing](../segments/hybrid-pricing.md) companies that bundle credits with seats see it when limits start to be enforced.[^figma]

## Varies by segment

Applies to [usage-based](../segments/usage-based.md), [hybrid pricing](../segments/hybrid-pricing.md) and [API product](../segments/api-product.md) businesses, where metered usage is a large share of revenue.[^datadog] Fixed-fee seat subscriptions don't meter billable usage.

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^datadog]: Datadog, 10-K for the year ended 2025-12-31.
[^awspo]: AWS, "Preparing a private offer for your AWS Marketplace product", undated.
[^figma]: Figma, 10-K for the year ended 2025-12-31, filed 2026-02-18.
[^zendesk]: Zendesk, outcome-based pricing announcement, 2024-08-28.
[^metronome]: Metronome, "State of usage-based pricing 2025" (vendor survey).
[^mfp]: Seyma Bayram, Jackson Free Press (republished by Mississippi Free Press), "The Siemens Settlement, Explained", 2020-03-04 (news report).
