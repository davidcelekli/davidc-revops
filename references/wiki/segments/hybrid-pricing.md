---
type: Segment
title: "Hybrid pricing"
description: "A committed subscription plus usage, overage or credits."
status: stable
tags: [segment, model]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: a16z, resource: /sources/a16z-usage-based-comp-2024.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: iconiqai, resource: /sources/iconiq-state-of-ai-2026.md }
  - { id: bain, resource: /sources/bain-ai-pricing-reality-check-2026.md }
  - { id: bvp, resource: /sources/bvp-ai-pricing-playbook-2026.md }
  - { id: bmkit, resource: /sources/benchmarkit-2025.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: ddog10k, resource: /sources/datadog-10k-2025.md }
  - { id: now, resource: /sources/servicenow-10k-fy2025.md }
  - { id: sfflex, resource: /sources/salesforce-agentforce-flex-credits-2025.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: glean, resource: /sources/techcrunch-glean-300m-2026.md }
  - { id: clay, resource: /sources/clay-pricing-memo-2026.md }
  - { id: cursorprice, resource: /sources/cursor-pricing-clarification-2025.md }
  - { id: openai, resource: /sources/openai-1m-businesses-2025.md }
  - { id: anthropic, resource: /sources/anthropic-series-g-2026.md }
  - { id: degnan, resource: /sources/captivateiq-degnan-snowflake-comp-2026.md }
  - { id: intercom, resource: /sources/intercom-pricing-fin.md }
  - { id: ramanujam, resource: /sources/lenny-ramanujam-ai-pricing-2025.md }
  - { id: degnanfr, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: gabrisko, resource: /sources/saastr-databricks-gabrisko-top10-2026.md }
---

# Hybrid pricing

## Definition

Working definition: A committed subscription plus usage, overage or credits.[^unsourced] One pricing consultant estimates that seats plus AI credits or usage is the most popular AI pricing model.[^ramanujam]

## How practice differs

- **It is now the common case:** 48% of companies in one 2026 investor survey called hybrid their primary pricing model.[^iconiq26] In another, companies blended 1.7 pricing models on average, and the share using consumption pricing rose from 35% to 42% between late 2025 and mid 2026.[^iconiqai]
- **Shapes of hybrid:**
  - **Commit plus overage:** Datadog bills annual or multi-year commitments in advance and usage above the commitment monthly in arrears.[^ddog10k]
  - **Seats plus included credits, with a meter above them:** ServiceNow adds a consumption charge when AI and data use exceeds the credits included in a subscription.[^now] Figma added AI credits to all seats in 2025 and planned to enforce limits from March 2026, selling add-on or pay-as-you-go credits.[^figma]
  - **Seats plus usage fees:** Glean charges a monthly fee per active user plus usage fees for model consumption.[^glean]
  - **Movable spend:** Salesforce's Flex Agreement lets customers move spend between per-user licences and Flex Credits.[^sfflex]
  - **Capacity models:** about four in five vendors adding AI pricing chose fixed commitments with no rollover or refund, in one research review.[^bain]
- **Changing the meter is a GTM event.** Cursor moved its Pro plan from 500 requests to $20 of usage at API rates in mid 2025, explained it poorly and refunded unexpected charges.[^cursorprice] Clay cut data prices 50–90%, moved reasoning models to token billing at zero markup, and gave existing customers 30 days to keep a legacy plan.[^clay]
- **ARR becomes a run-rate:** when usage is a large part of the bill, reported ARR is closer to a run-rate, as TechCrunch notes for Glean.[^glean]
- **How AI labs and AI-native apps fit:**
  - **AI labs** sell seats and API usage side by side.[^openai][^anthropic] OpenAI counted over 7 million ChatGPT for Work seats and over 1 million paying business customers across seats and its developer platform in Nov 2025.[^openai] Anthropic sells API usage and Claude Code business subscriptions.[^anthropic]
  - **AI-native apps** are often advised to use a base platform fee plus usage or outcome tiers.[^bvp] Bessemer illustrates a platform fee at roughly 2x delivery cost.[^bvp] Snowflake's former CRO likewise advises AI and consumption companies to pair platform fees with consumption and keep margin above token costs.[^degnan]
  - Outcome meters are a variant: Intercom charges $0.99 per resolved outcome for its AI agent, alongside seat prices.[^intercom]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Datadog | Commit billed in advance, overage monthly in arrears; three contract forms | Majority of revenue from annual subscriptions; RPO $3,461.2M at Dec 2025 | [^ddog10k] |
