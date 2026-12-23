---
type: Case Study
title: "Honeycomb: Co-sell registration and partner credit"
description: "An observability vendor co-sold through a cloud marketplace."
status: stable
tags: [case, public]
x-revops-case-profile: { motion: partner-channel, industry: "observability" }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/honeycomb-partner-registration.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/marketing.md }
  - { rel: illustrates, to: /connective/lead-lifecycle.md }
  - { rel: illustrates, to: /areas/sdr-bdr.md }
  - { rel: illustrates, to: /failure-modes/pipeline-credit-disputed.md }
---

# Honeycomb: Co-sell registration and partner credit

## Situation

An observability vendor co-sold through a cloud marketplace.[^public-record]

## What was wrong

Staff copied co-sell information between CRM and the partner portal, slowing submissions.[^public-record]

## What changed

The team integrated CRM and its partner portal so submissions and updates could move between them.[^public-record]

## Results

AWS reports submissions doubled in 11 days. The observed gain concerns registration, and the write-up does not establish incremental wins.[^public-record]

## Lessons

**Check to apply.** Follow each partner opportunity ID from submission through acceptance, progression and booked outcome. Reconcile duplicates and separate partner sourced, partner influenced and marketplace transacted.

**Evidence boundary.** The vendor took part in or sells into this workflow. Its customer account is evidence of the reported process. Outcomes and counterfactuals need independent verification.[^public-record]

## How it transfers

- **What carries over:** Integrating the CRM with the partner portal let co-sell submissions and updates move between them without copying.[^public-record] The check is to follow each partner opportunity ID from submission to acceptance, progression and a booked outcome.
- **What was specific to this case:** This was an observability vendor co-selling through a cloud marketplace, and the reported gain (submissions doubled in 11 days) concerns registration, not incremental wins; the write-up is AWS's account.[^public-record]
- **For a smaller or differently priced company:** Do the same check in a spreadsheet at a smaller company with one reseller or referral partner: give each partner deal one ID in the CRM, and each quarter split bookings into partner sourced, partner influenced and partner transacted.

[^public-record]: [Source notes and original publication](../sources/honeycomb-partner-registration.md).
