---
type: Failure Mode
title: "Outbound sent without a consent check"
description: "Sequences go out to bought or scraped lists with no check that each contact's country and recipient type allow it, so touches that need consent are sent without one."
status: draft
tags: [sdr, marketing, compliance]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: crtc, resource: /sources/crtc-casl-faq.md }
  - { id: ico, resource: /sources/ico-b2b-marketing.md }
  - { id: edpb, resource: /sources/edpb-guidelines-1-2024-legitimate-interest.md }
  - { id: acma, resource: /sources/acma-avoid-sending-spam.md }
  - { id: ftc, resource: /sources/ftc-can-spam-compliance-guide.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/sdr-bdr.md }
  - { rel: occurs_in, to: /areas/marketing.md }
  - { rel: signalled_by, to: /metrics/send-consent-coverage.md }
  - { rel: fix_verified_by, to: /metrics/send-consent-coverage.md }
---

# Outbound sent without a consent check

## What happens

A list is loaded into a sequencing tool and sent as one batch, with one rule for everyone. The rules differ: the US needs no prior consent for email but does need identification and an opt-out;[^ftc] Canada needs express consent or an implied basis inside a dated window, and a bought list doesn't create one;[^crtc] the UK lets corporate addresses be emailed but treats sole traders as individuals;[^ico] in the EU, marketing email needs prior consent, apart from similar products sold to existing customers, and legitimate interest can't stand in where consent is required, though rules for named employees at companies vary by member state;[^edpb] Australia needs consent for every address, bought ones included.[^acma]

## Signal

Lists marked purchased or partner with no consent source; one template and cadence for every country; no country or recipient-type field on contacts.[^unsourced]

## How to check

Ask SDR-Q12 and MKT-Q12. Take next week's planned sends and count, by country, the touches that need consent and have no accepted, dated basis.

## Fix

Record country, recipient type, consent basis, consent date and list source on every contact; hold any touch that needs consent and has none, before it is sent.[^unsourced] Keep the rules as dated data with their sources, and have counsel confirm them; this is not legal advice.[^unsourced] Owner: marketing operations, with the SDR leader.

## How to verify the fix

Send consent coverage reaches 100% of touches that need consent, and held touches are reviewed before launch.

## What good looks like

- Every planned touch carries a basis the recipient's country accepts, dated to the send.[^crtc]
- Bought lists are held until consent is shown.[^acma]

## Varies by segment

Most acute for teams selling into Canada, the EU or Australia from a US playbook, and for small-business targets where many recipients are sole traders.[^unsourced]

[^crtc]: CRTC, CASL FAQ and the Act (regulator).
[^ico]: ICO, business-to-business marketing (regulator).
[^edpb]: EDPB Guidelines 1/2024, version 2 (regulator).
[^acma]: ACMA, avoid sending spam (regulator).
[^ftc]: FTC, CAN-SPAM compliance guide (regulator).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