| ServiceNow | Subscription with consumption above included AI and data credits | Renewal rate 98% (2023–2025) | [^now] |
| Salesforce | Flex Credits: $500 per 100,000 credits, 20 credits ($0.10) per agent action; spend movable between licences and credits | Replaced $2 per conversation (May 2025) | [^sfflex] |
| Figma | Seats plus AI credits; limits enforced from March 2026 | Net dollar retention 136% (2025) | [^figma] |
| Glean (AI-native) | Per-active-user fee plus model usage fees | $300M ARR (May 2026), closer to a run-rate | [^glean] |
| Clay (AI-native) | Data credits plus Actions; token billing at 0% markup | Launch plan $185 a month, Growth $495 (Mar 2026) | [^clay] |
| Intercom | Seats plus per-outcome AI agent | $0.99 per outcome, charged at most once per conversation | [^intercom] |

## What good looks like

- **Quotas:** quota design is checked against rollover terms. At Snowflake, rollover of unused consumption made renewal quotas unreachable after large first deals, so the renewal number was dropped (one CRO's account).[^degnanfr]
- **Pay:** sellers are paid for the stages they influence.[^a16z] Renewals pay on the increase only, with nothing for automatic renewals.[^operator]
- **Forecasting:** the committed subscription is forecast apart from expected and variable usage, shown as ranges; categories apply only to new committed deals.[^revengine]
- **Pricing changes:** a meter change is announced early, usage is visible in the product, and existing customers get a choice window, as Clay gave (30 days).[^clay][^cursorprice]
- **Benchmarks to check against:** median net retention was 110% for hybrid subscription-plus-usage pricing, above usage or subscription alone, in one 2025 survey.[^bmkit] Another 2025 survey also found hybrid pricing had the strongest net retention, but its chart values were not extractable.[^highalpha] AI product gross margin was 45% in 2025 in one investor survey, and Bessemer cites 50–60% against 80–90% for SaaS; price the base fee to cover delivery cost.[^iconiqai][^bvp]
- **By company type:** consumption platforms may ask for the commit later than [seat subscriptions](seat-subscription.md): Databricks' CRO advises no commit before first use, and asking once usage spreads across departments.[^gabrisko] Seat incumbents adding AI (ServiceNow, Salesforce, Figma) meter above included credits; AI-native apps (Glean, Clay) bill usage from the start.[^now][^sfflex][^figma][^glean][^clay]

### Evidence gaps

- No source compares quota on committed against consumed revenue in hybrid plans.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^a16z]: Andreessen Horowitz, "Usage-based sales compensation", 2024-02-08.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^iconiq26]: ICONIQ, "State of go-to-market 2026", undated.
[^iconiqai]: ICONIQ, "2026 State of AI report: the builder's economy", 2026-07.
[^bain]: Bain & Company, "AI pricing: a reality check on effort, usage and outcomes", 2026-08-10.
[^bvp]: Bessemer Venture Partners, "The AI pricing and monetization playbook", 2026-02-10.
[^bmkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^highalpha]: High Alpha, "2025 SaaS benchmarks report", survey, 2025.
[^ddog10k]: Datadog, 10-K for 2025.
[^now]: ServiceNow, 10-K for fiscal 2025.
[^sfflex]: Salesforce, "Agentforce flexible pricing (Flex Credits)", 2025-05-15.
[^figma]: Figma, 10-K for 2025, filed 2026-02-18.
[^glean]: TechCrunch, "Glean's top line crosses $300M as AI budget-cutting becomes its major selling point", 2026-05-28.
[^clay]: Clay, published pricing memo, 2026-03-11.
[^cursorprice]: Cursor, "Clarifying our pricing", 2025-07-04.
[^openai]: OpenAI, "1 million businesses putting AI to work", 2025-11-05.
[^anthropic]: Anthropic, "Anthropic raises $30 billion Series G", company announcement, 2026-02-12.
[^degnan]: CaptivateIQ, "Chris Degnan on the comp mistakes fast-growing companies make", 2026-07-23 (one former CRO's account).
[^ramanujam]: Lenny's Podcast, "Pricing your AI product" with Madhavan Ramanujam, 2025-07-27 (his estimate).
[^degnanfr]: First Round, interview with Chris Degnan on scaling Snowflake's sales, 2026-02-26.
[^gabrisko]: SaaStr, "Top 10 learnings from Databricks CRO Ron Gabrisko", 2026-11-28.
[^intercom]: Intercom, pricing page (Fin AI Agent), undated.
