---
type: Segment
title: "Enterprise"
description: "The company being audited is large: many teams, regions and systems, with formal governance."
status: stable
tags: [segment, size]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: fwl, resource: /sources/forrester-win-loss-buyer-feedback-2025.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gongbant, resource: /sources/gong-bant.md }
  - { id: guidewire, resource: /sources/guidewire-10k-fy2023.md }
  - { id: larkin, resource: /sources/larkin-gaming-enterprise-software-2014.md }
  - { id: naase, resource: /sources/naase-se-signals-2025.md }
  - { id: sloft, resource: /sources/salesloft-pipeline-coverage.md }
  - { id: now, resource: /sources/servicenow-10k-fy2025.md }
  - { id: wday, resource: /sources/wday-10k-fy2026.md }
  - { id: snow10k, resource: /sources/snowflake-10k-fy2026.md }
  - { id: ddog10k, resource: /sources/datadog-10k-2025.md }
  - { id: hubs, resource: /sources/hubs-10k-2025.md }
  - { id: team, resource: /sources/atlassian-10k-fy2026.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: bmkit, resource: /sources/benchmarkit-2025.md }
  - { id: arrfte, resource: /sources/saastr-500k-arr-per-employee.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: anthintl, resource: /sources/anthropic-intl-expansion-2025.md }
  - { id: openaient, resource: /sources/openai-next-phase-enterprise-2026.md }
  - { id: fwaterfall, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: degnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: alexander, resource: /sources/alexander-group-revops-2024.md }
---

# Enterprise

## Definition

Working definition: The company being audited is large: many teams, regions and systems, with formal governance.[^unsourced] Open question: whether this axis should also cover the size of the customers it sells to.

## How practice differs

- **Scale of the revenue organisation:** large companies run thousands of people in sales and marketing.[^snow10k][^ddog10k] Snowflake had 4,159 sales and marketing staff in fiscal 2026, and Datadog about 3,600 in 2025.[^snow10k][^ddog10k] Rippling has over 1,500 revenue staff selling more than 30 products.[^rippling]
- **Product overlays:** with many products, generalist sellers cannot cover everything.[^rippling] Rippling added product AEs at about 15 products, and gives a product its own sales team only when it has a different buyer, unit economics that justify a team and a later purchase pattern.[^rippling]
- **Seasonality and RPO:** large companies can sign much more in the fourth quarter. ServiceNow says a much higher share of its new and expansion agreements is signed in Q4, and its RPO was $28.2B at end-2025.[^now]
- **Expansion dominates:** expansion was 60% of new ARR for companies above $50M ARR in one 2025 survey.[^highalpha] Over 90% of Atlassian's fiscal 2026 revenue came from accounts that already existed a year earlier.[^team]
- **Partners at scale:** HubSpot's Solutions Partners touched about 25% of customers and about 49% of revenue in 2025.[^hubs]
- **How AI labs fit:** Anthropic announced over 100 new roles in Dublin and London plus a Tokyo office in 2025, after run-rate revenue grew from $87M to over $5B in under two years.[^anthintl] OpenAI works through alliances with McKinsey, BCG, Accenture and Capgemini.[^openaient]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| ServiceNow | Global direct sales plus managed service providers and resellers; three-year contracts | Renewal rate 98% (2023–2025); 603 customers above $5M ACV | [^now] |
| Workday | Enterprise HR and finance system | Gross revenue retention about 97% (Jan 2026) | [^wday] |
| Snowflake | Self-service plus direct sales, resellers and distributors | Sales and marketing $2.06B, 44% of revenue; 4,159 staff (fiscal 2026) | [^snow10k] |
| Datadog | Land-and-expand | Sales and marketing 28% of revenue (2025); about 3,600 staff | [^ddog10k] |
| Atlassian | Flywheel plus enterprise field sales | Marketing and sales 24% of revenue (fiscal 2026); no customer over 5% of revenue | [^team] |
| HubSpot | Freemium plus sales plus partners | Sales and marketing 44% of revenue (2025, down from 49% in 2023) | [^hubs] |
| Rippling | Multi-product with product AE overlays | 1,500+ revenue staff; products grew from 4 to 30+ | [^rippling] |

