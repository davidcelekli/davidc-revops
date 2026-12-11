---
type: Failure Mode
title: "Redlines on every deal"
description: "Any buyer can redline the contract or send its own paper, whatever the deal size, so legal is a bottleneck and small deals carry enterprise contract cycles."
status: stable
tags: [procurement, legal, deal-desk]
x-revops-severity: medium
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitneg, resource: /sources/gitlab-customer-negotiations.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: cpaper, resource: /sources/common-paper-benchmark.md }
  - { id: wccterms, resource: /sources/worldcc-negotiated-terms-2024.md }
  - { id: wccmgmt, resource: /sources/worldcc-contract-mgmt-2025.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: atlassian, resource: /sources/atlassian-f1-2015.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/procurement-security-review.md }
  - { rel: occurs_in, to: /areas/deal-desk.md }
  - { rel: signalled_by, to: /metrics/contract-cycle-time.md }
  - { rel: fix_verified_by, to: /metrics/contract-cycle-time.md }
  - { rel: signalled_by, to: /metrics/close-date-push-rate.md }
---

# Redlines on every deal

## What happens

The company has no rule on who may change its contract. A buyer on a small deal sends tracked changes or its own template, and the rep forwards it to legal. Legal reviews every deal the same way, so queues build and a $15,000 deal waits like an enterprise one. Each deal ends on slightly different terms, so finance and delivery can't tell which terms apply to whom. This description is the wiki's reasoning.[^unsourced]

The cost shows up in two sourced ways. Value lost through weak contract management averages 8.6% in one association's work, from about 3% at the best to 15% or more at the worst.[^wccmgmt] And one public company reported a material weakness partly because terms agreed outside the standard contract didn't reach accounting before revenue was recognised.[^evolv]

## Signal

- Median [contract cycle time](../metrics/contract-cycle-time.md) for small deals is close to that of large deals. On standard templates, signing takes days, not weeks (vendor data).[^cpaper]
- Legal reviews small contracts too, deals carry many contract versions, and reps give "legal" as the reason for close-date pushes.[^unsourced]

## How to check

- Ask PSC-Q06 and PSC-Q08 on the [procurement, security and compliance review](../areas/procurement-security-review.md) page.
- Take last quarter's signed new-business contracts, count how many changed the standard terms or used the customer's paper, and split by deal size against the floor; compare contract cycle time by size band.

## Fix

- **Set size floors for changing terms.** Published examples: one product-led company considers redlines only above $20,000 a year and the customer's own paper usually only above about $200,000.[^phrules] A public company makes no changes to standard terms below $25,000 and considers customer paper only above $100,000;[^gitstages] its legal guidance expects minimal changes for a $30,000 opportunity and decides by size, strategic importance and future market.[^gitneg] At one company the maintainer worked at, mid-market deals could not redline at all; only enterprise deals above a higher floor could.[^operator]
- **Give small deals paper that needs no negotiation:** click-through terms, or an order form referring to published terms.[^atlassian][^operator]
- **Write a legal playbook** for the most negotiated terms (limitation of liability, then price and indemnification):[^wccterms] standard position, fallbacks the deal desk may accept, and what needs legal or an executive.[^unsourced]
- **Route deviations through the deal desk** with the same approval record as discounts, approved before the contract goes out, so finance sees every non-standard term.[^gitorder][^evolv] See [deal desk](../areas/deal-desk.md) and its [discount approval matrix](../templates/discount-approval-matrix.md).
- Owner: legal, with the sales leader and RevOps for the floors and routing.[^unsourced]
- Common snag: reps work around the floor by typing special terms into the order form, as the operator saw. Limit what free text can say and send any free-text term to review.[^unsourced]

## How to verify the fix

- Share of deals below the floor with changed terms falls towards zero, and contract cycle time for small deals falls.[^unsourced]

## What good looks like

- A written size floor for redlines and a higher one for the customer's own paper, checked by the deal desk.[^phrules][^gitstages]
- Deals below the floor sign standard paper: click-through or an order form that refers to published terms.[^atlassian][^operator]
- A playbook gives fallbacks for limitation of liability, indemnification and payment terms, and who may approve each.[^wccterms]
- Every signed deviation is visible to finance before signature.[^evolv]

## Varies by segment

- **SMB, product-led, transactional:** any redline is a warning sign; companies have sold on click-through terms with no sales team.[^atlassian]
- **Mid-market:** a standard master agreement and DPA on request, with no redlines or only playbook fallbacks.[^operator]
- **Enterprise:** redlines are normal above the floor; the aim is a short cycle and consistent terms, not none.[^gitneg]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^gitstages]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^gitneg]: GitLab Handbook, "Sales guide to collaborating with legal", modified 2026-11-19.
[^gitorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^cpaper]: Common Paper, "Contract benchmark", second edition, 2024 (vendor).
[^wccterms]: World Commerce & Contracting, "Most negotiated terms", 2024.
[^wccmgmt]: Guyer and Cummins, World Commerce & Contracting, contract management whitepaper, 2025-08.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed 2026-03.
[^atlassian]: Atlassian, F-1 registration statement, 2015.
