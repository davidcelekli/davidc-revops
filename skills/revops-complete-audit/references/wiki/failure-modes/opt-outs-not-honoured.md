---
type: Failure Mode
title: "Opt-outs not honoured in time"
description: "People who unsubscribed keep getting email past the legal deadline, because each sending tool keeps its own suppression list."
status: draft
tags: [marketing, sdr, compliance]
x-revops-severity: high
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: ftc, resource: /sources/ftc-can-spam-compliance-guide.md }
  - { id: crtc, resource: /sources/crtc-casl-faq.md }
  - { id: acma, resource: /sources/acma-avoid-sending-spam.md }
  - { id: goog, resource: /sources/google-email-sender-guidelines.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/marketing.md }
  - { rel: occurs_in, to: /areas/sdr-bdr.md }
  - { rel: signalled_by, to: /metrics/suppression-compliance-rate.md }
  - { rel: fix_verified_by, to: /metrics/suppression-compliance-rate.md }
---

# Opt-outs not honoured in time

## What happens

An unsubscribe in the marketing tool doesn't reach the sales sequencer, so the person keeps getting sales email. The US and Canada allow 10 business days to honour an opt-out and Australia 5 working days;[^ftc][^crtc][^acma] mailbox providers ask for faster, as policy.[^goog]

## Signal

Complaints from people who unsubscribed; send logs showing sends after an opt-out date; more than one suppression list.[^unsourced]

## How to check

Ask MKT-Q13. Join the suppression list to the send log and count sends after the opt-out date plus the applicable deadline.

## Fix

One suppression list, synced to every sending tool within a day, and a pre-send check that blocks any listed address or domain.[^unsourced] Owner: marketing operations.

## How to verify the fix

Suppression compliance rate reaches 100%, with no send after the deadline over a full month.

## What good looks like

- One suppression list, read by every tool before every send.[^unsourced]
- Opt-outs honoured well inside the strictest deadline that applies.[^acma]

## Varies by segment

Worse where marketing and sales use separate tools, or where partners send on the company's behalf.[^unsourced]

[^ftc]: FTC, CAN-SPAM compliance guide (regulator).
[^crtc]: CRTC, CASL FAQ and the Act (regulator).
[^acma]: ACMA, avoid sending spam (regulator).
[^goog]: Google, email sender guidelines (provider).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
