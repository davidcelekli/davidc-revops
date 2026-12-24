---
type: Failure Mode
title: "Leads at owned accounts misrouted"
description: "Leads from customers or accounts with an owner go into the new-business queue instead of to the account executive or CSM who should have them."
status: stable
tags: [lead-lifecycle]
x-revops-severity: medium
x-revops-effort: S
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: pocus, resource: /sources/pocus-pql-guide-2021.md }
  - { id: fw2021, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: clay, resource: /sources/clay-anthropic-case-study.md }
  - { id: leandata, resource: /sources/leandata-inactive-owner-reassignment.md }
x-revops-relations:
  - { rel: signalled_by, to: /metrics/owned-account-touch-rate.md, note: "outbound lists that land on accounts someone already works" }
  - { rel: occurs_in, to: /connective/lead-lifecycle.md }
  - { rel: signalled_by, to: /metrics/lead-reassignment-rate.md }
  - { rel: fix_verified_by, to: /metrics/lead-reassignment-rate.md }
---

# Leads at owned accounts misrouted

## What happens

A BDR cold-calls an existing customer, or an expansion request waits in a new-business queue.
Customers get mixed messages, and account owners lose trust in routing (inference).[^unsourced]
Existing customers are part of demand: Forrester's 2021 waterfall added renewal, cross-sell and
upsell as opportunity types for that reason.[^fw2021]

## Signal

- A high [lead reassignment rate](../metrics/lead-reassignment-rate.md).
- Leads matched to customer accounts sitting in the BDR or new-business queue.
- Complaints from account executives or CSMs.

## How to check

Walk through a customer lead (LLC-Q06). Check that leads are matched to accounts before routing, and
compare where last month's customer-account leads went with the written ownership rules.

## Fix

Match leads to accounts before routing. Write the ownership rules down: a new team, a net-new
opportunity or an unrelated product goes to the account executive; the same team expanding the
current agreement goes to the CSM. Put the rules into the router. Owner: RevOps. Common snag: poor
account matching from personal email domains or subsidiaries.[^operator]

The snag has known fixes. Anthropic converts personal emails to work emails so product signups can be
matched at company level, and combining enrichment providers tripled its match rate (vendor case
study).[^clay] Routing tools can skip records already owned by an active member of the pool.[^leandata]
In product-led companies, a qualified signal from an existing customer goes to customer success.[^pocus]

## How to verify the fix

The lead reassignment rate falls, and no customer-account leads sit in the new-business queue.

## What good looks like

- Every lead is matched to an account before routing, with handling for personal email domains and
  subsidiaries.[^operator]
- A written ownership rule sends a new team, a net-new opportunity or an unrelated product to the
  account executive, and expansion of the current agreement by the same team to the CSM. The router
  applies it.[^operator]
- No customer-account leads sit in the new-business or BDR queue.
- **By company type:** matters more as the customer base grows and in multi-product companies
  (inference).[^unsourced]

## Varies by segment

See the "By company type" line above.

[^operator]: Operator interview, 2026-12-10, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^pocus]: Pocus, "Definitive PQL guide, part 3", 2021-11-04 (vendor).
[^fw2021]: Forrester, "Forrester debuts next-generation B2B Revenue Waterfall", 2021-05-04.
[^clay]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", undated (vendor case study).
[^leandata]: LeanData, "Reassigning records owned by inactive users", undated (vendor documentation).
