---
type: Segment
title: "Horizontal SaaS"
description: "Market focus axis: software that serves one job or function across many industries, sold to a broad market rather than one vertical."
status: stable
tags: [segment, market-focus]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hubs, resource: /sources/hubs-10k-2025.md }
  - { id: team, resource: /sources/atlassian-10k-fy2026.md }
  - { id: ddog, resource: /sources/datadog-10q-q3-2026.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: glean, resource: /sources/techcrunch-glean-300m-2026.md }
  - { id: now, resource: /sources/servicenow-10k-fy2025.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: ramanujam, resource: /sources/lenny-ramanujam-ai-pricing-2025.md }
  - { id: grr26, resource: /sources/saascfo-grr-benchmark-2026.md }
---

# Horizontal SaaS

## Definition

Working definition: the company sells software for one job or function, such as marketing, collaboration, monitoring or search, to buyers in many industries. It is one of two values on the market-focus axis, with [Vertical SaaS](vertical-saas.md).[^unsourced]

## How practice differs

- **ICP:** scaled horizontal companies report customers above a spend line, not by industry.[^team][^ddog][^figma]
- **Reach:** a broad market is reached through self-serve, freemium or word of mouth, then partners and a sales team for large accounts.[^team][^hubs] Atlassian's flywheel relies on word of mouth and low-touch demand generation, and its 10-K says this keeps acquisition cost lower.[^team] Field sales, solution sales and channel partners then expand large enterprises.[^team] HubSpot uses freemium plus Solutions Partners.[^hubs]
- **Partners:** partners can carry much of the revenue.[^hubs] HubSpot's Solutions Partners and partner-referred customers were about 25% of customers and about 49% of 2025 revenue.[^hubs]
- **Pricing:** seats plus AI credits or usage is the most common AI pricing model, in one pricing consultant's estimate (see [Hybrid pricing](hybrid-pricing.md)).[^ramanujam] Glean charges a monthly fee per active user plus usage fees for model consumption.[^glean]
- **Cycle and retention:** horizontal SaaS sales cycles went from 19 to 20 to 23 weeks across three periods in one investor survey.[^iconiq25] Retention differs only slightly from vertical products in a survey of over 1,000 private companies.[^saascap] A 2026 benchmark, read through a secondary write-up, found vertical SaaS retained better than horizontal.[^grr26]
- **How AI-native apps fit:** horizontal AI apps such as Glean sell across industries with seat-plus-usage pricing.[^glean] TechCrunch notes that their "ARR" is closer to a run-rate because of the usage part.[^glean]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| HubSpot (marketing and CRM) | Freemium, then paid Hubs; Solutions Partner channel | 288,706 customers; $11,414 average subscription revenue per customer; net retention 103.5% (2025) | [^hubs] |
| Atlassian (collaboration) | Low-touch flywheel plus enterprise field sales | 57,334 customers above $10k Cloud ARR (Jun 2026); no customer over 5% of revenue | [^team] |
| Datadog (observability) | Land-and-expand across many products | 86% of customers use 2+ products, 41% use 6+ (Sep 2026) | [^ddog] |
| Figma (design) | Product virality, self-serve plus direct sales | Net dollar retention 136% (2025); 1,405 customers above $100k ARR | [^figma] |
| ServiceNow (IT and workflow) | Direct sales plus managed service providers and resellers | Renewal rate 98% in each of 2023–2025; 603 customers above $5M ACV | [^now] |
| Glean (enterprise AI search) | Seat fee per active user plus usage fees | $300M ARR, 15 months after $100M (May 2026) | [^glean] |

## What good looks like

- **ICP:** the ICP is written by size, use case and spend, and the company reports customers above a spend line each quarter, as Atlassian ($10k Cloud ARR) and Figma ($10k and $100k ARR) do.[^team][^figma]
- **Channel mix:** partner-sourced and partner-influenced revenue is tracked as its own line; at HubSpot it is about half of revenue.[^hubs]
- **Expansion:** multi-product use is tracked as a leading indicator; Datadog reports the share of customers on 2, 4 and 6+ products.[^ddog]
- **Retention by buyer:** an SMB-heavy horizontal product near 103–104% net retention is in line with HubSpot (103.5% in 2025).[^hubs] An enterprise system of work can hold a 98% renewal rate, as ServiceNow did for three years.[^now]
- **By company type:** freemium SMB (HubSpot) leans on partners; PLG-to-enterprise (Atlassian, Figma) leans on spend tiers and a sales overlay; enterprise-led (ServiceNow) leans on renewal rate and large-ACV counts.[^hubs][^team][^figma][^now]

### Evidence gaps

- No source compares win rates or CAC between horizontal and vertical SaaS.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^hubs]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^team]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^ddog]: Datadog, 10-Q for the quarter to 30 September 2026, filed 2026-11-04.
[^figma]: Figma, 10-K for 2025, filed 2026-02-18.
[^glean]: TechCrunch, "Glean's top line crosses $300M as AI budget-cutting becomes its major selling point", 2026-05-28.
[^now]: ServiceNow, 10-K for fiscal 2025.
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", survey, 2025-09.
[^iconiq25]: SaaStr, "GTM in the age of AI: top 10 learnings from ICONIQ's 2025 B2B SaaS report" (secondary write-up of an investor survey), undated.
[^ramanujam]: Lenny's Podcast, "Pricing your AI product" with Madhavan Ramanujam, 2025-07-27 (his estimate).
[^grr26]: The SaaS CFO, "The new GRR median is 84%", 2026-06-30 (secondary read of the Benchmarkit 2026 report).
