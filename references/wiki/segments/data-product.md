---
type: Segment
title: "Data product"
description: "The company sells data: datasets, feeds or enrichment, by licence, subscription or volume."
status: stable
tags: [segment, offering]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: claymemo, resource: /sources/clay-pricing-memo-2026.md }
  - { id: contrary, resource: /sources/contrary-clay-2025.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
  - { id: stanford, resource: /sources/stanford-codex-ai-vendor-contracts-2025.md }
  - { id: snow10k, resource: /sources/snowflake-10k-fy2026.md }
  - { id: dbx, resource: /sources/databricks-5-4b-runrate-2026.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
---

# Data product

## Definition

Working definition: The company sells data: datasets, feeds or enrichment, by licence, subscription or volume.[^unsourced]

## How practice differs

- **Volume pricing and unit cost:** data sold by volume needs a price that tracks the cost of each unit.[^claymemo] Clay found its smallest self-serve customers paid near 8 cents per credit while others paid about 80% less.[^claymemo] It cut data marketplace prices 50–90% and split its single credit into data credits and actions.[^claymemo]
- **Buyers combine providers:** in one vendor case study, Anthropic combined enrichment providers through Clay, tripled coverage and match rate, and cancelled one data-provider contract.[^clayanth]
- **Channel through practitioners:** Clay grew through a community of 10,000+ Slack members, 40+ local clubs and 100+ partner agencies, after starting with cold-email agencies (practitioner write-up).[^contrary]
- **Data-use terms:** AI vendors claim broad data rights more often than other vendors.[^stanford] In one review, 92% of AI vendor contracts claimed data-use rights beyond service delivery, against 63% in the wider market.[^stanford]
- **How data infrastructure, AI labs and AI-native apps fit:** data-infrastructure platforms such as Snowflake and Databricks sell compute and storage consumption, not data, so they belong under [Usage-based](usage-based.md), not here.[^snow10k][^dbx] AI-native enrichment tools that resell third-party data on credits (Clay) are the closest sourced fit for this page.[^claymemo]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Clay (AI-native, data and enrichment) | Credit-based access to many data providers; cut data prices 50–90% in Mar 2026 | Smallest customers paid near 8 cents per credit, others about 80% less, before the change | [^claymemo] |
| Clay (growth) | Started with cold-email agencies, moved into enterprise in early 2024 | Revenue about $30M in 2024 after about 10x growth in each of 2022 and 2023; 8,000+ customers by May 2025 (practitioner estimate) | [^contrary] |
| Clay customers | Enrichment coverage results | OpenAI's coverage went from 40% to 80%; Anthropic's enrichment rate tripled (practitioner write-up) | [^contrary] |

## What good looks like

- **Leads:** end users are not leads, and a new signup is not counted as an MQL.[^verna]
- **Territories and staffing:** territories follow industry, in the maintainer's experience, staffed by people who understand the data use case.[^operator][^unsourced]
- **Unit economics:** price per unit is checked against cost per unit by customer band, so no band sells below cost; before repricing, Clay's smallest customers paid about 5x what others did per credit (derived from its figure that others paid about 80% less).[^claymemo]
- **Contracts:** data-use rights are a named item in the deal checklist, since AI vendor contracts often claim rights beyond service delivery.[^stanford]
- **By company type:** data-infrastructure platforms (Snowflake, Databricks) are judged as [usage-based](usage-based.md) businesses; enrichment resellers (Clay) are judged on price per credit against cost.[^snow10k][^dbx][^claymemo]

### Evidence gaps

- No public filing from a company that mainly sells data has been read; renewal and retention benchmarks for data sellers are missing.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^claymemo]: Clay, published pricing memo, 2026-03-11.
[^contrary]: Contrary Research, "Clay business breakdown", 2025-07-10.
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", vendor case study, undated.
[^stanford]: Stanford CodeX, "Navigating AI vendor contracts and the future of law", 2025-03-21.
[^snow10k]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^verna]: Verna, "B2B product-led sales guide", 2023-04-14.
[^dbx]: Databricks, "Databricks grows >65% YoY, surpasses $5.4 billion revenue run-rate", company announcement, 2026-02-09.
