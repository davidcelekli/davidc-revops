---
type: Segment
title: "Field sales"
description: "Reps sell in person to large accounts, usually with long, multi-stakeholder cycles."
status: stable
tags: [segment, motion]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: cichelli, resource: /sources/worldatwork-cichelli-quotas-2022.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gongbant, resource: /sources/gong-bant.md }
  - { id: larkin, resource: /sources/larkin-gaming-enterprise-software-2014.md }
  - { id: naase, resource: /sources/naase-se-signals-2025.md }
  - { id: toast, resource: /sources/toast-10k-fy25.md }
  - { id: team, resource: /sources/atlassian-10k-fy2026.md }
  - { id: now, resource: /sources/servicenow-10k-fy2025.md }
  - { id: snow10k, resource: /sources/snowflake-10k-fy2026.md }
  - { id: consensus, resource: /sources/consensus-se-report-2026.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: bi, resource: /sources/bi-openai-fde-team-2025.md }
  - { id: tnw, resource: /sources/tnw-openai-jarvis-fde-2026.md }
  - { id: harvey, resource: /sources/harvey-550m-2026.md }
  - { id: degnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
  - { id: janz, resource: /sources/janz-five-ways-100m-2014.md }
---

# Field sales

## Definition

Working definition: Reps sell in person to large accounts, usually with long, multi-stakeholder cycles.[^unsourced]

## How practice differs

- **Where field sales sits:** some companies use field sales for expansion into large accounts rather than for the first sale. Atlassian's sales team focuses on expanding large enterprises through field sales, solution sales and channel partners, and its 10-K says this brings higher costs, longer cycles and less predictability.[^team] Snowflake engages executives through direct sales while practitioners start in self-service.[^snow10k]
- **Local, in-market teams:** in some vertical markets, field teams are local. Toast combines a high-volume marketing engine with localised, consultative in-market sales, organised by customer size, type and geography.[^toast]
- **Cycle and buying group:** cycles rise with deal size, to about 24 weeks for $100k+ deals in one 2026 investor survey.[^iconiq26] New-business deals averaged 91 days against 52 for expansion in a vendor dataset of 655,000 opportunities.[^ebsta]
- **Technical coverage:** about 40% of organisations run the standard 3:1 to 5:1 AE-to-SE ratio, and enterprise teams run lower ratios, in one vendor survey.[^consensus]
- **How AI labs and AI-native apps fit:** AI labs add forward-deployed engineers to large field deals.[^bi] OpenAI's Morgan Stanley rollout took 6–8 weeks of technical set-up plus about 4 months of pilots, and about 98% of advisors adopted it.[^bi] OpenAI's forward-deployed engineers are measured on reaching production and moving a business metric, not on usage.[^tnw] Vertical AI apps such as Harvey sell top-down to a concentrated list of large firms.[^harvey]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| ServiceNow | Global direct sales plus resellers; three-year contracts | 603 customers above $5M ACV (2025); renewal rate 98% | [^now] |
| Toast | Local in-market consultative sales by size, type and geography | About 164,000 locations (+22%, 2025) | [^toast] |
| Atlassian | Field and solution sales expand large enterprises | 57,334 customers above $10k Cloud ARR (Jun 2026) | [^team] |
| Snowflake | Direct sales to executives on top of self-service | 790 Forbes Global 2000 customers, about 43% of fiscal 2026 revenue | [^snow10k] |
| OpenAI (AI lab) | Forward-deployed engineers on large accounts | Team of 39, planned 52, by end-2025; projects worth tens of millions to low billions | [^bi] |
| Harvey (vertical AI) | Top-down sales to law firms and in-house teams | 80% of Am Law 100 firms (Sep 2026, company figure) | [^harvey] |

## What good looks like

- **Territories:** teams are cut by customer size, type and geography, as Toast's acquisition team is.[^toast]
- **Pipeline:** 6–8 buyer-verified stages with full MEDDPICC.[^gitlab][^gongbant] Paper process, legal, security and close-plan fields are required.[^gitlab]
- **Planning and pay:** annual quotas come from account plans.[^cichelli] 2–3 AEs per SE is most common in one small survey.[^naase] Accelerators are checked, because long cycles let sellers time deals into a better-paying period.[^larkin]
- **Forecasting:** a weekly forecast call with commit, most-likely and stretch numbers, plus questions on each leader's 3–4 biggest deals, as Snowflake's former CRO ran it (one CRO's account).[^degnan]
- **Benchmarks to check against:** median AE ramp was 6.2 months, quota $960,000 and OTE $200,000 across 158 B2B companies in 2026; 48% of AEs were at quota.[^bridgeae] Cycles for $100k+ deals ran up to about 24 weeks, against a 19-week average, in one 2026 investor survey.[^iconiq26]
- **By company type:** compared with [inside sales](inside-sales.md), ramp is longer: Vanta's CRO puts enterprise seller ramp at 6–12 months even with a known playbook.[^vanta] Capacity counts accounts, not leads: one investor's rule of thumb puts $100M ARR at about 1,000 customers paying $100K+ for field sales, against 10,000 at $10K+ for inside sales.[^janz] Enterprise platforms (ServiceNow) track large-ACV counts; vertical companies (Toast) run local teams; AI labs (OpenAI) pair sellers with forward-deployed engineers.[^now][^toast][^bi]

### Evidence gaps

- No source gives field-only ramp, quota or win-rate figures separate from inside sales.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^cichelli]: Cichelli, "Sales quotas: friend or foe?", WorldatWork, 2022-04-21.
[^gitlab]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^gongbant]: Costet, "BANT", Gong blog, 2022-09-19.
[^larkin]: Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 (abstract).
[^naase]: NAASE, "Sales Engineering Signals 2025", 2026-02-17.
[^toast]: Toast, 10-K for 2025, filed 2026-02-18.
[^team]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^now]: ServiceNow, 10-K for fiscal 2025.
[^snow10k]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^consensus]: Consensus, "2026 Sales engineering compensation and workload report", vendor survey, 2026-04-29.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^iconiq26]: ICONIQ, "State of go-to-market 2026", undated.
[^ebsta]: Ebsta and Pavilion, "GTM benchmarks 2025", vendor dataset, 2025.
[^bi]: Business Insider, interview on OpenAI's forward-deployed engineering team, 2025-11-28.
[^tnw]: The Next Web, interview with OpenAI's Colin Jarvis, 2026-09-23.
[^degnan]: First Round, interview with Chris Degnan on scaling Snowflake's sales, 2026-02-26.
[^vanta]: First Round, interview with Stevie Case, CRO of Vanta, 2026-02-19.
[^janz]: Janz, "Five ways to build a $100 million business", The Angel VC, 2014-10-05.
[^harvey]: Harvey, "Harvey raises $550M at a $15.5B valuation", company announcement, 2026-09-09.
