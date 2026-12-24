---
type: Metric
title: "Send consent coverage"
description: "Share of planned touches that need consent and carry a consent basis the recipient's jurisdiction accepts."
status: draft
tags: [compliance, outbound]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.marketing-demand.send_consent_coverage
x-revops-synonyms: []
x-revops-hint: "Planned touches where the jurisdiction and recipient type require consent, with an accepted basis dated inside its window / planned touches where consent is required; not legal advice."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: none, grain: record, splits: [region, channel, source], direction: higher_better }
sources:
  - { id: crtc, resource: /sources/crtc-casl-faq.md }
  - { id: ico, resource: /sources/ico-b2b-marketing.md }
  - { id: edpb, resource: /sources/edpb-guidelines-1-2024-legitimate-interest.md }
  - { id: acma, resource: /sources/acma-avoid-sending-spam.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/sdr-bdr.md }
  - { rel: measures, to: /areas/marketing.md }
  - { rel: owned_by, to: /roles/marketing-operations.md }
---

# Send consent coverage

## Definition

Before a send, whether each touch that needs consent has a basis the law accepts: express consent, or an implied basis inside its window. Canada counts implied consent two years from a purchase and six months from an inquiry; the UK treats sole traders as individuals; the EU doesn't accept legitimate interest for marketing email; Australia needs consent for bought lists too.[^crtc][^ico][^edpb][^acma]

## Formula

- **Send consent coverage** = touches needing consent with an accepted, in-window basis ÷ touches needing consent.[^unsourced]
- Windows are counted to the planned send date.[^crtc]

## When and how it is measured

Before every send or sequence launch, from the send list with country, recipient type, consent basis and date.[^unsourced]

## Benchmarks

No benchmark applies: the target is 100%.

## What good looks like

- Touches without a basis are held, not sent, and the list's source is recorded.[^unsourced]

## Pitfalls

- Rules change and vary by country; the rules file carries its read date. Not legal advice.[^unsourced]
- A bought list doesn't carry consent with it.[^crtc]

[^crtc]: CRTC, CASL FAQ and the Act (regulator).
[^ico]: ICO, business-to-business marketing (regulator).
[^edpb]: EDPB Guidelines 1/2024, version 2 (regulator).
[^acma]: ACMA, avoid sending spam (regulator).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
