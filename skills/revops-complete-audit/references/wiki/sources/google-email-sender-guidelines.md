---
type: Source
title: "Google: email sender guidelines and FAQ"
description: "Google's requirements for sending to Gmail: bulk senders (5,000+ a day) need SPF, DKIM and DMARC (p=none allowed), one-click unsubscribe, a spam rate under 0.10% and never 0.30%; unsubscribes recommended within 48 hours."
status: stable
tags: [source, compliance, outbound]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
resource: https://support.google.com/a/answer/81126
x-revops-published: "undated"
x-revops-read: "2026-12-22"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Google: email sender guidelines and FAQ

## What it is

A mailbox provider's help pages (guidelines and FAQ).

## What it supports

- Bulk senders publish a DMARC policy; p=none is enough.
- Marketing and subscribed messages support one-click unsubscribe.
- Keep the reported spam rate below 0.10% and never reach 0.30%.
- Google recommends fulfilling unsubscribe requests within 48 hours.

## Limits and bias

- A provider's policy, not law; it applies to mail sent to Gmail addresses.
