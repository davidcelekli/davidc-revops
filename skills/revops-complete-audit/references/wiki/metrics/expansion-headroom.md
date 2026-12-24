---
type: Metric
title: "Expansion headroom"
description: "List-price value an account could still buy: products it doesn't own, seats used beyond those licensed, and the gap to a higher edition, reported per axis and in total."
status: draft
tags: [expansion, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-22T00:00:00Z" }
x-revops-id: revops.renewal-expansion.expansion_headroom
x-revops-synonyms: ["whitespace", "wallet gap"]
x-revops-hint: "Per account: list price of catalogue products not owned + price of seats used above licensed + price gap to the next edition; report each axis apart, summed over customers."
x-revops-spec: { kind: amount, unit: currency, aggregation: sum, window: point_in_time, cohort: active_at_date, grain: account, splits: [owner, segment, product], direction: context }
sources:
  - { id: crwd, resource: /sources/crowdstrike-q4-fy2025-8k.md }
  - { id: atl, resource: /sources/atlassian-q2-fy26-shareholder-letter.md }
  - { id: ibm, resource: /sources/informs-ibm-ontarget-edelman.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md }
---

# Expansion headroom

## Definition

What an existing customer could still buy at list price, on three axes: products, seats and edition.[^atl] Module adoption disclosures show breadth of purchase as its own axis.[^crwd] Estimating each account's remaining spend is how sellers are pointed at it.[^ibm]

## Formula

- Products axis = Σ list price of catalogue products the account doesn't own.[^unsourced]
- Seats axis = (seats used − seats licensed, when positive) × seat price.[^unsourced]
- Edition axis = price of the next edition − price of the current one.[^unsourced]
- Report each axis apart and the total; never mix list price with contracted price.[^unsourced]

## When and how it is measured

Monthly, or before a book review, from the account list, the product catalogue and seat counts.[^unsourced]

## Benchmarks

No benchmark applies: headroom depends on the catalogue.

## What good looks like

- Each rep's plays point at the largest headroom that also has a first-party signal.[^ibm]

## Pitfalls

- Headroom without a signal is a question for the owner, not a play.[^unsourced]
- List price overstates what a customer would pay; use it to rank, not to forecast.[^unsourced]

[^crwd]: CrowdStrike, Form 8-K Exhibit 99.1, 2025-03-04 (filing).
[^atl]: Atlassian, Q2 FY26 shareholder letter, 2026-02-05 (company).
[^ibm]: INFORMS, IBM Edelman fact sheet (research).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
