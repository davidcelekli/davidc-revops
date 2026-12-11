---
type: Segment
title: "Seat subscription"
description: "Recurring fees priced per user or seat over a contract term."
status: stable
tags: [segment, model]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: gitrenew, resource: /sources/gitlab-commercial-enablement.md }
  - { id: kcov, resource: /sources/kellblog-coverage-not-inverse-win-rate.md }
  - { id: trg57, resource: /sources/fasb-trg-57-commissions-2016.md }
  - { id: hubs, resource: /sources/hubs-10k-2025.md }
  - { id: hubscall, resource: /sources/hubspot-q3-2025-earnings-call.md }
  - { id: team, resource: /sources/atlassian-10k-fy2026.md }
  - { id: teamprice, resource: /sources/atlassian-fy26-cloud-pricing-notice.md }
  - { id: sfprice, resource: /sources/salesforce-pricing-update-2025.md }
  - { id: zoom, resource: /sources/zm-10k-fy2026.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: openai, resource: /sources/openai-1m-businesses-2025.md }
  - { id: anthropic, resource: /sources/anthropic-series-g-2026.md }
  - { id: aleph, resource: /sources/aleph-benchmarkit-2026.md }
  - { id: bain, resource: /sources/bain-ai-pricing-reality-check-2026.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: frsh, resource: /sources/frsh-10k-2025.md }
  - { id: hsrules, resource: /sources/hubspot-pipeline-rules.md }
  - { id: czrenew, resource: /sources/churnzero-renewal-forecast.md }
---

# Seat subscription

## Definition

Working definition: Recurring fees priced per user or seat over a contract term.[^unsourced]

## How practice differs

- **Growth comes from seats and price:** Atlassian's fiscal 2026 subscription revenue rose 27%, which it attributes mainly to paid seat expansion at existing customers and price increases.[^team] Expansion can be touchless: HubSpot customers buy extra seats and products in the product.[^hubs]
- **Price increases are a planned lever:** Atlassian raised cloud prices from 5% to 10% by edition from October 2025, with eight weeks' notice, phased in at renewal and built into guidance.[^teamprice] Salesforce raised Enterprise and Unlimited list prices an average of 6% from August 2025, leaving lower editions unchanged.[^sfprice]
- **Seats are getting a meter:** seat vendors are adding AI credits or usage on top (see [Hybrid pricing](hybrid-pricing.md)).[^figma] Figma added AI credits to all seats in 2025 and planned to enforce limits from March 2026.[^figma] About one in five AI-native companies still rely mostly on per-seat pricing, in one research review.[^bain]
- **Seat-based retention runs lower than usage-based:** median net retention was 98% for seat-based against 108% for usage-based companies, in a vendor summary of a 2026 survey.[^aleph] Zoom's enterprise net dollar expansion fell below 100% (98% in fiscal 2026).[^zoom]
- **Contract length matters:** multi-year contracts had median net retention of 103% and gross retention of 94%, against 101% and 90% for annual contracts, in a 2025 survey.[^saascap]
- **How AI labs fit:** AI labs sell seats as well as usage.[^openai][^anthropic] OpenAI had over 7 million ChatGPT for Work seats, up 40% in two months, and ChatGPT Enterprise seats grew 9x in a year (Nov 2025).[^openai] Anthropic's Claude Code business subscriptions quadrupled in early 2026.[^anthropic]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| HubSpot | Tiered seats, freemium entry | Net retention 103.5% (2025); average subscription revenue $11,414 per customer | [^hubs] |
| HubSpot (CFO) | Same | Customer dollar retention in the high 80s (Q3 2025 call) | [^hubscall] |
| Atlassian | Seats plus planned price rises | Subscription revenue +27% in fiscal 2026, mainly seats and price | [^team] |
| Salesforce | Edition list prices | Average +6% on Enterprise and Unlimited from Aug 2025 | [^sfprice] |
| Zoom | Enterprise seats plus self-serve | Enterprise net dollar expansion 98% (fiscal 2026) | [^zoom] |
| Freshworks | Subscription software | Net dollar retention 108% at Dec 2025, gain attributed mainly to lower churn | [^frsh] |
| OpenAI (AI lab) | ChatGPT for Work seats | Over 7 million seats (Nov 2025) | [^openai] |

## What good looks like

- **Pipeline:** seats and term are required before a deal can enter late stages, which CRM stage rules can enforce.[^hsrules] Coverage uses fixed-point conversion by opportunity type.[^kcov]
- **Renewals:** renewals are worked on seats and tier, starting well before term end.[^gitrenew]
- **Quotas:** quotas are on annual recurring revenue. Quota-to-OTE is about 4.6 for AEs across B2B in one survey.[^bridgeae]
- **Pay:** the renewal commission rate is set knowing it affects how commissions are accounted for.[^trg57]
- **Forecasting:** renewals, seat upsell, downsell and churn are forecast separately, with a gross retention forecast so seat growth cannot hide churn.[^czrenew]
- **Pricing:** list-price increases are planned, announced weeks ahead and phased in at renewal, as Atlassian did (eight weeks' notice).[^teamprice]
- **Benchmarks to check against:** median net retention 101% and gross retention 91% across 1,000+ private B2B SaaS companies; 94% gross retention on multi-year contracts.[^saascap] Public seat companies report about 103–108% (HubSpot, Freshworks).[^hubs][^frsh]
- **By company type:** compared with [usage-based](usage-based.md) pricing, median net retention runs lower (98% against 108% in one vendor summary).[^aleph] SMB-heavy seat vendors (HubSpot) watch net retention near 100–104%; collaboration tools (Atlassian) grow mainly from seats and price at existing customers; AI labs (OpenAI) sell seats alongside API usage.[^hubs][^team][^openai]

### Evidence gaps

- No source compares win rates for seat-priced and usage-priced offers.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^gitrenew]: GitLab Handbook, "Commercial sales enablement", modified 2026-10-30.
[^kcov]: Kellogg, "Target pipeline coverage is not the inverse of win rate", Kellblog, 2024-06-09.
[^trg57]: FASB Transition Resource Group, memo 57, "Capitalization and amortization of incremental costs of obtaining a contract", 2016-11-07.
[^hubs]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^hubscall]: HubSpot, Q3 2025 earnings call transcript, 2025-11-05.
[^team]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^teamprice]: Atlassian, "Notice of FY26 cloud pricing changes", 2025-09.
[^sfprice]: Salesforce, pricing update, 2025-06-17.
[^zoom]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^figma]: Figma, 10-K for 2025, filed 2026-02-18.
[^openai]: OpenAI, "1 million businesses putting AI to work", 2025-11-05.
[^anthropic]: Anthropic, "Anthropic raises $30 billion Series G", company announcement, 2026-02-12.
[^aleph]: Aleph, "2026 SaaS benchmarks takeaways" (vendor summary of the Benchmarkit report), undated.
[^bain]: Bain & Company, "AI pricing: a reality check on effort, usage and outcomes", 2026-08-10.
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", survey, 2025-09.
[^frsh]: Freshworks, 10-K for 2025, filed 2026-02-26.
[^hsrules]: HubSpot, pipeline rules, product documentation, undated.
[^czrenew]: ChurnZero, "Customer renewal forecast", vendor, 2023-05-25.
