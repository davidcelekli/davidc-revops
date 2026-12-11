---
type: Case Study
title: "Operator case: prepaid credits, burn-down and early renewal"
description: "How a B2B software company quoted prepaid usage credits, watched burn-down to time early renewals, and credited sellers only for new money."
status: stable
tags: [case, operator, usage-based, renewals, compensation]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: illustrates, to: /areas/renewals-expansion.md }
  - { rel: illustrates, to: /areas/cpq-quoting.md }
  - { rel: illustrates, to: /connective/gtm-planning-quotas.md }
  - { rel: illustrates, to: /failure-modes/unclear-expansion-ownership.md }
  - { rel: illustrates, to: /failure-modes/usage-forecast-as-bookings.md }
  - { rel: illustrates, to: /failure-modes/self-serve-and-sales-split.md }
  - { rel: illustrates, to: /metrics/commitment-burn-rate.md }
  - { rel: illustrates, to: /metrics/net-revenue-retention.md }
---

# Operator case: prepaid credits, burn-down and early renewal

This is an operator case. It is generalised from the maintainer's interviews, and figures that could identify the company are left out or rounded. It rests on operator evidence only.[^operator]

## Situation

A B2B software company sold usage credits. Small customers used a self-serve plan with a usage cap. Larger customers bought a yearly block of prepaid credits, or committed a yearly dollar amount and drew it down across products and credits.[^operator]

Above the self-serve cap, a customer had to talk to sales, and sales-assisted deals had a minimum size.[^operator]

## What was wrong

The notes record no prior problem at this company; they describe the design. The wiki's reading is that it settles three questions every usage business faces: who gets credit for growth a customer can make on its own, when to start a renewal when consumption sets the pace, and whether quota counts committed or consumed revenue. See [Unclear expansion ownership](../failure-modes/unclear-expansion-ownership.md) and [Usage forecast treated as bookings](../failure-modes/usage-forecast-as-bookings.md).

## What changed

- **Quoting:** prepaid credits were priced as credits per year × list price × (1 − discount). Overage cost 40–50% more per unit than committed credits, so buying a bigger commitment was cheaper than paying overage.[^operator]
- **Ownership:** account executives owned net-new business. CSMs owned upsell, expansion and renewal. An enterprise-size account on a small self-serve plan was still owned in the CRM by the enterprise rep.[^operator]
- **Quota on commitment:** quotas for AEs and CSMs were set on committed revenue, not consumed revenue.[^operator]
- **Crediting rules:**
  - Net-new and upsell: commission on the full amount.[^operator]
  - Renewal with more spend or more products: the CSM was paid on the increase only.[^operator]
  - Automatic renewal, including a contracted step-up already built into the contract: no credit for anyone.[^operator]
  - Early renewal: paid on the increase, with a SPIFF or extra commission compared with a regular renewal.[^operator]
  - An account couldn't grow past the self-serve cap on its own, so the rep who sold the step-up got the credit.[^operator]
- **Signals:** self-serve revenue was tracked separately by the product team. Usage trending up, fundraising news or other signs of need were passed to the owning rep.[^operator]

## Results

- In the operator's experience, more consumption, more overage and faster burn-down of credits made an early renewal with a higher credit limit or a bigger commitment more likely.[^operator]
- Because CSMs were paid only on new money, they still drove usage: usage growth was what led to the next commitment.[^operator]
- No measured before-and-after figure was recorded in the notes.

## Lessons

- Burn-down was the signal: faster consumption and overage made an early renewal with a bigger commitment more likely.[^operator] The wiki's reading is to watch [Commitment burn rate](../metrics/commitment-burn-rate.md) and start renewal work when it moves, not only on a fixed date.
- Overage cost more per unit than committed credits.[^operator] That makes a bigger commitment the customer's cheaper option.
- Credit went only to new money: nothing for automatic renewals or built-in step-ups.[^operator]
- The lanes were written down: who owns net-new, who owns growth, and who owns a large account on a small plan.[^operator]
- Templates to reuse: [Sales comp plan one-pager](../templates/sales-comp-plan-one-pager.md) and [Renewal playbook and churn reason codes](../templates/renewal-playbook-and-churn-codes.md).

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
