---
type: Source
title: "Stripe: set up tiered pricing"
description: "Stripe Billing documentation on graduated and volume tiers (undated docs)."
status: stable
tags: [source, cpq, pricing]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://docs.stripe.com/subscriptions/pricing-models/tiered-pricing
x-revops-published: "undated"
x-revops-read: "2026-12-29"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Stripe: set up tiered pricing

## What it is

Product documentation for Stripe Billing, read with the Prices API reference (tiers_mode).

## What it supports

- Volume tiers price every unit at the tier the total reaches; graduated tiers price each unit at the tier it falls in.
- Worked example with tiers 1-5 at $7, 6-10 at $6.50 and 11+ at $6: 25 units cost $150 on volume and $157.50 on graduated.
- Under volume tiering the maximum quantity in the period sets the unit price, so the total can fall as quantity rises.
- Tiers are set by an upper bound, up_to, which Stripe's examples treat as inclusive.

## Limits and bias

- Product docs: factual for Stripe only; no sentence states the boundary rule outright.
