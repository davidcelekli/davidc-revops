---
type: Source
title: "Stripe Billing meter event recording"
description: "Stripe Billing meter event recording; primary source for operating examples."
status: stable
tags: [source, deep-research]
generated: { by: "agent/codex", at: "2026-12-11T00:00:00Z" }
resource: https://docs.stripe.com/billing/subscriptions/usage-based/recording-usage-api
x-revops-published: "undated"
x-revops-read: "2026-12-11"
x-revops-evidence: vendor
x-revops-licence: "Summarised only"
---

# Stripe Billing meter event recording

## What it is

Stripe Billing meter event recording.

## What it supports

Stripe records usage against a meter and customer, with an event identifier and timestamp. Its meter aggregates asynchronously. An event accepted after the invoice is final may appear in meter summaries without changing the final invoice or being rolled onto the next one.

## Limits and bias

This describes Stripe-specific behavior. For other billing systems, verify the ingestion window, invoice cutoff and late-event treatment directly.
