---
type: Metric
title: "Suppression compliance rate"
description: "Share of opted-out addresses that received no send after the applicable legal deadline."
status: draft
tags: [compliance, outbound]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.marketing-demand.suppression_compliance_rate
x-revops-synonyms: []
x-revops-hint: "Opted-out addresses with no send after opt-out date + the strictest applicable deadline (US and Canada 10 business days, Australia 5 working days) / opted-out addresses seen in the send log or list."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: none, grain: record, splits: [region, channel], direction: higher_better }
sources:
  - { id: ftc, resource: /sources/ftc-can-spam-compliance-guide.md }
  - { id: crtc, resource: /sources/crtc-casl-faq.md }
  - { id: acma, resource: /sources/acma-avoid-sending-spam.md }
  - { id: goog, resource: /sources/google-email-sender-guidelines.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: owned_by, to: /roles/marketing-operations.md }
---

# Suppression compliance rate

## Definition

Whether opt-outs are honoured in time. The US and Canada allow 10 business days, Australia 5 working days.[^ftc][^crtc][^acma] Mailbox providers ask for faster, such as 48 hours, as policy rather than law.[^goog]

## Formula

- **Suppression compliance rate** = opted-out addresses with no send after the legal deadline ÷ opted-out addresses in the send log or list.[^unsourced]
- Report sends inside the legal deadline but past a provider's window separately.[^unsourced]

## When and how it is measured

Before each send and monthly over the send log.[^unsourced]

## Benchmarks

No benchmark applies: the target is 100%.

## What good looks like

- One suppression list covers every sending tool, and a planned send to a listed address is blocked.[^unsourced]

## Pitfalls

- Suppression kept per tool lets an opt-out in one tool miss another.[^unsourced]

[^ftc]: FTC, CAN-SPAM compliance guide (regulator).
[^crtc]: CRTC, CASL FAQ and the Act (regulator).
[^acma]: ACMA, avoid sending spam (regulator).
[^goog]: Google, email sender guidelines (provider).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
