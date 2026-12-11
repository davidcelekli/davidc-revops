---
type: Source
title: "Stripe: Billing analytics"
description: "Payments vendor documentation for subscription analytics and reports."
status: stable
tags: [source, operations]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
resource: https://docs.stripe.com/billing/subscriptions/analytics
x-revops-published: "undated"
x-revops-read: "2026-12-11"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Stripe: Billing analytics

## What it is

Payments vendor documentation for subscription analytics and reports. (Stripe documentation, undated (read 2026-12-11).)

## What it supports

- MRR growth walk: start MRR plus new, reactivation and expansion, minus contraction and churn, adjusted for currency movements.
- Prebuilt reports include MRR per subscriber, monthly MRR and subscriber roll-forward with retention, and a per-customer log of every MRR change.
- MRR excludes taxes, free plans and metered usage; whether discounts reduce MRR is a setting.
- Accounts receivable ageing groups unpaid invoice balances by how long they have been outstanding.
- Charts use the account time zone while reports use UTC, so monthly totals may not match.

## Limits and bias

- Vendor documentation; its MRR excludes usage-based products.
