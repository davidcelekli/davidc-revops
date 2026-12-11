---
type: Segment
title: "Services-heavy"
description: "Professional services are a large share of the contract or of the work to deliver it."
status: stable
tags: [segment, model]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
  - { id: veeva, resource: /sources/veeva-10k-fy26.md }
  - { id: bi, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: tnw, resource: /sources/tnw-openai-jarvis-fde-2026.md }
  - { id: openaifde, resource: /sources/openai-what-fde-means-2026.md }
  - { id: latent, resource: /sources/latent-space-fde-best-practices.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: bmkit, resource: /sources/benchmarkit-2025.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: gitpost, resource: /sources/gitlab-presales-postsales-transition.md }
---

# Services-heavy

## Definition

Working definition: Professional services are a large share of the contract or of the work to deliver it.[^unsourced]

## How practice differs

- **Services as a moat, not a margin line:** a16z argues complex AI apps should accept lower early gross margins and use forward-deployed or implementation staff to become the customer's system of work. Its examples: ServiceNow's gross margin was 63.2% and Workday's 54.1% at IPO, rising to 79% and 75% by 2024.[^a16zsvc]
- **Pricing services:** the same a16z piece advises selling services at cost and aligning forward-deployed teams closely with AEs, noting that implementation leads rarely want quota.[^a16zsvc]
- **Who forward-deployed engineers report to is debated:** one practitioner argues they should report to product, not sales, and distinguishes them from consultants, solutions architects and sales engineers.[^latent]
- **Measure deployment, not hours:** OpenAI's forward-deployed engineers have no usage-linked incentive and are measured on reaching production and moving a real business metric.[^tnw] OpenAI aims to raise the baseline so customers no longer need its engineers for a class of problem.[^openaifde] With Codex, custom work fell from about 90% to about 50% of each project, per its team lead.[^tnw]
- **Implementation decides renewal:** in YC's enterprise sales advice, the biggest mistake is treating implementation as the customer's job.[^koomen]
- **Contrast:** at the other end, Datadog says its professional services are immaterial and customers expand self-service.[^ddog10q]
- **How AI labs and AI-native apps fit:** AI labs run services-heavy enterprise motions inside product companies.[^bi] OpenAI's forward-deployed team had 39 engineers in late 2025 with a plan for 52, avoided services revenue in favour of product playbooks, and worked on projects worth tens of millions to low billions.[^bi] AI-native apps use the same role: Decagon uses technical "Agent Product Managers" to stand up customers' agents, and Gamma supports enterprise with forward-deployed staff.[^a16zsvc][^gamma]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Veeva (life sciences) | Subscription plus a large services line | Services and other 16% of fiscal 2026 revenue | [^veeva] |
| ServiceNow and Workday (at IPO) | Services-heavy early, automated later | Gross margin 63.2% and 54.1% at IPO; 79% and 75% in 2024 | [^a16zsvc] |
| OpenAI (AI lab) | Forward-deployed engineers, no usage-linked pay | 39 engineers, planned 52 (late 2025); Morgan Stanley rollout 6–8 weeks set-up plus about 4 months of pilots | [^bi] |
| OpenAI, semiconductor customer | About 15 engineers across 10+ use cases | Production in 3–6 months; about 48% time saved on test generation (company account) | [^openaifde] |
| Decagon (AI-native) | Agent Product Managers stand up customer agents | No figure disclosed | [^a16zsvc] |

## What good looks like

- **Scope is handed over before close:** the post-sale owner joins during evaluation, and the handoff covers objectives, success measures, risks and services scope, as at GitLab.[^gitpost]
- **Credit is written down:** deployment staff work closely with AEs but rarely carry quota, so how credit is shared is set out in the plan.[^a16zsvc]
- **Deployment outcomes:** each services-heavy deal has a named production milestone and a business metric, and deployment staff are measured on them, as OpenAI does.[^tnw]
- **Benchmarks to check against:** median professional-services gross margin was 30% against 81% for subscription in one 2025 survey, so services margin is reported separately.[^bmkit] At scale, a services line of about a sixth of revenue is sustainable for at least one vertical leader (Veeva, 16%).[^veeva] Services-led AI startups selling complex workflows often reach $5–20M+ ARR in two years, in a16z's view.[^a16zsvc]
- **By company type:** compared with a pure [software platform](software-platform.md), where services can be immaterial (Datadog), services-heavy firms report services margin as its own line.[^ddog10q][^bmkit] AI labs (OpenAI) keep deployment teams small and senior and productise what they learn; AI-native apps (Decagon) build a dedicated deployment role; vertical software (Veeva) runs services as a permanent line.[^bi][^a16zsvc][^veeva]

### Evidence gaps

- No source gives Anthropic's forward-deployed headcount, or quota and pay design for deployment teams at AI-native apps.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^veeva]: Veeva Systems, 10-K for the year to 31 January 2026, filed 2026-03-20.
[^bi]: Business Insider, interview on OpenAI's forward-deployed engineering team, 2025-11-28.
[^tnw]: The Next Web, interview with OpenAI's Colin Jarvis, 2026-09-23.
[^openaifde]: OpenAI, "What FDE means at OpenAI", 2026-10-22.
[^latent]: Latent Space, "The rise of the forward deployed engineer and how to do the job right", undated.
[^koomen]: Koomen, "Enterprise sales for founders", YC Library, 2024-07-08.
[^bmkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^gamma]: SaaStr, "Gamma's CEO: why getting to $100M ARR without a sales team worked", undated.
[^ddog10q]: Datadog, 10-Q for the quarter to 30 September 2026, filed 2026-11-04.
[^gitpost]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
