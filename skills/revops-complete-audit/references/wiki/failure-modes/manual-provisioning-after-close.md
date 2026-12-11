---
type: Failure Mode
title: "Manual provisioning after close"
description: "After a deal is won, a technical or product team retypes delivery parameters from the order form by hand, so customers wait, some won deals are never provisioned, and entitlements drift from the contract."
status: stable
tags: [closed-won, provisioning, handoff]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: phmanage, resource: /sources/posthog-managing-contracts.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: elasticq, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: ramp, resource: /sources/ramp-postings-2026.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/closed-won-handoff.md }
  - { rel: occurs_in, to: /connective/systems.md }
  - { rel: signalled_by, to: /metrics/won-without-provisioning.md }
  - { rel: signalled_by, to: /metrics/time-to-provision.md }
  - { rel: fix_verified_by, to: /metrics/time-to-provision.md }
  - { rel: fix_verified_by, to: /metrics/won-without-provisioning.md }
  - { rel: causes, to: /failure-modes/booked-deal-differs-from-contract.md, note: "retyped entitlements and rates drift from the signed terms" }
  - { rel: applies_to, to: /segments/data-product.md }
  - { rel: applies_to, to: /segments/api-product.md }
  - { rel: applies_to, to: /segments/usage-based.md }
  - { rel: applies_to, to: /segments/complex-deal.md }
---

# Manual provisioning after close

## What happens

Quoting happens in documents, spreadsheets or a tool not connected to the CRM. When the deal is won, a technical or product team reads the order form and types the delivery parameters into the product by hand.[^operator] Customers wait for access, some won deals are never provisioned, and entitlements, credit balances and rates are typed wrongly, so the product and billing drift from the contract.[^operator][^unsourced] One research firm names manual data transfer and handoffs between systems that people bridge by hand among the causes of revenue leakage.[^mgi]

## Signal

- Won deals with no provisioning or delivery record.[^operator]
- A delivery team working from an inbox, a chat channel or tickets with no structured order data.[^operator][^unsourced]
- Usage billed at list price, or not at all, because contract rates were never loaded.[^mgi]
- Customers asking support or sales for access after signing.[^unsourced]

## How to check

- Ask CWH-Q04 and CWH-Q05.
- Match last quarter's won deals to provisioning records in the product; count the unmatched ones and measure days from won to live.
- For ten recent deals, compare provisioned entitlements, credits and rates with the signed order form.

## Fix

- **Capture delivery parameters on the quote,** not after close: for a data product the data slice, field bundle, frequency and method; for an API product keys, rate limits and credit balances.[^operator]
- **Keep one product catalogue,** with every sellable product mapped to an entitlement in the product.[^operator]
- **Pass the parameters automatically** from the CRM to the product and to billing when the booking check passes.[^operator] Some companies staff this as a quote-to-cash engineering role; Ramp's sits in engineering, not RevOps.[^ramp]
- **For custom products,** check feasibility before close (for example through a custom-product desk with engineering) and open a ticket with the order data attached.[^operator]
- **For usage deals,** load credit balances, commitments, overage rates and metering before the start date, because usage revenue follows consumption.[^snowflake]
- **Monitor** a daily list of won deals with no provisioning record.[^operator]
- Owner: RevOps for the data and integration; the product or delivery team for the set-up.[^operator]
- Common snags: CRM product names that don't map one-to-one to entitlements must be cleaned first; an automatic feed that fails silently is worse than a manual one, so it needs an error queue.[^unsourced]

## How to verify the fix

[Won without provisioning](../metrics/won-without-provisioning.md) falls to near zero and stays there; [Time to provision](../metrics/time-to-provision.md) falls, with standard and custom products shown apart; a sample of provisioned entitlements matches the signed paper.[^unsourced]

## What good looks like

- Every won deal has a provisioning record within its service level.[^operator]
- Standard products provision automatically from the CRM; only custom products need a person.[^operator]
- Metering and contract rates are live before a usage deal's start date.[^snowflake]
- **By company type:** developer products already provision self-serve buyers automatically, so sales-assisted contracts should use the same path.[^twilio][^elasticq] Multi-year credit may be granted a year at a time unless paid upfront, so provisioning must follow the payment terms.[^phmanage]

## Varies by segment

Worst for data and API products and custom deals, where delivery parameters define the product.[^operator] Usage-based and credit deals lose revenue when metering isn't set up.[^snowflake] Simple seat subscriptions suffer less, because seats and tier are easy to retype.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^phmanage]: PostHog Handbook, "Managing contracts", undated.
[^twilio]: Twilio, S-1, 2016-10-07.
[^elasticq]: Elastic, 10-Q for the quarter ended 2026-10-31, filed 2026-11-20.
[^ramp]: Ramp, GTM and systems job postings, 2026 (company).
