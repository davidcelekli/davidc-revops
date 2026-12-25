---
type: Failure Mode
title: "Bulk email sent without meeting mailbox provider rules"
description: "High-volume email to Gmail, Yahoo and Outlook addresses goes out without SPF, DKIM, a DMARC policy or one-click unsubscribe, or from templates missing identity and an opt-out, so it lands in spam or is rejected."
status: draft
tags: [marketing, compliance]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: goog, resource: /sources/google-email-sender-guidelines.md }
  - { id: yahoo, resource: /sources/yahoo-sender-best-practices.md }
  - { id: ms, resource: /sources/microsoft-outlook-high-volume-senders.md }
  - { id: ftc, resource: /sources/ftc-can-spam-compliance-guide.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/marketing.md }
  - { rel: signalled_by, to: /metrics/sender-authentication-coverage.md }
  - { rel: signalled_by, to: /metrics/template-compliance-rate.md }
  - { rel: fix_verified_by, to: /metrics/sender-authentication-coverage.md }
---

# Bulk email sent without meeting mailbox provider rules

## What happens

A new sending domain or tool starts a large campaign without authentication. Google and Microsoft require senders of more than 5,000 messages a day to publish SPF, DKIM and a DMARC policy of at least p=none, aligned; Yahoo requires a DMARC policy of at least p=none; Google and Yahoo require one-click unsubscribe on marketing mail.[^goog][^ms][^yahoo] Separately, templates labelled "service" carry offers, which makes them commercial by content.[^ftc]

## Signal

Spam rates near Google's 0.30% ceiling; marketing mail without one-click unsubscribe and a visible unsubscribe link;[^goog] templates without a postal address.[^ftc]

## How to check

Ask MKT-Q14. List every domain that sends more than 5,000 messages a day to consumer mailboxes, with its SPF, DKIM, DMARC and alignment, and review marketing templates for the required elements.

## Fix

Authenticate every sending domain before it sends in bulk; add one-click unsubscribe headers; review templates by content, not label.[^goog][^ftc] Owner: marketing operations with IT.

## How to verify the fix

Sender authentication coverage and template compliance rate both reach 100%, and the reported spam rate stays below 0.10%.

## What good looks like

- Every bulk sending domain authenticated and aligned.[^ms]
- The spam rate below 0.10%, never 0.30%.[^goog]

## Varies by segment

Matters most where buyers use consumer mailboxes: small businesses, sole traders and product-led sign-ups.[^unsourced]

[^goog]: Google, email sender guidelines (provider).
[^yahoo]: Yahoo, sender best practices (provider).
[^ms]: Microsoft, Outlook high-volume sender requirements (provider).
[^ftc]: FTC, CAN-SPAM compliance guide (regulator).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
