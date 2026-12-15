---
type: Segment
title: "Complex deals"
description: "Deal complexity axis: purchases that involve several stakeholders and formal steps, such as a technical evaluation, security and legal review, procurement and custom terms."
status: stable
tags: [segment, complexity]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: gao, resource: /sources/gao-budget-uncertainty-2017.md }
  - { id: farqty, resource: /sources/far-indefinite-quantity.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: naase, resource: /sources/naase-se-signals-2025.md }
  - { id: jolt, resource: /sources/hbr-dixon-mckenna-indecision-2022.md }
  - { id: sloft, resource: /sources/salesloft-pipeline-coverage.md }
  - { id: kenough, resource: /sources/kellblog-enough-pipeline.md }
  - { id: khair, resource: /sources/kellblog-rolling-hairball.md }
  - { id: larkin, resource: /sources/larkin-gaming-enterprise-software-2014.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: klue, resource: /sources/klue-win-loss-program.md }
  - { id: ktri, resource: /sources/kellblog-triangulation-forecasts-2021.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: cio, resource: /sources/a16z-enterprise-ai-cio-2025.md }
  - { id: ironclad, resource: /sources/ironclad-contracting-benchmark-2025.md }
  - { id: bi, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: openaifde, resource: /sources/openai-what-fde-means-2026.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: now, resource: /sources/servicenow-10k-fy2025.md }
  - { id: snow10k, resource: /sources/snowflake-10k-fy2026.md }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
  - { id: consensus, resource: /sources/consensus-se-report-2026.md }
  - { id: fwaterfall, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: fbuying, resource: /sources/forrester-state-business-buying-2026.md }
  - { id: degnan, resource: /sources/firstround-degnan-snowflake-2026.md }
---

# Complex deals

## Definition

Working definition: a purchase is complex when several people on the buyer's side must agree, and it passes through formal steps such as a technical evaluation, security and legal review, procurement, and custom terms. Complexity is about the purchase, not the size of either company: a mid-market buyer can run a complex purchase, and an enterprise can buy a simple add-on. It is one of two values on the deal-complexity axis, with [Simple deals](simple-deal.md).[^unsourced]

## How practice differs

- **Lead lifecycle:** Forrester's revenue waterfall tracks opportunities with buying groups rather than single leads.[^fwaterfall] Buying groups averaged 14 members for purchases with generative AI features, against seven without, in a 2026 survey.[^fbuying]
- **Pipeline:**
  - More stages, with buyer-verified exit criteria and a technical evaluation stage.[^gitlab]
  - A technical win confirmed by the buyer's technical people, separate from the commercial close.[^gitwin]
  - A mutual action plan listing legal, security, procurement and signature steps, with owners and dates. Most close-date pushes come from steps nobody planned for.[^operator]
  - "No decision" is the biggest loss; 40–60% of deals are lost to buyers who never decide.[^jolt]
  - Large deals that slip quarter after quarter need a manager check with the customer.[^khair]
- **Coverage:** longer cycles, so a two-quarter view; fewer open deals per rep, spread over more quarters.[^sloft][^kenough]
- **Planning and staffing:** more sales-engineer coverage per AE (2–3 AEs per SE was most common in one small survey, and lower ratios were read as typical of complex sales). Pods (BDR, AE, SE, CSM) for named accounts.[^naase][^operator]
- **Pay:** long cycles let reps time deals into a better-paying period, so watch steep accelerators.[^larkin]
- **Forecasting:** a few deals decide the quarter. Commit needs the paper process known and started.[^operator]
- **Product-led companies:** above a deal size, the buyer's own evaluation criteria are challenged and several functions are sold to.[^posthog]
- **Slippage is the main forecast risk:** in a vendor dataset of 4.2 million opportunities, 44% of deals slipped, slipped deals' win rates fell 67%, and moving a close date more than three times cut win rates by 77%.[^ebsta24]
- **Implementation is part of the sale:** YC's Pete Koomen says treating implementation as the customer's job is the biggest mistake in founder-led enterprise sales; Optimizely found at renewal that six-figure customers had not run a single test.[^koomen]
- **How AI labs and AI-native apps fit:** enterprise AI buying now runs like traditional software buying, with security and cost weighted more heavily, in a 2025 survey of 100 CIOs.[^cio] AI labs bring forward-deployed engineers into complex deals.[^bi] OpenAI's Morgan Stanley rollout took 6–8 weeks of technical set-up plus about 4 months of pilots.[^bi] In one semiconductor engagement, about 15 OpenAI forward-deployed engineers reached production in 3–6 months across 10+ use cases.[^openaifde] a16z argues that complex-workflow AI startups should accept lower early gross margins and sell services close to cost.[^a16zsvc]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| ServiceNow | Three-year subscriptions; much higher share of new and expansion deals signed in Q4 | 603 customers above $5M ACV (2025); renewal rate 98% | [^now] |
| Snowflake | Capacity contracts of one to four years | Weighted-average remaining contract life 2.7 years (Jan 2026) | [^snow10k] |
| OpenAI (AI lab) | Forward-deployed engineers on large rollouts | Morgan Stanley: 6–8 weeks set-up plus about 4 months of pilots; about 98% advisor adoption | [^bi] |
| OpenAI, semiconductor customer | About 15 forward-deployed engineers across 10+ use cases | Production in 3–6 months; about 48% time saved on test generation (company account) | [^openaifde] |
| Optimizely (YC example) | Six-figure enterprise deals | No customer test run a year later, at renewal | [^koomen] |

