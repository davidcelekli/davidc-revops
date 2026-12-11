---
type: Segment
title: "Vertical SaaS"
description: "Market focus axis: software built for one industry, often bundled with payments or other financial products, and priced on that industry's own unit of value."
status: stable
tags: [segment, market-focus]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: toast, resource: /sources/toast-10k-fy25.md }
  - { id: procore, resource: /sources/procore-10k-fy25.md }
  - { id: veeva, resource: /sources/veeva-10k-fy26.md }
  - { id: a16zvert, resource: /sources/a16z-vertical-saas-ai-inside.md }
  - { id: harvey, resource: /sources/harvey-550m-2026.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
---

# Vertical SaaS

## Definition

Working definition: the company builds software for one industry, such as restaurants, construction, life sciences or law, and sells it only to that industry. It often adds payments or other financial products and prices on a unit that industry already uses.[^unsourced] It is one of two values on the market-focus axis, with [Horizontal SaaS](horizontal-saas.md).

## How practice differs

- **ICP and territories:** the ICP is one industry, so territories split by customer size, type and place rather than by industry.[^toast] Toast organises its acquisition team by customer size (locations per customer), type and geography.[^toast]
- **Motion:** Toast pairs a high-volume marketing engine with local, consultative in-market sales teams.[^toast] Vertical AI can go top-down into a concentrated buyer list instead: Harvey reports use at 80% of Am Law 100 firms.[^harvey]
- **Pricing and revenue lines:** price on the industry's unit of value.[^procore] Procore prices on the number and mix of products plus the annual construction volume run on the platform.[^procore] Fintech attach changes the revenue mix: a16z says over 80% of Toast's revenue came from fintech products, and that fintech can raise revenue per customer 2–5x.[^a16zvert] So the forecast needs a payments-volume line as well as subscription, as Toast reports payments volume beside ARR.[^toast]
- **Services:** some vertical leaders keep a large services line.[^veeva] Professional services and other were 16% of Veeva's fiscal 2026 revenue.[^veeva]
- **Cycle and retention:** sales cycles for vertical SaaS ran about 23 weeks, then 27, then 23 across three periods in one investor survey, close to horizontal SaaS.[^iconiq25] Retention differs only slightly between vertical and horizontal products in a survey of over 1,000 private companies.[^saascap]
- **How AI-native apps fit:** a16z expects AI to add a further 2–10x to vertical SaaS take rates by turning labour into software.[^a16zvert] Its basis is about $313B of US software spend against $10.5T of labour spend in 2022.[^a16zvert] Vertical AI apps that automate complex workflows often use forward-deployed engineers to get there.[^a16zsvc]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Toast (restaurants) | Software plus payments; marketing engine plus local in-market sales, team organised by customer size, type and geography | ARR $2,047M at end-2025 (+26%); payments volume (GPV) $195.1B (+23%); about 164,000 locations (+22%) | [^toast] |
| Toast (a16z view) | Fintech-led revenue | Over 80% of revenue from fintech products, at $1.5B ARR (Sep 2024) | [^a16zvert] |
| Procore (construction) | Priced on products plus annual construction volume on the platform | Gross retention 95% (2025), 94% (2024), 95% (2023) | [^procore] |
| Veeva (life sciences) | Subscription plus a large services line | 1,552 customers; subscription 84% and services and other 16% of fiscal 2026 revenue | [^veeva] |
| Harvey (legal AI) | Top-down into law firms, in-house legal and professional services | 80% of Am Law 100 firms; in-house teams at five of the Fortune 10 (Sep 2026, company figures) | [^harvey] |

## What good looks like

- **ICP:** one written industry ICP, with segments and territories cut by customer size, type and geography, as Toast does.[^toast]
- **Pricing:** price tracks the industry's own unit (construction volume at Procore; payments volume and locations at Toast), and each unit is a field the forecast can use.[^procore][^toast]
- **Revenue lines:** subscription, payments and services are forecast and reported as separate lines, because fintech can be most of revenue; Toast reports ARR and payments volume apart, and Veeva splits subscription from services.[^a16zvert][^toast][^veeva]
- **Retention:** gross retention around 95% is achievable for a vertical system of work; Procore reported 94–95% over three years.[^procore] Do not expect a vertical premium over horizontal peers by default: a large private survey found only minor differences.[^saascap]
- **By company type:** a payments-led vertical (Toast) tracks locations and payments volume; a construction platform (Procore) tracks contracted volume and gross retention; a life-sciences vendor (Veeva) carries services at about a sixth of revenue; a vertical AI app (Harvey) tracks penetration of a named buyer list.[^toast][^procore][^veeva][^harvey]

### Evidence gaps

- No source gives vertical-SaaS win rates, ramp or quota benchmarks.
- No source shows how vertical companies credit sellers for payments volume.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^toast]: Toast, 10-K for 2025, filed 2026-02-18.
[^procore]: Procore Technologies, 10-K for 2025, filed 2026-02-24.
[^veeva]: Veeva Systems, 10-K for the year to 31 January 2026, filed 2026-03-20.
[^a16zvert]: Andreessen Horowitz, "Vertical SaaS: now with AI inside", 2024-09-20.
[^harvey]: Harvey, "Harvey raises $550M at a $15.5B valuation", company announcement, 2026-09-09.
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", survey, 2025-09.
[^iconiq25]: SaaStr, "GTM in the age of AI: top 10 learnings from ICONIQ's 2025 B2B SaaS report" (secondary write-up of an investor survey), undated.
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