## What good looks like

- **Leads and accounts:** opportunities are tracked by buying group, not by single lead, as in Forrester's revenue waterfall.[^fwaterfall]
- **Pipeline:** 6–8 buyer-verified stages with full MEDDPICC.[^gitlab][^gongbant] Paper process, legal, security and close-plan fields are required, with approvals.[^gitlab]
- **Coverage and win/loss:** coverage is viewed over two quarters, at higher multiples.[^sloft] Strategic deals get buyer interviews after the decision.[^fwl]
- **Planning and quotas:** annual quotas come from account plans.[^cichelli] The plan expects a fourth-quarter peak, as one public company reports.[^guidewire] ServiceNow reports the same Q4 weighting.[^now] SE coverage is higher: 2–3 AEs per SE is most common in one small survey.[^naase] Overlay teams are added only against written criteria, as at Rippling.[^rippling]
- **Forecasting:** a weekly forecast call with each leader's commit, most-likely and stretch numbers, plus questions on their 3–4 biggest deals, as Snowflake's former CRO ran it (one CRO's account).[^degnan] Quarter-end discounting is watched, because a few deals decide the quarter.[^larkin]
- **Benchmarks to check against:**
  - Public sales and marketing spend ranges from about 24% of revenue (Atlassian) to 44% (Snowflake, HubSpot) in the latest filings.[^team][^snow10k][^hubs]
  - ARR per employee was about $283,000 above $100M ARR in one 2025 survey.[^bmkit] A practitioner write-up citing a16z puts companies at $250M+ ARR near $500,000.[^arrfte]
  - Enterprise systems of record retain almost all revenue: Workday reports gross revenue retention of about 97%, and ServiceNow a renewal rate of 98% (its own attrition-based metric).[^wday][^now]
  - In North America, sales operations staffing ran from one person per 7.1 to one per 13.9 sellers by industry, and one per 8.7 in XaaS (anything-as-a-service), in a 2024 study of 130+ companies mostly above $1B revenue.[^alexander]
- **By company type:** a system of record (ServiceNow, Workday) is judged on gross retention; a consumption platform (Snowflake, Datadog) on net expansion and large-customer counts; a freemium platform (HubSpot) on partner share and spend efficiency.[^now][^wday][^snow10k][^ddog10k][^hubs]

### Evidence gaps

- No source ties RevOps headcount ratios to results; the staffing ratios above describe practice, not outcomes.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^fwl]: Forrester, "Your secret weapon for your win/loss program", 2025-12-05.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^gongbant]: Costet, "BANT", Gong blog, 2022-09-19.
[^guidewire]: Guidewire Software, 10-K for fiscal 2023.
[^larkin]: Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 (abstract).
[^naase]: NAASE, "Sales Engineering Signals 2025", 2026-02-17.
[^sloft]: Salesloft, "Pipeline coverage ratio", 2026-06-19.
[^now]: ServiceNow, 10-K for fiscal 2025.
[^wday]: Workday, 10-K for fiscal 2026, filed 2026-03-06.
[^snow10k]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^ddog10k]: Datadog, 10-K for 2025.
[^hubs]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^team]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^rippling]: SaaStr, "The revenue playbook: Rippling's top 3 growth tactics at scale", undated.
[^bmkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^arrfte]: SaaStr, "The new rule: $500K ARR per employee is the new $200K", undated.
[^highalpha]: High Alpha, "2025 SaaS benchmarks report", survey, 2025.
[^anthintl]: Anthropic, announcement of a managing director for international, 2025-09-26.
[^fwaterfall]: Forrester, "Forrester debuts next-generation B2B Revenue Waterfall", 2021-05-04.
[^degnan]: First Round, interview with Chris Degnan on scaling Snowflake's sales, 2026-02-26.
[^alexander]: Alexander Group, "Revenue operations research findings report", 2024.
[^openaient]: OpenAI, "The next phase of enterprise AI", 2026-04-08.