## What good looks like

- **Qualify public-sector milestones separately:** record buyer fiscal period, funding evidence, solicitation, award or funded order, delivery and acceptance. For a US federal indefinite-quantity vehicle, carry the award, guaranteed minimum, ceiling and actual orders as distinct fields. A ceiling measures ordering capacity. Funded orders support a forecast. GAO documented contract delays under continuing resolutions at selected agencies. Confirm the buyer's actual calendar and funding process before projecting a slip.[^gao][^farqty]

- **Leads:** opportunities are tracked by buying group, not by single lead.[^fwaterfall]
- **Pipeline:** stages have buyer-verified exits and a technical win before the commercial close.[^gitlab][^gitwin] The close plan lists legal, security and procurement steps.[^operator]
- **Coverage and win/loss:** coverage is viewed over two quarters, with fewer open deals per rep.[^sloft][^kenough] "No decision" is tracked as its own loss reason, and losses are studied in human interviews.[^jolt][^klue]
- **Planning:** pods of BDR, AE, sales engineer and CSM cover named accounts.[^operator] Annual quotas come from account plans.[^cichelli]
- **Forecasting:** the manager's call is checked against weighted views.[^ktri] Commit needs the paper process known and started.[^operator]
- **Benchmarks to check against:**
  - Average cycle rose with deal size to about 24 weeks for $100k+ deals in one 2026 investor survey.[^iconiq26]
  - New-business win rate was 19% against 45% for expansion, and new-business cycles averaged 91 days against 52, in a vendor dataset of 655,000 opportunities.[^ebsta]
  - Close dates moved more than three times are flagged, because those deals won 77% less often in one vendor dataset.[^ebsta24]
  - Contracts took 42 days on average to execute in one vendor benchmark of unstated scope.[^ironclad]
  - About 40% of organisations run a 3:1 to 5:1 AE-to-SE ratio, with lower ratios in enterprise, in one vendor survey.[^consensus]
- **By company type:** compared with [simple deals](simple-deal.md), the largest deals are inspected one by one: Snowflake's former CRO questioned 3–4 of each leader's biggest deals every week (one CRO's account).[^degnan] Enterprise platforms (ServiceNow) concentrate signings in Q4; AI labs (OpenAI) add months of pilots and forward-deployed engineers; YC founders selling enterprise own implementation.[^now][^bi][^koomen]

### Evidence gaps

- No source gives buying-group size by deal value from a named dataset that has been read.

[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^naase]: NAASE, "Sales Engineering Signals 2025", 2026-02-17.
[^jolt]: Dixon and McKenna, "Stop losing sales to customer indecision", Harvard Business Review, 2022-06-24.
[^sloft]: Salesloft, "Pipeline coverage ratio", 2026-06-19.
[^kenough]: Kellogg, "Do we have enough pipeline?", Kellblog, 2019-11-01.
[^khair]: Kellogg, "Detecting and eliminating the rolling hairball", Kellblog, 2017-07-20.
[^larkin]: Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 (abstract).
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^klue]: McQueen, "What is win-loss analysis, and how do you build a program?", Klue, 2026-07-20.
[^ktri]: Kellogg, "Using triangulation forecasts for improved forecast accuracy and better conversations", Kellblog, 2021-04-29.
[^iconiq26]: ICONIQ, "State of go-to-market 2026", undated.
[^ebsta]: Ebsta and Pavilion, "GTM benchmarks 2025", vendor dataset, 2025.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", vendor dataset, 2024.
[^cio]: Andreessen Horowitz, "How 100 enterprise CIOs are building and buying gen AI in 2025", 2025-06-10.
[^ironclad]: Ironclad, "2025 Contracting benchmark report" (landing page), vendor, 2025.
[^bi]: Business Insider, interview on OpenAI's forward-deployed engineering team, 2025-11-28.
[^openaifde]: OpenAI, "What FDE means at OpenAI", 2026-10-22.
[^koomen]: Koomen, "Enterprise sales for founders", YC Library, 2024-07-08.
[^now]: ServiceNow, 10-K for fiscal 2025.
[^snow10k]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^fwaterfall]: Forrester, "Forrester debuts next-generation B2B Revenue Waterfall", 2021-05-04.
[^fbuying]: Forrester, "The state of business buying", survey, 2026-01-21.
[^degnan]: First Round, interview with Chris Degnan on scaling Snowflake's sales, 2026-02-26.
[^consensus]: Consensus, "2026 Sales engineering compensation and workload report", vendor survey, 2026-04-29.
[^gao]: GAO testimony on budget uncertainty and spending timing.
[^farqty]: Federal Acquisition Regulation 16.504 on indefinite-quantity contracts.
