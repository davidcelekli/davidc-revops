---
type: Template
title: "Closed-won handoff package"
description: "The fields and documents that travel from sales to onboarding and customer success, and to billing and finance, when a deal closes."
status: stable
tags: [template, handoff, closed-won]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: gitpre, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: murphy, resource: /sources/murphy-handoff-2026.md }
  - { id: gitonb, resource: /sources/gitlab-csm-onboarding.md }
  - { id: deloitte, resource: /sources/deloitte-asc606-2025.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: phcontracts, resource: /sources/posthog-managing-contracts.md }
x-revops-relations:
  - { rel: implements, to: /areas/closed-won-handoff.md }
  - { rel: implements, to: /connective/handoffs.md }
  - { rel: implements, to: /areas/onboarding-implementation.md }
  - { rel: implements, to: /failure-modes/context-lost-at-cs-handoff.md }
  - { rel: implements, to: /failure-modes/manual-provisioning-after-close.md }
  - { rel: implements, to: /failure-modes/booked-deal-differs-from-contract.md }
  - { rel: implements, to: /failure-modes/onboarding-without-success-criteria.md }
  - { rel: implements, to: /metrics/won-without-provisioning.md }
  - { rel: implements, to: /metrics/time-to-provision.md }
  - { rel: implements, to: /metrics/booking-accuracy.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "RevOps or sales operations owns the package; deal desk or finance checks the commercial half" }
---

# Closed-won handoff package

## Purpose

When a deal closes, three teams need the same facts: onboarding or customer success needs the customer's goals, finance and billing need the contract terms, and provisioning needs what to switch on. This package lists what must travel, who fills it in, and when. It puts [Closed-won handoff](../areas/closed-won-handoff.md) and the service levels on [Handoffs](../connective/handoffs.md) into practice.

The customer should arrive knowing what was promised and what the first 30 days look like, with the deal's context carried into onboarding.[^murphy]

## Template

### Part A: commercial record (sales to finance, billing and provisioning)

Filled from the signed order. Checked by deal desk or finance before the deal counts as booked.

| Field | Source of truth | Owner | Check |
|---|---|---|---|
| Legal entity and billing account | signed order form | rep | matches account record and parent hierarchy |
| Signed order form and master agreement (attached) | e-signature tool | rep | signature dates present |
| Products, quantities, list and net price per line | primary quote | rep | quote lines equal order lines |
| Contract start and end dates | order form | rep | start date not before signature |
| Term length and ramp schedule | order form | rep | ramp periods sum to term |
| Billing frequency and payment terms | order form | rep | match approved deal desk terms |
| Usage commitment, credits, overage rate, rollover rule | order form | rep | consistent with the price book |
| Renewal terms: auto-renew, uplift, notice period | order form | rep | copied to the renewal record |
| Approved non-standard terms and approval links | deal desk record | deal desk | every deviation has an approval |
| Performance obligations and anything delivered later | order form | finance | see the revenue note below |
| Billing contact and invoicing instructions (PO number, portal) | buyer | rep | complete before first invoice |
| Provisioning parameters (tenant, region, limits, features) | quote and order | rep, then provisioning owner | provisioned before start date |

Revenue note: finance needs enough to run the five steps of revenue recognition: the contract, its performance obligations, the price, the allocation of that price, and when each obligation is met.[^deloitte] Flag anything that changes those steps, such as free months, future deliverables or custom work.

Usage note: write the credit rules down exactly. For example, one public handbook grants multi-year credit for the full term only when it is paid fully upfront, otherwise 12 months at a time.[^phcontracts]

### Part B: customer context (sales to onboarding and customer success)

| Field | Example of a good answer | Owner |
|---|---|---|
| Why they bought: the problem and trigger event | "Manual reconciliation takes four people two weeks a month" | rep |
| Success criteria, measurable | "Close in five days by end of next quarter" | rep, confirmed by buyer |
| Use cases in scope, and out of scope | listed | rep and sales engineer |
| Stakeholders: economic buyer, champion, admins, users | names, roles, contact details | rep |
| What was promised: timelines, features, services | written list | rep |
| Technical environment and integrations needed | systems, data sources, constraints | sales engineer |
| Risks: competitor still in play, budget, unhappy stakeholder, open security items | listed | rep |
| Services scope and open support issues | from the order and the trial | rep |
| Commercial levers for later: expansion paths, renewal date | listed | rep |

A public example: GitLab's handoff covers the customer's objectives and how success will be measured, the stakeholders, risks, services scope and open support issues.[^gitpre]

### Part C: the sequence

| Step | When | Who | Output |
|---|---|---|---|
| CSM introduced to the deal | before close, during evaluation or proposal | rep | CSM on the opportunity team |
| Part A and Part B complete | at closed won (a validation rule can block close without them) | rep | package attached |
| Commercial check | within ___ business days of close | deal desk or finance | booked, or returned to rep |
| Internal handoff call | within ___ business days | rep, CSM, onboarding | questions answered, owner set |
| Customer introduction call | within ___ business days | rep, CSM, customer | CSM formally introduced |
| Kickoff | within ___ days of start date | CSM or onboarding | current metrics, success plan, check-in cadence |
| Provisioning complete | before the start date | provisioning owner | customer can log in |

GitLab introduces the CSM while the deal is still in technical evaluation or proposal.[^gitpre] Its published onboarding targets are first engagement within 14 days of the start date, first value within 30 days, and onboarding complete within 45 days.[^gitonb]

In the maintainer's experience, the rep prepared a package (goals, technical needs, use case, measures of success), held an internal call with the CSM, then a three-way call where the CSM was introduced; the CSM's kickoff covered current metrics, what success means and a check-in cadence.[^operator] This is operator experience, not a benchmark.

## How to adapt

- **Self-serve or low-touch:** Part B shrinks to a few fields captured in the product at signup, and Part C to an automated welcome. Part A still applies to any sales-assisted order.
- **Enterprise and complex deals:** add a mutual success plan, a named implementation lead and a services statement of work. Hold the internal call for every deal.
- **Usage-based pricing:** add the expected ramp of consumption so customer success can spot a slow start early.
- **Physical product or services-heavy:** add delivery address, delivery schedule and resource plan to Part A.
- **Automate Part A:** where the CRM, quoting and billing tools are connected, sync Part A downstream rather than retyping it. Manual data transfer between quote and contract and handoffs bridged by hand are named causes of revenue leakage.[^mgi]

## Pitfalls

- Free-text "notes for CS" instead of fields. Nobody can report on missing success criteria.
- The deal is closed won before the commercial check, so bookings differ from the contract.
- Provisioning waits for someone to read an email. Track [won deals without provisioning](../metrics/won-without-provisioning.md).
- The CSM meets the customer for the first time at kickoff and asks questions the customer already answered. Signals of a failed handoff include customers repeating themselves and slow adoption.[^murphy]
- Promises made in the sales cycle are not written down, so they surface as escalations months later.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^gitpre]: GitLab Handbook, transitioning accounts from pre-sales to post-sales.
[^murphy]: Lincoln Murphy, the handoff is where CS goes to die, 2026.
[^gitonb]: GitLab Handbook, CSM onboarding.
[^deloitte]: Deloitte, revenue recognition: the five steps, 2025.
[^mgi]: MGI Research, revenue leakage, 2025.
[^phcontracts]: PostHog Handbook, managing contracts.
