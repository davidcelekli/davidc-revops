---
type: Template
title: "Deal desk intake form and SLA"
description: "The fields a rep fills in to request a deal desk review, the service levels by request type, and the escalation rules."
status: stable
tags: [template, deal-desk, sla]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: gitkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: sourcegraph, resource: /sources/sourcegraph-handbook-ops.md }
x-revops-relations:
  - { rel: implements, to: /areas/deal-desk.md }
  - { rel: implements, to: /connective/handoffs.md }
  - { rel: implements, to: /metrics/deal-desk-turnaround-time.md }
  - { rel: implements, to: /metrics/non-standard-deal-share.md }
  - { rel: implements, to: /failure-modes/side-terms-outside-deal-desk.md }
  - { rel: implements, to: /failure-modes/sla-breaches-not-tracked.md }
  - { rel: owned_by, to: /roles/deal-desk.md }
  - { rel: applies_to, to: /segments/mid-market.md }
  - { rel: applies_to, to: /segments/enterprise.md }
  - { rel: applies_to, to: /segments/complex-deal.md }
---

# Deal desk intake form and SLA

## Purpose

One form for every non-standard deal request, so the desk gets the full context once and can be held to a service level. The clock only means something if the request is complete; GitLab's targets assume a complete request.[^gitdd]

Use it with the [Discount approval matrix](discount-approval-matrix.md). The desk's scope is on [Deal desk](../areas/deal-desk.md); service levels between teams in general are on [Handoffs](../connective/handoffs.md).

## Template

### 1. Where requests go

- Requests are raised on the opportunity (a case, task or approval record linked to it), not in direct messages. GitLab requires a support case on the opportunity.[^gitdd]
- A shared queue, not a named person. Each request has an owner on the desk within the first response time.

### 2. Intake form

| Section | Field | Type | Required? |
|---|---|---|---|
| Deal | Opportunity link | lookup | yes |
| Deal | Opportunity type (new, expansion, renewal) | picklist | yes |
| Deal | Segment | picklist | yes |
| Deal | Amount (annual contract value) and total contract value | currency | yes |
| Deal | Target close date and why that date matters | date and text | yes |
| Request | Request type (see table 3) | multi-select | yes |
| Request | What is non-standard, in one sentence | text | yes |
| Request | Discount asked for, previous discount on this account | percent | if pricing |
| Request | What the company gets in return (term, volume, case study, prepayment) | text | if pricing |
| Request | Payment terms, billing frequency, term length, ramp schedule | picklists | if structure |
| Request | Clause and the customer's proposed wording | text and file | if legal |
| Request | Custom product or delivery description | text | if custom |
| Context | Competitor involved, and their price if known | text | no |
| Context | Customer's procurement or security steps still open | text | no |
| Files | Draft quote, customer redline, order form | file | as relevant |

GitLab's approval requests carry the reason for the discount, the previous discount and what the company gets in return.[^gitorder]

### 3. Service levels by request type (defaults to adapt)

| Request type | First response | Resolution target | Approver |
|---|---|---|---|
| Standard quote help | ___ business hours | same business day | deal desk |
| Discount within one band above the rep | ___ business hours | same business day | sales manager |
| Payment, billing or term changes | ___ business hours | 1 business day | finance |
| Legal clause or redline | ___ business hours | ___ business days | legal |
| Custom product or delivery | ___ business hours | ___ business days | product or engineering |
| Multi-desk (several of the above) | ___ business hours | slowest desk plus ___ | all, in parallel |

Published examples to calibrate against:

- GitLab aims to respond within 6 business hours and escalates unresolved requests at 24 hours. Its resolution targets run from 8 hours for a basic quote to 48 hours for complex requests.[^gitdd]
- GitLab picks up complex requests submitted after about 4pm local time the next business day, except at month and quarter end, when current-quarter requests take priority.[^gitdd]
- Sourcegraph's deal desk service level is one business day.[^sourcegraph]

### 4. Measures

| Measure | Definition | Target |
|---|---|---|
| Turnaround | request submitted to decision, business hours, median and 90th percentile | ___ |
| Breach rate | share of requests past target | ___ |
| Approval accuracy | share of submitted deals approved by finance without rejection | ___ |
| Returned incomplete | share of requests sent back for missing information | ___ |

As a published example, GitLab targets 95% of opportunities approved by finance without rejection, and reported 95.64% in one quarter. It missed its 6-hour resolution target in another quarter, averaging 8 hours 16 minutes over 12,278 cases.[^gitkpi]

## How to adapt

- **Early stage:** a short form in the CRM and one approver is enough. Keep the "what we get in return" field from day one.
- **Mid-market:** fewer request types; most are discounts and payment terms. Aim for same-day turnaround.
- **Enterprise:** add legal and security request types and allow longer targets for redlines.
- **Usage-based pricing:** add fields for commit size, overage rate, credit rollover and price of extra credits.
- **Several desks (pricing, legal, custom product):** one form, routed to each desk, and the deal moves only when all have approved.

## Pitfalls

- Starting the clock on incomplete requests, so the desk looks slow and reps blame it.
- Accepting requests in chat; nothing is recorded and side terms escape review.
- No end-of-quarter rule, so big current-quarter deals wait behind small next-quarter ones.
- Measuring speed only. Track accuracy too, or the desk approves fast and finance rejects later.

[^gitdd]: GitLab Handbook, Deal Desk.
[^gitkpi]: GitLab Handbook, deal desk and order management KPI results.
[^gitorder]: GitLab Handbook, sales order processing.
[^sourcegraph]: Sourcegraph Handbook, deal desk and forecasting.
