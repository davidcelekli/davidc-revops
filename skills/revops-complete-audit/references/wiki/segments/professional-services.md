---
type: Segment
title: "Professional services"
description: "The company sells people's time or outcomes: implementation, consulting or managed services."
status: stable
tags: [segment, offering]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: accenture, resource: /sources/accenture-10k-fy25.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bmkit, resource: /sources/benchmarkit-2025.md }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
  - { id: bi, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: openaient, resource: /sources/openai-next-phase-enterprise-2026.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: harvey, resource: /sources/harvey-550m-2026.md }
  - { id: a16zvert, resource: /sources/a16z-vertical-saas-ai-inside.md }
  - { id: gitpost, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: veeva, resource: /sources/veeva-10k-fy26.md }
---

# Professional services

## Definition

Working definition: The company sells people's time or outcomes: implementation, consulting or managed services.[^unsourced]

## How practice differs

- **Margins are much lower than software:** median professional-services gross margin was 30% against 81% for subscription in one 2025 survey of B2B SaaS companies' services lines.[^bmkit]
- **Bookings have different delivery curves:** Accenture reports new bookings and revenue separately. Its managed services bookings tend to turn into revenue over longer periods than consulting bookings. Later scope reductions do not revise its historical bookings figure.[^accenture]
- **Services firms are a channel for software and AI vendors:** OpenAI's "Frontier Alliances" are with McKinsey, BCG, Accenture and Capgemini.[^openaient] Confluent names Accenture, Deloitte, EY, Infosys and TCS among its system integrators.[^cflt]
- **Services firms are also a buyer segment for AI:** Harvey sells to law firms, in-house legal teams and professional services firms.[^harvey] a16z argues AI can turn labour spend into software spend: about $10.5T of US labour spend against about $313B of software spend in 2022.[^a16zvert]
- **Product companies are taking on services-style work:** AI labs and AI-native apps run forward-deployed teams that look like consulting but are measured on product adoption (see [Services-heavy](services-heavy.md)).[^bi][^a16zsvc]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company or cohort | What they do | Number | Source |
|---|---|---|---|
| SaaS services lines (cohort) | Professional services inside software companies | Median gross margin 30% against 81% for subscription (2025) | [^bmkit] |
| Accenture | Consulting and managed services | $80.6B new bookings and $69.7B revenue (FY2025) | [^accenture] |
| McKinsey, BCG, Accenture, Capgemini | Partners in OpenAI's enterprise alliances | No figure disclosed (Apr 2026) | [^openaient] |
| Accenture, Deloitte, EY, Infosys, TCS | System integrators for Confluent | No figure disclosed (2025) | [^cflt] |
| OpenAI forward-deployed team | Consulting-like deployment work without services revenue | 39 engineers, planned 52; projects worth tens of millions to low billions (late 2025) | [^bi] |

## What good looks like

- **Reconcile booking cohorts to delivery:** reconcile signed value to remaining staffed backlog, completed work, acceptance and invoicing. Show the conversion lag and scope changes separately for fixed-fee, time-and-materials and managed services. Accenture's filing illustrates why same-year bookings divided into revenue is misleading.[^accenture]
- **Margin is reported by engagement:** compare realized margin and delivery hours with estimates for similar work. Benchmarkit's 30% median describes the services lines of B2B software companies.[^bmkit]
- **Scope is agreed before close:** the handoff from sale to delivery covers objectives, success measures, stakeholders, risks and services scope, and the post-sale owner is introduced before close, as at GitLab.[^gitpost]
- **Credit between sellers and delivery is written down:** delivery leads are aligned with sellers but rarely want a quota, so their credit is set out separately.[^a16zsvc]
- **Alliances are tagged:** leads and deals from vendor alliances are tagged by vendor, because large AI and data vendors use services firms as their channel.[^openaient][^cflt]
- **By company type:** in a software firm, services are a minority line (16% of Veeva's fiscal 2026 revenue); in a services firm they are the whole business, so margin and scope checks carry the full weight.[^veeva][^bmkit]

### Evidence gaps

- Comparable utilization, bid-win and engagement margin ranges remain open for pure services firms, especially for small agencies and constrained specialist teams.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^bmkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^bi]: Business Insider, interview on OpenAI's forward-deployed engineering team, 2025-11-28.
[^openaient]: OpenAI, "The next phase of enterprise AI", 2026-04-08.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^harvey]: Harvey, "Harvey raises $550M at a $15.5B valuation", company announcement, 2026-09-09.
[^a16zvert]: Andreessen Horowitz, "Vertical SaaS: now with AI inside", 2024-09-20.
[^gitpost]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
[^veeva]: Veeva Systems, 10-K for fiscal 2026, filed 2026-03-20.
[^accenture]: Accenture Form 10-K for FY2025.
