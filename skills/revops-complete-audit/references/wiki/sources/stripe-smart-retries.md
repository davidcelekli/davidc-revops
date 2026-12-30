---
type: Source
title: "Stripe: Automate payment retries"
description: "Payments vendor documentation for retrying failed subscription and invoice payments."
status: stable
tags: [source, operations]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://docs.stripe.com/billing/revenue-recovery/smart-retries
x-revops-published: "undated"
x-revops-read: "2026-12-29"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Stripe: Automate payment retries

## What it is

Payments vendor documentation for retrying failed subscription and invoice payments. (Stripe documentation, undated (read 2026-12-29).)

## What it supports

- Smart Retries retries failed subscription and invoice payments automatically and is on by default for new Stripe accounts, set to up to 8 retries within 2 weeks.
- The retry window can be set from 1 week to 2 months; a custom schedule allows up to three retries.
- Stripe doesn't retry when there is no payment method or the issuer returns a hard decline code (for example a lost or stolen card); those payments only go through once a new payment method is added.
- When retries run out, the subscription is cancelled, marked unpaid, left past due or paused, as configured.

## Limits and bias

- Vendor documentation for one payments provider; other billing tools retry differently.
- Describes product behaviour, not recovery rates.
