---
type: Metric
title: "Tickets per account by tier"
description: "Support tickets per account in each customer tier, read next to each tier's share of clients and revenue."
status: stable
tags: [customer-support, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.tickets_per_account_by_tier
x-revops-synonyms: []
x-revops-hint: "Tickets raised by accounts in the tier in the period / active accounts in the tier, including accounts with no tickets; leave out tickets with no account but report their share."
x-revops-spec: { kind: count, unit: count, aggregation: mean, window: period, cohort: active_at_date, grain: account, excludes: [items_without_account, spam_or_no_reply_tickets, duplicates], splits: [tier], direction: context }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: dixon, resource: /sources/dixon-freeman-toman-hbr-2010-effort.md }
  - { id: hackernoon, resource: /sources/hackernoon-health-score.md }
x-revops-relations:
  - { rel: measures, to: /areas/customer-support.md }
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "RevOps owns the ticket-to-account link where support has no ops team" }
---

# Tickets per account by tier

## Definition

The number of support tickets raised per account in a period, for each customer tier. It is read
next to each tier's share of all tickets, of clients and of revenue, to show whether support time
goes where the revenue is.[^operator]

## Formula

- Tickets per account: tickets raised by accounts in the tier during the period ÷ active accounts in the tier.
- Ticket share: tickets from the tier ÷ all tickets, compared with the tier's share of clients and of recurring revenue.[^operator]
- Optional: tickets per unit of revenue, so tiers of very different size can be compared.
- Window: monthly for the account view, as in one company's health score, and quarterly for the tier split.[^glhealth]
- Excluded: tickets with no account (report their share separately), spam and duplicates.

## When and how it is measured

From tickets joined to accounts in the CRM, with the tier taken from the account's plan or revenue
band. The monthly per-account count can feed the health score.[^glhealth] Track repeat contacts as
well as first contacts: in a large service study, 22% of repeat calls came from downstream issues
linked to the first problem even when it was resolved first time, and 57% of inbound callers had
tried the website first.[^dixon]

## Benchmarks

No published benchmark for the ticket split by tier was found; the first row is one operator's example.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One B2B software company | Enterprise tier about 20% of clients, 70% of revenue, 25% of tickets; lowest tier about 50% of clients, 55% of tickets | Operator interviews, 2026 | Operator[^operator] | operator |
| One public software company's health score | 1–5 tickets a month green, 5–15 yellow, more than 15 red | Undated handbook | GitLab[^glhealth] | company |
| One public software company (revenue concentration, not tickets) | About 590 customers with $100K+ ARR were about 72% of ARR | 2019 filing | Datadog S-1[^datadog] | filing |
| Service contacts, mixed B2B and B2C | 22% of repeat calls involved downstream issues; 57% of inbound calls came from customers who tried the website first | 2010, more than 75,000 customers | Dixon et al.[^dixon] | research |
| Simulated B2B accounts | Ticket count scored AUC 0.434 for predicting churn, pointing the wrong way | 2026, simulated | Hackernoon[^hackernoon] | practitioner |

## What good looks like

- Every ticket is linked to an account, and the share with no account is small and reported; the operator's companies tied every ticket to the account.[^operator]
- Ticket share and revenue share are reported side by side each quarter, and the lower tiers' ticket share falls as self-serve help and onboarding improve, as it did for the operator.[^operator]
- Per-account counts feed the health score with written thresholds, and the input's direction has been tested against churn.[^glhealth][^hackernoon]

## Pitfalls

- Per-account counts favour small accounts and per-revenue counts favour large ones; show both.[^unsourced]
- Zero tickets isn't always good: an account that has stopped using the product stops raising tickets.[^unsourced]
- First-contact counts miss the follow-up problems that come back as repeat contacts.[^dixon]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glhealth]: GitLab Handbook, "Customer health scoring", undated.
[^datadog]: Datadog, Form S-1, 2019.
[^dixon]: Dixon, Freeman and Toman, "Stop trying to delight your customers", Harvard Business Review, July-August 2010 (CEB sold the CES method).
[^hackernoon]: Hackernoon, "Your customer health score is probably astrology: here's how to test it", 2026-10-27.
