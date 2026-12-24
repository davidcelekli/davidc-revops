---
type: Metric
title: "Template compliance rate"
description: "Share of marketing templates that carry every required element: sender identity, a working unsubscribe, a postal address where required, and one-click unsubscribe for bulk consumer-mailbox sends."
status: draft
tags: [compliance, outbound]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.marketing-demand.template_compliance_rate
x-revops-synonyms: []
x-revops-hint: "Marketing templates with every element the applicable rules require / marketing templates; a template labelled service whose content promotes counts as marketing."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: none, grain: content_asset, splits: [channel], direction: higher_better }
sources:
  - { id: ftc, resource: /sources/ftc-can-spam-compliance-guide.md }
  - { id: goog, resource: /sources/google-email-sender-guidelines.md }
  - { id: yahoo, resource: /sources/yahoo-sender-best-practices.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: owned_by, to: /roles/marketing-operations.md }
---

# Template compliance rate

## Definition

Whether each marketing template meets the content rules: accurate identity, a postal address and an opt-out in the US, and one-click unsubscribe for bulk senders to Gmail and Yahoo.[^ftc][^goog][^yahoo] A message's primary purpose, not its label, decides whether it is commercial.[^ftc]

## Formula

- **Template compliance rate** = marketing templates with every required element ÷ marketing templates.[^unsourced]

## When and how it is measured

When a template is created or changed, and before a campaign.[^unsourced]

## Benchmarks

No benchmark applies: the target is 100%.

## What good looks like

- No template goes live without the elements, checked by content, not by its label.[^unsourced]

## Pitfalls

- Promotional wording in a "service" template makes it marketing.[^ftc]

[^ftc]: FTC, CAN-SPAM compliance guide (regulator).
[^goog]: Google, email sender guidelines (provider).
[^yahoo]: Yahoo, sender best practices (provider).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
