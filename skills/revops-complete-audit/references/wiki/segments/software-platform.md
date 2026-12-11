---
type: Segment
title: "Software platform"
description: "The company sells access to software, usually as a subscription, sometimes with a platform fee."
status: stable
tags: [segment, offering]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: now, resource: /sources/servicenow-10k-fy2025.md }
  - { id: wday, resource: /sources/wday-10k-fy2026.md }
  - { id: team, resource: /sources/atlassian-10k-fy2026.md }
  - { id: hubs, resource: /sources/hubs-10k-2025.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: sf10k, resource: /sources/salesforce-10k-fy2026.md }
  - { id: bmkit, resource: /sources/benchmarkit-2025.md }
  - { id: mehta, resource: /sources/saastr-mehta-cs-2025.md }
  - { id: bvpai, resource: /sources/bvp-state-of-ai-2025.md }
  - { id: iconiqai, resource: /sources/iconiq-state-of-ai-2026.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: renflow, resource: /sources/salesforceben-renewal-flow.md }
  - { id: gitrenew, resource: /sources/gitlab-csm-renewals.md }
  - { id: czrenew, resource: /sources/churnzero-renewal-forecast.md }
---

# Software platform

## Definition

Working definition: The company sells access to software, usually as a subscription, sometimes with a platform fee.[^unsourced]

## How practice differs

- **Renewal is the base of the business:** ServiceNow's subscriptions typically run three years and its renewal rate was 98% in each of 2023–2025.[^now] Over 90% of Salesforce's billing value is subscription and support, generally invoiced annually in advance.[^sf10k]
- **Platforms expand by product:** Datadog reports that 86% of customers use two or more products and 41% use six or more, and about 70% of its revenue growth came from existing customers in 2026.[^ddog10q]
- **Consumption is creeping in:** ServiceNow adds a consumption charge when AI and data usage exceeds the credits included in a subscription, and lists more consumption pricing as a risk customers may not accept.[^now] Salesforce sells some AI and data products on consumption and says it has limited experience pricing such contracts.[^sf10k]
- **Margins differ from services firms:** median subscription gross margin was 81% against 30% for professional services in one 2025 survey.[^bmkit] AI products run lower: 45% in 2025 in one investor survey.[^iconiqai]
- **How AI-native apps fit:** AI-native software platforms grow faster but with thinner margins.[^bvpai] Bessemer's fastest AI startups averaged about 25% gross margin, often negative, against about 60% for steadier ones.[^bvpai]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| ServiceNow | Three-year subscriptions; consumption above included AI credits | Renewal rate 98% (2023–2025); RPO $28.2B at end-2025 | [^now] |
| Workday | Enterprise HR and finance platform | Gross revenue retention about 97% (Jan 2026) | [^wday] |
| Atlassian | Multi-product platform with an app marketplace | Over 90% of fiscal 2026 revenue from accounts existing a year earlier | [^team] |
| Datadog | Multi-product observability | 41% of customers on 6+ products (Sep 2026) | [^ddog10q] |
| Figma | Design platform, seats plus AI credits | Net dollar retention 136% (2025) | [^figma] |
| HubSpot | Customer platform of Hubs | 288,706 customers; net retention 103.5% (2025) | [^hubs] |

## What good looks like

- **Deal types are separate:** new business, add-on and renewal are distinct types, and expansion is tracked by product line, because an add-on can also be a downgrade.[^revrenew]
- **Renewals start early:** a renewal opportunity is created automatically when a deal closes, with a close date at term end, and the renewal is planned months ahead (four months at GitLab).[^renflow][^gitrenew]
- **Forecasting:** renewals, upsell, downsell and churn are forecast separately, and gross retention is forecast so expansion cannot hide churn.[^czrenew]
- **Expansion tracking:** product attach is reported (share of customers on 2+, 4+, 6+ products), as Datadog does.[^ddog10q]
- **Benchmarks to check against:** gross retention of 95%+ is a practitioner rule of thumb for systems of record, and ServiceNow (98% renewal rate) and Workday (about 97% gross retention) meet it.[^mehta][^now][^wday] Subscription gross margin near the 81% survey median.[^bmkit]
- **By company type:** Systems of record (ServiceNow, Workday) are judged on gross retention; multi-product platforms (Datadog, Atlassian) on attach and expansion; AI-native platforms on margin as well as growth.[^now][^wday][^ddog10q][^team][^bvpai]

### Evidence gaps

- No source gives benchmarks for platform-fee share of contract value.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^now]: ServiceNow, 10-K for fiscal 2025.
[^wday]: Workday, 10-K for fiscal 2026, filed 2026-03-06.
[^team]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^hubs]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^figma]: Figma, 10-K for 2025, filed 2026-02-18.
[^ddog10q]: Datadog, 10-Q for the quarter to 30 September 2026, filed 2026-11-04.
[^sf10k]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^bmkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^mehta]: SaaStr, "The top 10 customer success metrics investors really care about in 2025" (Gainsight CEO, practitioner), undated.
[^bvpai]: Bessemer Venture Partners, "The state of AI 2025", 2025-08-13.
[^iconiqai]: ICONIQ, "2026 State of AI report: the builder's economy", 2026-07.
[^revrenew]: RevOps Impact, "How to manage renewals in Salesforce", 2023-04-03.
[^renflow]: Salesforce Ben, "Launch renewal opportunities with Salesforce Flow", 2023-02-13.
[^gitrenew]: GitLab Handbook, "CSM renewals", undated.
[^czrenew]: ChurnZero, "Customer renewal forecast", vendor, 2023-05-25.
