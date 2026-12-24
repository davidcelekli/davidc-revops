---
type: Metric
title: "Sender authentication coverage"
description: "Share of bulk sending domains with SPF, DKIM, a DMARC policy of at least p=none, and alignment."
status: draft
tags: [compliance, outbound]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.marketing-demand.sender_authentication_coverage
x-revops-synonyms: []
x-revops-hint: "Sending domains over 5,000 messages a day to consumer mailboxes with SPF, DKIM, DMARC (p=none or stricter) and alignment / such domains; values as the user reports them."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: none, grain: record, splits: [channel], direction: higher_better }
sources:
  - { id: goog, resource: /sources/google-email-sender-guidelines.md }
  - { id: yahoo, resource: /sources/yahoo-sender-best-practices.md }
  - { id: ms, resource: /sources/microsoft-outlook-high-volume-senders.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: owned_by, to: /roles/marketing-operations.md }
---

# Sender authentication coverage

## Definition

Whether each bulk sending domain meets the mailbox providers' authentication rules. Google, Yahoo and Microsoft all accept a DMARC policy of p=none for bulk senders, with alignment.[^goog][^yahoo][^ms]

## Formula

- **Sender authentication coverage** = bulk sending domains with SPF, DKIM, DMARC and alignment ÷ bulk sending domains.[^unsourced]

## When and how it is measured

When a domain is added and quarterly; the values come from the user's own DNS checks.[^unsourced]

## Benchmarks

No benchmark applies: the target is 100%.

## What good looks like

- Every domain that sends in bulk is authenticated before it sends.[^goog]

## Pitfalls

- Yahoo states no volume threshold; the 5,000 a day is Google's and Microsoft's.[^yahoo]

[^goog]: Google, email sender guidelines (provider).
[^yahoo]: Yahoo, sender best practices (provider).
[^ms]: Microsoft, Outlook high-volume sender requirements (provider).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
