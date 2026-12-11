---
type: Segment
title: "API product"
description: "The company sells programmatic access, usually metered by calls or credits."
status: stable
tags: [segment, offering]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: decibel, resource: /sources/decibel-technical-bdrs.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: twlos1, resource: /sources/twilio-s1-2016.md }
  - { id: twlo, resource: /sources/twilio-10k-2025.md }
  - { id: anthropic, resource: /sources/anthropic-series-g-2026.md }
  - { id: anthintl, resource: /sources/anthropic-intl-expansion-2025.md }
  - { id: openai, resource: /sources/openai-next-phase-enterprise-2026.md }
  - { id: openai1m, resource: /sources/openai-1m-businesses-2025.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
  - { id: glassslipper, resource: /sources/a16z-glass-slipper.md }
  - { id: stripe, resource: /sources/stripe-annual-letter-2025.md }
  - { id: cursorprice, resource: /sources/cursor-pricing-clarification-2025.md }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
  - { id: bi, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: jensen, resource: /sources/stripe-sessions-2025-all-systems-grow.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
---

# API product

## Definition

Working definition: The company sells programmatic access, usually metered by calls or credits.[^unsourced]

## How practice differs

- **Developers adopt first, sales follows:** Twilio's 2016 S-1 says developers adopted through self-service and that this produced most of its revenue.[^twlos1] It had only recently set up an enterprise sales force.[^twlos1]
- **Leads come through the product and the clouds:** Anthropic's inbound leads arrive from its interest form, its API, Amazon Bedrock and Google Vertex AI, and all are enriched automatically, in a vendor case study.[^clayanth] Claude is sold on AWS Bedrock, Google Vertex AI and Microsoft Foundry.[^anthropic]
- **Revenue is usage, so it moves with the economy:** most of Twilio's revenue is usage-based, which the company says makes it more exposed to macro conditions than subscription businesses.[^twlo]
- **Concentration:** large usage customers can be a big share without long commitments.[^twlos1] In the first half of 2016, nine large usage customers without 12-month minimum commitments made up 14% of Twilio's revenue.[^twlos1]
- **Retention is measured by cohort of first use:** for model APIs, one practitioner analysis counts a user as retained on any later return and compares monthly cohorts.[^glassslipper] About 40% of one model's May 2025 cohort was retained at month 4, and later cohorts churned faster.[^glassslipper]
- **How AI labs fit:** AI labs sell API usage at very large volume and layer enterprise sales and services on top.[^openai][^anthropic]
  - OpenAI's APIs processed over 15 billion tokens a minute, and enterprise was over 40% of revenue, in April 2026.[^openai]
  - Anthropic's customers spending over $1 million a year rose from about a dozen to over 500 in two years.[^anthropic] Eight of the Fortune 10 are customers (Feb 2026, company figures).[^anthropic] Its business customers grew from under 1,000 to over 300,000 in two years.[^anthintl]
  - Both labs hire forward-deployed or solutions engineers: a16z counted 22 of OpenAI's 311 open roles in that category in June 2025.[^a16zsvc] OpenAI's forward-deployed team had 39 engineers in late 2025, with a plan for 52.[^bi]
- **AI-native apps that resell model usage** pass API pricing through.[^cursorprice] Cursor moved its Pro plan to $20 of usage at API rates, with overage at cost.[^cursorprice]
- **Segments by buyer type, not only size:** Anthropic's head of revenue, Kate Jensen, describes consumer, startup, SMB and enterprise teams, with enterprise split into digital natives, traditional enterprises and public sector.[^jensen] She tracks revenue retention and upgrades to new models across first-party and cloud channels (practitioner talk).[^jensen]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Twilio (2016) | Developer self-service, enterprise sales added late | Dollar-based net expansion 167% for the six months to Jun 2016; 30,780 active accounts | [^twlos1] |
| Twilio (2025) | Usage-based messaging, voice and authentication | Net expansion 108% (2025), 104% (2024), 103% (2023); over 402,000 active accounts | [^twlo] |
| Anthropic (AI lab) | API and seats, sold on three clouds | $14B run-rate; over 500 customers above $1M a year (Feb 2026, company figures) | [^anthropic] |
| OpenAI (AI lab) | API plus ChatGPT business seats | Over 1 million paying business customers across ChatGPT for Work and the developer platform (Nov 2025) | [^openai1m] |
| Stripe (payments infrastructure) | Payments volume | Total volume $1.9 trillion in 2025, about 1.6% of global GDP | [^stripe] |

## What good looks like

- **Leads:** a new signup is not an MQL, and end users are not leads.[^verna] Signups from the API and cloud marketplaces are enriched and scored automatically, as in Anthropic's set-up.[^clayanth]
- **Buyer and user:** the developer and the business buyer are separate contacts with separate motions; developers who sign up self-serve are not pushed into sales calls.[^decibel]
- **Qualification:** sales leads come from product and billing thresholds, not form fills alone.[^posthog] Customers above $100k and $1M a year are counted and reported, as Anthropic does.[^anthropic]
- **Retention:** retention is measured by first-use cohort, with any later return counted as retained.[^glassslipper] Net expansion is reported on the company's own named method; Twilio's compares revenue from active accounts year on year.[^twlo]
- **By company type:** early API customers want technical help more than sales outreach: Jensen says AI-native startups ask about rate limits, while large enterprises want process change.[^jensen] AI labs (OpenAI, Anthropic) add enterprise seats, cloud-marketplace listings and forward-deployed engineers on top of the API.[^openai][^anthropic][^bi]

### Evidence gaps

- No official source on OpenAI or Anthropic committed-spend or credit mechanics has been read.
- No recent figures for Mistral or Cohere.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^decibel]: Decibel, "Selling to developers: technical BDRs", undated.
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^twlos1]: Twilio, S-1, 2016-10-07.
[^twlo]: Twilio, 10-K for 2025.
[^anthropic]: Anthropic, "Anthropic raises $30 billion Series G", company announcement, 2026-02-12.
[^anthintl]: Anthropic, announcement of a managing director for international, 2025-09-26.
[^openai]: OpenAI, "The next phase of enterprise AI", 2026-04-08.
[^openai1m]: OpenAI, "1 million businesses putting AI to work", 2025-11-05.
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", vendor case study, undated.
[^glassslipper]: Andreessen Horowitz, "The Cinderella glass slipper effect: retention rules in the AI era", 2025-12-08.
[^stripe]: Stripe, 2025 annual letter (annual updates page), 2026.
[^cursorprice]: Cursor, "Clarifying our pricing", 2025-07-04.
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^bi]: Business Insider, interview on OpenAI's forward-deployed engineering team, 2025-11-28.
[^jensen]: Stripe Sessions 2025, "All systems grow: unifying product, pricing, payments, and distribution", panel remarks by Anthropic's Kate Jensen.
[^verna]: Verna, "B2B product-led sales guide", 2023-04-14.
