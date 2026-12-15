---
type: Case Study
title: "Operator case: a deal desk with a separate custom-product desk"
description: "How a B2B software company reviewed non-standard deals in two desks, and moved a deal only when every desk had approved it."
status: stable
tags: [case, operator, deal-desk, cpq]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: illustrates, to: /areas/deal-desk.md }
  - { rel: illustrates, to: /areas/cpq-quoting.md }
  - { rel: illustrates, to: /areas/closed-won-handoff.md }
  - { rel: illustrates, to: /failure-modes/custom-deal-without-feasibility-check.md }
  - { rel: illustrates, to: /failure-modes/unclear-discount-authority.md }
  - { rel: illustrates, to: /failure-modes/manual-provisioning-after-close.md }
  - { rel: illustrates, to: /metrics/deal-desk-turnaround-time.md }
---

# Operator case: a deal desk with a separate custom-product desk

This is an operator case. It is generalised from the maintainer's interviews, and names, products and figures that could identify a company are left out. It rests on operator evidence only.[^operator]

## Situation

A B2B software company sold to mid-market and enterprise buyers. Many deals were standard. Some were not: they carried larger discounts, unusual payment or billing terms, or a product built to order.[^operator]

A custom product could mean a custom slice of the data, a custom bundle of fields, a custom delivery frequency or a custom delivery method.[^operator]

The notes tie the custom-product desk to this company. The general deal desk and approval bands are described as the operator's practice, and the rule that a deal needs approval from every desk it was sent to joins the two.[^operator]

## What was wrong

The notes record no measured prior problem at this company. They record two things the design responded to:

- **No shared definition of non-standard.** The operator defined a deal as non-standard when it crossed at least one approval threshold, carried custom terms, or combined product mix, payment terms and billing terms outside the standards finance and RevOps had approved.[^operator]
- **Manual work after close.** In the operator's experience across companies, most quoting was manual (documents, spreadsheets or a separate tool), and after closed-won a technical team re-entered delivery parameters by hand for provisioning.[^operator]

The wiki's reading is that custom products also carry a feasibility risk; see [Custom deal without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md).

## What changed

- **Approval bands:** reps could approve discounts up to a threshold, sales managers up to a higher one, and the sales VP had the final say. Bands and approvers differed between mid-market and enterprise.[^operator]
- **A deal desk in a team chat channel**, staffed by sales managers and RevOps. Whoever was free first picked up a request.[^operator]
  - Mid-market: the desk reviewed discounts, custom terms, deal parameters and combinations outside the standard.[^operator]
  - Enterprise: the same review, plus legal redlines, which were allowed only above a higher deal-size floor.[^operator]
- **A separate custom-product desk**, also a chat channel. Engineering reviewed whether the product and its delivery were feasible.[^operator]
- **One rule joined the desks:** a deal moved forward only once every desk it had been submitted to had approved it.[^operator]
- **Standard deal structures:** payment terms of net 30, 60 or 90; billing annual upfront, quarterly or monthly; ramped multi-year deals; automatic renewal with a percentage uplift.[^operator]

## Results

- Turnaround was usually the same business day.[^operator]
- The desk was measured on the speed and accuracy of its reviews.[^operator]
- No other measured result was recorded in the notes.

## Lessons

- One rule joined the desks: every desk a deal was sent to had to approve it before it moved.[^operator] Keeping feasibility review apart from commercial review, but tied by that rule, is the reusable idea.
- Scope differed by segment: redlines only for enterprise deals above a floor.[^operator] The wiki's reading is that this keeps legal effort on the deals that justify it; see [Redlines on every deal](../failure-modes/redlines-on-every-deal.md).
- The desk was measured on speed and accuracy.[^operator] Track [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md) and the accuracy of approved deals together.
- To reuse this set-up, start from the [Discount approval matrix](../templates/discount-approval-matrix.md) and the [Deal desk intake form and SLA](../templates/deal-desk-intake-form.md).

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Automated quoting for contracts with different entitlements by term

**Situation.** A data vendor’s reps and customer success team priced packages in spreadsheets, assembled order forms and re-entered signed information into CRM. Provisioning and Finance performed separate checks.[^operator]

**Operating change.** The operator encoded pricing logic and templates in CPQ. Commercial exceptions routed to Deal Desk and nonstandard entitlements to a technical product approver. The same approved configuration drove the order form and appendix, CRM, downstream provisioning and Finance’s checks. Delivery corrections went to Implementation, with RevOps accountable for other record exceptions.[^operator]

**Observed result.** The operator estimated reduced manual work through interviews before and after rollout. No time-study result is asserted here.[^operator]

**Check to apply.** Test a multi-year agreement that changes both commercial terms and custom entitlements across periods. Verify each generated appendix against the approved configuration and check CRM and delivery at the same line and period grain.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
