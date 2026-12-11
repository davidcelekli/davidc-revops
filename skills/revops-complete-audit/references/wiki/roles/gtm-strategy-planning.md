---
type: Role
title: GTM strategy and planning
description: "What GTM strategy and operations (sales strategy, GTM planning) owns: segmentation, coverage, capacity, territories and quotas. The most prevalent dedicated RevOps role in the evidence."
status: stable
tags: [role, planning]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: alex, resource: /sources/alexander-group-revops-2024.md }
  - { id: glfam, resource: /sources/gitlab-sales-job-families.md }
  - { id: bainrs, resource: /sources/bain-rosetta-stone-2019.md }
  - { id: oai, resource: /sources/openai-gtm-postings-2026.md }
  - { id: anth, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: vercelj, resource: /sources/vercel-postings-2026.md }
  - { id: ramp, resource: /sources/ramp-postings-2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glsops, resource: /sources/gitlab-sales-operations-job-family.md }
  - { id: santa, resource: /sources/usergems-santa-elena-revops.md }
  - { id: clayfn, resource: /sources/clay-gtm-engineering-function-2026.md }
x-revops-relations:
  - { rel: reports_to, to: /roles/revops-leader.md, note: "one Ramp posting sits in Strategic Finance; OpenAI groups these roles under Strategy & Operations" }
---

# GTM strategy and planning

## Summary

GTM strategy and planning (sales strategy, GTM strategy and operations, GTM planning) decides where the revenue team plays and how it is sized: market segmentation, coverage, headcount and capacity, territories and quotas, and the annual plan.[^alex][^glfam]

- **The most prevalent dedicated role:** 91% of large companies have a sales strategy programme manager, and strategy and planning is the activity RevOps most often owns (70%) (survey, mostly over $1B revenue).[^alex]
- **Supported activities:** segmentation, coverage and sizing 68%; headcount, capacity and role design 57%; quota and territory 56%.[^alex]
- **Table stakes:** market opportunity definition, GTM strategy and design, and incentives and goal setting are three of Bain's five foundational capabilities.[^bainrs]
- **Common at AI labs and high-growth software:** one-day job snapshots show several GTM strategy and operations roles at OpenAI and Anthropic; Vercel hires sales strategy and operations; a Ramp GTM operations posting sits in Strategic Finance.[^oai][^anth][^vercelj][^ramp]
- **Missing from the maintainer's six-role hypothesis,** which is the main refinement; see [the hypothesis check](../connective/revops-team-design.md#the-hypothesis-check).

## Responsibilities

- **Segmentation and coverage:** see [ICP, segmentation and territories](../connective/icp-segmentation-territories.md).[^alex]
- **Capacity and headcount planning:** in the operator's team RevOps built the headcount plan bottom-up from seller capacity, ramp and selling hours, and compared it with the top-down plan.[^operator] See [Planning and quotas](../connective/gtm-planning-quotas.md) and [Capacity coverage](../metrics/capacity-coverage.md).
- **Territories and quotas:** one scaled company had quotas loaded on the day the fiscal year flipped and territories done within 3 days, with planning starting at a September offsite for a 1 February fiscal start.[^workato]
- **Business partnering:** one AI lab's family includes strategic planning and a business partner role; another segments the family by commercial, professional services, sales programmes and specialist ops.[^anth][^oai]
- **Pricing and deal strategy** at some companies: deal strategists sit under strategy and operations at one lab, and in Finance at another.[^oai][^anth]

## Skills and tools

- Financial modelling and market sizing; planning tools or spreadsheets.[^unsourced]
- Comp and quota mechanics with Finance and HR.[^glsops]
- Working with leadership on trade-offs; at one public company sales strategy and GTM planning are separate families.[^glfam]

## When to hire

- No source gives a threshold. Early on, the RevOps leader or the CFO does planning.[^santa][^unsourced]
- At large companies the role is near-universal (91%).[^alex]
- Signs it is overdue: quotas set without capacity, territories unbalanced; see [Quota without capacity](../failure-modes/quota-without-capacity.md) and [Unbalanced territories](../failure-modes/unbalanced-territories.md).

## How the role is measured

- [Quota attainment](../metrics/quota-attainment.md) distribution and [Territory potential balance](../metrics/territory-potential-balance.md).
- [Capacity coverage](../metrics/capacity-coverage.md): plan against hiring reality.
- Plan readiness at the fiscal turn.[^workato]

## Variations by company type

- **Public, sales-led:** separate sales strategy and GTM planning families.[^glfam]
- **AI labs:** several roles, segmented by motion and region.[^oai][^anth]
- **Fintech:** in Strategic Finance.[^ramp]
- **Vendor example:** one company keeps forecasting, pipeline targets and sales planning in Finance (vendor).[^clayfn]

[^alex]: Alexander Group, RevOps research report, 2024. 130+ companies, 85% over $1B revenue; self-rated.
[^glfam]: GitLab Handbook, "Sales job families", 2026-03-04.
[^bainrs]: Bain & Company, "The Rosetta Stone of commercial operations", 2019-11-13.
[^oai]: OpenAI careers, GTM operations postings, read 2026-12-11. Postings expire; presence only.
[^anth]: Anthropic careers, GTM operations and systems postings, read 2026-12-11. Postings expire; presence only.
[^vercelj]: Vercel careers, postings, read 2026-12-11. Presence only.
[^ramp]: Ramp careers, postings, read 2026-12-11. Presence only.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^workato]: RevOps FM ep. 36, Cody Guymon (Workato), 2024-06-10. One company, self-reported.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glsops]: GitLab Handbook, "Sales Operations" job family, 2026-10-30.
[^santa]: UserGems podcast, Rosalyn Santa Elena on the first 100 days of RevOps, undated. Practitioner.
[^clayfn]: Clay, "How we built our GTM engineering function", 2026-04-25. Vendor.
