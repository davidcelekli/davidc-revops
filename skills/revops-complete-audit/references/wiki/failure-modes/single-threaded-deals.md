---
type: Failure Mode
title: "Single-threaded deals"
description: "Opportunities depend on one buyer contact, usually not the decision-maker, so they stall or die when that person can't get a yes."
status: stable
tags: [sales, pipeline]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: ebsta25, resource: /sources/ebsta-pavilion-2025.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: gitent, resource: /sources/gitlab-enterprise-manager-operating-rhythm.md }
  - { id: meddicc, resource: /sources/meddicc-origin-and-elements.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: grosser, resource: /sources/lenny-grosser-vercel-gtm-2025.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /areas/sales.md }
  - { rel: signalled_by, to: /metrics/stakeholders-per-opportunity.md }
  - { rel: fix_verified_by, to: /metrics/opportunity-win-rate.md }
  - { rel: causes, to: /failure-modes/stale-pipeline.md }
  - { rel: applies_to, to: /segments/enterprise.md }
  - { rel: applies_to, to: /segments/mid-market.md }
  - { rel: applies_to, to: /segments/complex-deal.md }
---

# Single-threaded deals

## What happens

The rep works the deal through one friendly contact, often a user or evaluator. The decision-maker is met late or never, so when that contact leaves, loses the budget argument or goes quiet, the deal stalls and slips.[^unsourced] In one vendor's data, new-business deals involved about 8 stakeholders, and engaging decision-makers in the first two stages went with win rates about 55% higher; that is a correlation, not proof that adding contacts causes wins.[^ebsta25] One company that uses agents to diagnose lost deals names failure to reach the economic buyer as a typical cause.[^grosser]

## Signal

- Late-stage opportunities with one engaged buyer contact, or none with authority to sign.[^ebsta25]
- Stakeholder counts well below the vendor averages of about 8 for new business and 5 for expansion.[^ebsta25]

## How to check

Ask SAL-Q01. Count engaged buyer contacts and decision-makers on late-stage open deals, and compare win rates for deals with and without a decision-maker engaged by stage 2.[^ebsta25]

## Fix

- Require a decision-maker and a champion as linked, engaged contacts before the value or proposal stage. One operator's company required an executive backer and an internal advocate before leaving the value case.[^operator]
- Require the economic buyer and decision process before late stages, as MEDDICC does, and know who signs before entering procurement.[^meddicc][^abel]
- For technical products, also engage the buyer's technical stakeholders, including security, before the commercial offer.[^gitwin]
- Review multithreading in deal reviews, and bring the account team into chosen deals, as GitLab does each month.[^gitent]
- Owner: sales managers, with RevOps building the contact-role fields and report.
- Common snag: reps add names without engaging them. Measure meetings and replies, not contacts added.[^unsourced]

## How to verify the fix

The early decision-maker rate rises, and win rate for deals reaching stage 2 improves over the next two or three quarters.[^ebsta25]

## What good looks like

- Every deal past the value stage has an engaged decision-maker and champion.[^operator][^ebsta25]
- Single-contact late-stage deals are a short list reviewed each week.[^gitent]
- In vendor data, a decision-maker relationship score above 40 went with a 400% lift in win rate, as the vendor states it.[^ebstagtm]

## Varies by segment

Matters most in [enterprise](../segments/enterprise.md), [mid-market](../segments/mid-market.md) and [complex deals](../segments/complex-deal.md) with large buying groups, where the signer may be the CFO, legal, a business-unit head or procurement.[^abel] In transactional SMB deals the buyer often decides alone, so the test is whether that person is engaged.[^unsourced]

[^ebsta25]: Ebsta and Pavilion, GTM Benchmarks 2025, 655,000 opportunities worth $48B plus 2,000+ sales leaders surveyed (vendor; correlational).
[^ebstagtm]: Ebsta and Pavilion, GTM Benchmarks 2025, same report (vendor; relative percentages).
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^gitent]: GitLab Handbook, "Enterprise area sales manager handbook", undated (CC BY-SA 4.0; ideas only).
[^meddicc]: MEDDICC, "Who created MEDDIC" and home page, undated.
[^abel]: Lenny's Podcast, "The ultimate guide to founder-led sales", with Jen Abel, 2024-11-24 (self-reported from client work).
[^grosser]: Lenny's Podcast, "What world-class GTM looks like in 2026", with Jeanne DeWitt Grosser, 2025-11-30 (self-reported).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
