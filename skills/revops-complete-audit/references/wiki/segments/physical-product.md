---
type: Segment
title: "Physical product"
description: "The company sells hardware or goods, alone or bundled with software, with shipping, stock and returns."
status: stable
tags: [segment, offering]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: rockwell, resource: /sources/rockwell-10k-fy25.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: ifrs15, resource: /sources/ifrs15-standard-page.md }
  - { id: asc606, resource: /sources/deloitte-asc606-2025.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: gitdesk, resource: /sources/gitlab-deal-desk.md }
---

# Physical product

## Definition

Working definition: The company sells hardware or goods, alone or bundled with software, with shipping, stock and returns.[^unsourced]

## How practice differs

- **Revenue follows transfer, not signature:** revenue is recognised as each promised good or service transfers to the customer, at a point in time or over time.[^ifrs15] A signed order is not yet revenue.
- **Bundles are split:** a device sold with software or installation holds several performance obligations, and the price is allocated across them.[^asc606][^ifrs15]
- **Side terms are a real risk:** one hardware company reported a material weakness after recognising revenue without considering extra-contractual terms in sales agreements, with poor information flow from sales to finance.[^evolv]
- **Channel mix can vary by offer:** Rockwell Automation transacts most sales through independent distributors and sells large systems and services primarily through its direct team. A distributor may still originate a deal the direct team executes.[^rockwell]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Rockwell Automation | Industrial products, systems and services | About 65% of sales transacted through distributors, about 20% of sales to the top two combined (FY2025 filing) | [^rockwell] |
| Evolv Technologies | Hardware; fixed side-term weakness with a deal desk | No figure; material weakness disclosed (fiscal 2025) | [^evolv] |

## What good looks like

- **Reconcile channel inventory:** compare sell-in units, distributor inventory and sell-through units by SKU and territory. Track returns and rebates separately and report the share of partner sales with end-customer data. This distinction helps interpret the concentration measures shown by Rockwell.[^rockwell]
- **Lines match obligations:** each device, software licence and service is its own line, priced by stand-alone selling price.[^ifrs15]
- **Terms reach finance before signing:** a deal desk policy ensures all financially significant terms reach accounting and finance before signature, as in Evolv's fix.[^evolv]
- **No side letters:** sellers certify their deals and contracts are attested, so no term lives outside the contract.[^evolv]
- **Non-standard terms are approved:** payment terms other than the standard need approval under a written matrix, as at GitLab.[^gitdesk]
- **By company type:** compared with subscription software, revenue for goods can be recognised at a point in time on transfer rather than over a term.[^ifrs15]

### Evidence gaps

- Comparative stage, quota and forecast-accuracy ranges for physical products are still open. Rockwell's channel proportions describe its own mix.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^ifrs15]: IFRS Foundation, "IFRS 15 Revenue from Contracts with Customers", standard page, 2014-05.
[^asc606]: Deloitte, "Revenue recognition, the five steps", 2025-11-24.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed 2026-03.
[^gitdesk]: GitLab Handbook, "Deal Desk", read 2026-12-11.
[^rockwell]: Rockwell Automation Form 10-K for FY2025.
