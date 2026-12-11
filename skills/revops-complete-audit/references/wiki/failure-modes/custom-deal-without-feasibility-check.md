---
type: Failure Mode
title: "Custom deal sold without a feasibility check"
description: "A custom product, delivery or roadmap commitment is quoted and signed before engineering or delivery confirms it can be built and supported."
status: stable
tags: [deal-desk, custom-product, delivery]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: deloitte, resource: /sources/deloitte-asc606-2025.md }
  - { id: worldcc, resource: /sources/worldcc-negotiated-terms-2024.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/deal-desk.md }
  - { rel: occurs_in, to: /areas/onboarding-implementation.md }
  - { rel: signalled_by, to: /metrics/non-standard-deal-share.md, note: "custom deals as a share, and the share signed with every desk's approval" }
  - { rel: fix_verified_by, to: /metrics/non-standard-deal-share.md }
  - { rel: fix_verified_by, to: /metrics/deal-desk-turnaround-time.md, note: "the feasibility step must not become the bottleneck" }
  - { rel: causes, to: /failure-modes/side-terms-outside-deal-desk.md, note: "promises made to save a custom deal often stay off the record" }
---

# Custom deal sold without a feasibility check

## What happens

A buyer asks for something the price book doesn't contain. At a software company, that might be a custom scope, a custom configuration, a different delivery schedule or a different delivery method.[^operator] In software it is often a feature that is "on the roadmap".[^gitdd] The rep quotes it, the customer signs, and only then does engineering learn it can't be built, delivered on time or supported at that price. The operator's fix, a feasibility desk every custom deal must pass, exists to stop exactly this.[^operator]

The results:

- Delivery is late or never happens. YC's Koomen describes six-figure deals where customers hadn't used the product by renewal because implementation was left to them.[^koomen]
- Scope and delivery are among the most disputed contract terms, after price, in one contracting survey.[^worldcc]
- A promised future feature is a promise in the contract. Revenue recognition starts from the promises in the contract, so an undelivered promise may change when revenue can be recognised. Confirm with your accountants.[^deloitte][^unsourced]

## Signal

- Custom requests are approved by sales or the deal desk alone, with no engineering or delivery sign-off.[^operator]
- Contracts mention features or delivery dates the product team has not committed to.[^gitdd]
- Onboarding escalations name "what sales promised".[^unsourced]

## How to check

- Ask DDK-Q09 and DDK-Q10 on [Deal desk](../areas/deal-desk.md).
- List custom or roadmap-dependent deals signed in the last year. For each, check for a dated feasibility sign-off before signature, the operator's all-desks-approve rule,[^operator] and for executive approval of any roadmap dependency.[^gitdd] Compare promised and actual delivery dates.[^unsourced]

## Fix

- **A separate desk for custom requests.** One operator ran custom product requests through their own desk, apart from the commercial deal desk. Engineering reviewed whether the product and its delivery were feasible. A deal moved forward only when every desk it went to had approved it.[^operator]
- **Roadmap promises need senior approval.** At one company, a deal that depends on a future product or feature release needs several stakeholders' approval, including executives, before legal drafts any contract language.[^gitdd]
- **Technical validation by the buyer, too.** For technical products, a technical win means the buyer's technical people confirm the solution fits and is feasible.[^gitwin]
- **Price the custom work and services.** Scope and price the work needed to deliver, even if services are sold at cost, as a16z argues for complex AI products.[^a16zsvc]
- **Owner:** engineering owns the feasibility decision; the custom-product desk owns the gate.[^operator]
- **Common snag:** engineering review becomes slow, so reps route around it. Give it a service level in the [intake form and SLA](../templates/deal-desk-intake-form.md) and track it.[^unsourced]

## How to verify the fix

- Every custom or roadmap-dependent deal signed has a dated feasibility approval before signature.[^unsourced]
- Promised and actual delivery dates for custom deals converge.[^unsourced]

## What good looks like

- Custom requests have their own intake, separate from discount approvals, with engineering or delivery as an approver.[^operator]
- No custom or roadmap-dependent deal goes forward until every desk it was sent to has approved it.[^operator]
- Roadmap-dependent deals carry executive approval before contract language is drafted.[^gitdd]
- **By company type:** data and API products get custom requests about data scope and delivery;[^operator] software platforms about features.[^gitdd]

## Varies by segment

- **Data products:** custom data slices, field bundles and delivery methods are routine, so a standing custom-product desk pays off.[^operator]
- **Enterprise and complex deals:** roadmap requests need executive approval before contract language.[^gitdd]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitdd]: GitLab Handbook, "Deal desk", modified 2026-10-12.
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^deloitte]: Deloitte, "Revenue recognition: the five steps" (ASC 606 summary), 2025-11-24.
[^worldcc]: World Commerce & Contracting, "Most negotiated terms", 2024.
[^koomen]: Koomen, "Enterprise sales for founders", YC Library, 2024-07-08.
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
