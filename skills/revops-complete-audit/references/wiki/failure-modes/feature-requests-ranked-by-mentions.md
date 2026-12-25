---
type: Failure Mode
title: "Feature requests ranked by mentions"
description: "Customer requests in tickets, calls and lost deals are counted as mentions with no account or revenue behind them, so the loudest customer sets the list."
status: draft
tags: [customer-success, product-feedback]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-24T00:00:00Z" }
sources:
  - { id: glcip, resource: /sources/gitlab-customer-issues-prioritization.md }
  - { id: fbrev, resource: /sources/featurebase-revenue-prioritization.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: occurs_in, to: /areas/customer-support.md }
  - { rel: occurs_in, to: /areas/customer-success.md }
  - { rel: signalled_by, to: /metrics/revenue-at-risk-by-feedback-theme.md }
  - { rel: fix_verified_by, to: /metrics/revenue-at-risk-by-feedback-theme.md }
---

# Feature requests ranked by mentions

## What happens

Requests reach product through several channels: support tickets, sales conversations, customer success interactions
and direct customer issues.[^glcip] Each channel keeps its own list, and the lists are merged by counting mentions. One customer
filing every week outranks ten customers asking once, and nobody can say how much revenue sits behind a request.
One feedback tool's request revenue total counts each company once, however many of its people asked.[^fbrev]

## Signal

- Requests carry no link to the customer's account in the CRM.[^glcip]
- The ranked list is a count of tickets or votes, with no company or revenue column.[^unsourced]

## How to check

Ask SUP-Q11. Order requests by requesters and by revenue, and for each check how many different companies share the
need.[^fbrev] Take the top five and count the distinct accounts and their ARR behind each.[^unsourced]

## Fix

- Link every request to the customer record and, when relevant, note the segment or tier.[^glcip]
- Total revenue per request over distinct companies, each once.[^fbrev]
- Treat customer labels and rankings as input to planning, not a strict order.[^glcip]
- Owner: customer success operations, with product.

## How to verify the fix

Revenue at risk by feedback theme can be produced for every theme, and the top themes by accounts and by mentions
are reported side by side.[^unsourced]

## What good looks like

- Each request links the CRM account record and, when relevant, the segment or tier, without naming the customer in
  the request.[^glcip]
- A request's revenue counts each company once.[^fbrev]

## Varies by segment

Enterprise feedback arrives mostly through account teams.[^unsourced] In one published process, customer-facing teams
(sales, customer success, support, solutions architecture) label customer issues per product.[^glcip]

[^glcip]: GitLab Handbook, customer issues prioritization framework (company).
[^fbrev]: Featurebase help, prioritizing requests using customer and company data (vendor).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
