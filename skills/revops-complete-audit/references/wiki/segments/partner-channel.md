---
type: Segment
title: "Partner and channel"
description: "Resellers, distributors, marketplaces or referral partners sell or influence the deal."
status: stable
tags: [segment, motion]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: rockwell-filing, resource: /sources/rockwell-10k-fy25.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: hubs, resource: /sources/hubs-10k-2025.md }
  - { id: openaient, resource: /sources/openai-next-phase-enterprise-2026.md }
  - { id: anthropic, resource: /sources/anthropic-series-g-2026.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: snow10k, resource: /sources/snowflake-10k-fy2026.md }
  - { id: estc, resource: /sources/elastic-10k-fy2026.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: now, resource: /sources/servicenow-10k-fy2025.md }
  - { id: aws, resource: /sources/aws-marketplace-private-offers-docs.md }
  - { id: macc, resource: /sources/microsoft-macc-marketplace.md }
  - { id: tackle, resource: /sources/tackle-state-cloud-gtm-2025.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: contrary, resource: /sources/contrary-clay-2025.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
---

# Partner and channel

## Definition

Working definition: Resellers, distributors, marketplaces or referral partners sell or influence the deal.[^unsourced]

## How practice differs

- **Partners can carry half the revenue:** HubSpot's Solutions Partners and partner-referred customers were about 25% of customers but about 49% of 2025 revenue.[^hubs]
- **Cloud marketplaces are a channel for committed spend:** Confluent says cloud providers help drive consumption as customers draw down their cloud commitments with Confluent, through direct sales or marketplaces.[^cflt] Microsoft counts 100% of eligible Azure marketplace purchases toward a customer's consumption commitment, but only when bought through the Azure portal on a linked subscription.[^macc] AWS private offers support custom pricing and terms, instalments, channel-partner offers and rate-card "express" offers.[^aws]
- **Marketplace sales have a cost:** Datadog warns that selling through cloud marketplaces could reduce direct customer relationships and margins.[^ddog10q]
- **Consultancies and integrators for large enterprises:** OpenAI works through alliances with McKinsey, BCG, Accenture and Capgemini, plus AWS, Databricks and Snowflake.[^openaient] Confluent names Accenture, Deloitte, EY, Infosys and TCS.[^cflt] ServiceNow sells through managed service providers and resellers as well as direct.[^now]
- **Partner efficiency and retention:** partner referrals were the most efficient channel (1.3x the average on win rate times deal size over cycle) in one vendor dataset, against 0.68x for paid.[^ebsta] Median gross retention was 90% for partner-sold and direct customers against 88% for marketplace and 87% for self-service, in a 2025 survey.[^highalpha]
- **Channel-heavy pipeline at high-growth companies:** sales- and channel-generated pipeline together was 60–80% of the total at high-growth companies in one investor survey; the survey does not split out the partner share.[^iconiq26]
- **How AI labs, data infrastructure and AI-native apps fit:**
  - **AI labs** sell where budgets already sit: Claude is available on AWS Bedrock, Google Vertex AI and Microsoft Foundry, and leads arrive from Bedrock and Vertex as well as the API.[^anthropic][^clayanth]
  - **Data infrastructure** uses all three clouds' marketplaces: Elastic Cloud is sold directly or through the AWS, Google Cloud and Azure marketplaces; Snowflake also sells through resellers and distributors.[^estc][^snow10k]
  - **AI-native apps** build practitioner partner networks: Clay had 100+ partner agencies and 40+ community clubs (practitioner write-up).[^contrary] a16z notes Salesforce reportedly spent over $52M to make $22M before its partner ecosystem formed.[^a16zsvc]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| HubSpot | Solutions Partner programme | Partners touch about 25% of customers and about 49% of revenue (2025) | [^hubs] |
| Confluent | Cloud-commit drawdown via marketplaces; global integrators | Net retention 114% at Dec 2025 | [^cflt] |
| OpenAI (AI lab) | Frontier Alliances with four consultancies plus cloud and data partners | Enterprise over 40% of revenue (Apr 2026) | [^openaient] |
| Anthropic (AI lab) | Listed on Bedrock, Vertex AI and Foundry | Eight of the Fortune 10 are customers (Feb 2026) | [^anthropic] |
| Elastic | Direct or via three cloud marketplaces | Net Expansion Rate about 112% (Apr 2026) | [^estc] |
| Clay (AI-native) | Partner agencies and community clubs | 100+ agencies, 40+ clubs (2025) | [^contrary] |
| Cloud marketplace sellers (vendor survey) | Selling via AWS, Azure and Google marketplaces | Expected marketplace share of revenue 20% rising to 32%; multi-cloud sellers 29% against 3% for single-cloud | [^tackle] |

## What good looks like

- **Ownership rules are written:** deal registration decides who owns a partner-sourced deal, so direct and partner sellers do not fight over it. This is common practice, but no source has been read on it.[^unsourced]
- **Partner share is measured:** partner-sourced and partner-influenced revenue are reported each period, as HubSpot discloses its partner share of revenue.[^hubs]
- **Marketplace deals are designed for commit drawdown:** deals bought through a cloud marketplace are checked to count toward the customer's commitment (for Azure, bought through the portal on a linked subscription).[^macc] Marketplace margin is tracked against direct, since Datadog warns marketplaces can reduce margins.[^ddog10q]
- **Benchmarks to check against:** median gross retention 90% for partner-sold customers in a 2025 survey.[^highalpha] Partner referral efficiency about 1.3x the channel average in one vendor dataset.[^ebsta] Marketplace sellers expect 20% of revenue to rise to 32%, in a vendor survey whose sample size is not stated.[^tackle]
- **By company type:** SMB platforms (HubSpot) rely on agency partners; data infrastructure (Confluent, Elastic) relies on cloud marketplaces and integrators; AI labs (OpenAI, Anthropic) rely on clouds and consultancies.[^hubs][^cflt][^estc][^openaient][^anthropic]

### Evidence gaps

- No primary source gives partner-sourced pipeline or win rates by partner tier for a named company.

### Public comparison: Rockwell’s distributor and direct coverage

Rockwell reports substantial sales through independent distributors alongside a direct motion for its larger systems and services.[^rockwell-filing]

**Check to apply.** Separate distributor orders, inventory, and end-customer sell-through. Where direct teams work distributor-sourced opportunities, preserve source and ownership separately. The filing does not provide a transferable sell-through rate.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^hubs]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^openaient]: OpenAI, "The next phase of enterprise AI", 2026-04-08.
[^anthropic]: Anthropic, "Anthropic raises $30 billion Series G", company announcement, 2026-02-12.
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", vendor case study, undated.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^snow10k]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^estc]: Elastic, 10-K for the year to 30 April 2026.
[^ddog10q]: Datadog, 10-Q for the quarter to 30 September 2026, filed 2026-11-04.
[^now]: ServiceNow, 10-K for fiscal 2025.
[^aws]: AWS, "Preparing a private offer for your AWS Marketplace product", documentation, undated.
[^macc]: Microsoft Learn, "Azure consumption commitment benefit", 2025-10-24.
[^tackle]: Tackle, "2025 State of cloud GTM report", vendor survey, 2025-10.
[^highalpha]: High Alpha, "2025 SaaS benchmarks report", survey, 2025.
[^ebsta]: Ebsta and Pavilion, "GTM benchmarks 2025", vendor dataset, 2025.
[^contrary]: Contrary Research, "Clay business breakdown", 2025-07-10.
[^iconiq26]: ICONIQ, "State of go-to-market 2026", undated.
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.

[^rockwell-filing]: Rockwell Automation FY2025 Form 10-K.
