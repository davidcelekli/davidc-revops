---
type: Segment
title: "Inside sales"
description: "Reps sell remotely by phone, video and email."
status: stable
tags: [segment, motion]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: ramp, resource: /sources/pocus-ramp-megan-yen-2024.md }
  - { id: vercel, resource: /sources/saastr-vercel-coo.md }
  - { id: clayanth, resource: /sources/clay-anthropic-case-study.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: gustate, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: eleven, resource: /sources/techcrunch-11x-2025.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: hbr, resource: /sources/hbr-2011-short-life-online-leads.md }
  - { id: mit, resource: /sources/insidesales-mit-lead-response-2007.md }
  - { id: pedowitz, resource: /sources/pedowitz-sla-guide.md }
  - { id: frgtm, resource: /sources/firstround-gtm-questions-2023.md }
---

# Inside sales

## Definition

Working definition: Reps sell remotely by phone, video and email.[^unsourced]

## How practice differs

- **SDR and AE ratios:** the average is one SDR to 2.4 AEs, and the most common set-up is one to two (31% of companies), across 351 B2B companies in 2025.[^bridgesdr] 82% of SDRs are aligned to AE territories.[^bridgesdr]
- **Activity and output:** SDRs logged 112 activities and 4.1 quality conversations a day, and generated $3.78M of pipeline each a year, up from $2.83M in 2022 as deal sizes grew.[^bridgesdr]
- **Human outbound still works at scale:** Rippling built a 150-person outbound SDR team in about 18 months; human-led outbound converted 3–7% against 0.5–1% for programmatic outbound, and outbound drives over half of revenue (practitioner write-up).[^rippling] Ramp's first repeatable channel was cold email.[^ramp]
- **Roles are merging:** 45–46% of businesses moved to full-cycle sellers who prospect, close and grow accounts.[^ebsta] 38% of AEs own renewal or expansion, nearly double 2024, most of all below $25,000 average deal size.[^bridgeae]
- **AI agents in the inside-sales seat:** Vercel moved inbound qualification from 10 people to 1 (US) with a lead agent that costs under $5,000 a year to run, after six weeks in shadow mode (self-reported by its COO).[^vercel] Anthropic enriches all inbound leads automatically and uses Claude to generate scoring fields (vendor case study).[^clayanth] Practitioners say AI SDRs have not lived up to early hype.[^gustate] An employee of one AI SDR vendor told TechCrunch it counted contracts still inside a three-month break clause as ARR; the vendor said it reports contracted ARR.[^eleven]
- **How AI-native apps fit:** some AI-native apps add inside sales only to pick up inbound demand.[^gamma] Gamma's sales began by handling unanswered team and department inbound, split between humans and AI agents.[^gamma]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Rippling | Human-led outbound SDR team | 150 SDRs in about 18 months; 1,300 outbound demos in one month | [^rippling] |
| Ramp (early) | Cold email first | Customers converted within 30 days of a meeting; 5 sellers, no marketing | [^ramp] |
| Vercel | AI lead agent for inbound qualification | 10 people to 1 (US); under $5,000 a year to run; SDR quotas rose 30% after automating 30 workflows (self-reported) | [^vercel] |
| Anthropic (AI lab) | Inbound from form, API and clouds, auto-enriched and scored | Opportunity upserts cut from 3–4 hours to about 10 minutes (vendor case study) | [^clayanth] |
| Gamma (AI-native) | Inbound handled by humans and AI agents | $100M+ ARR with about 50 staff | [^gamma] |

## What good looks like

- **Leads:** every inbound lead gets a first touch within a written SLA. One vendor template sets 15 minutes for hot leads and 2 business hours for the rest.[^pedowitz]
- **Forecasting:** sellers submit commit and best-case numbers before a weekly meeting, and a monthly forecast is built from stage conversion, cycle length and deal value.[^frgtm]
- **Benchmarks to check against:**
  - SDR ramp about 3 months, tenure 1.9 years, median attrition 40%, and 60% of SDRs at quota (2025 survey of 351 companies).[^bridgesdr]
  - Median SDR quota of 10 held first meetings a month, or 6 converted to stage 1; OTE $80,000 at a 68:32 base-to-variable split.[^bridgesdr]
  - AE ramp 6.2 months and 48% of AEs at quota across 158 B2B companies in 2026.[^bridgeae]
- **By company type:** compared with [field sales](field-sales.md), response speed matters most. Firms that tried to reach a web lead within an hour were nearly seven times as likely to qualify it as those that waited longer, in an HBR study.[^hbr] In an older vendor study, contact odds at 30 minutes were 100 times lower than at 5 minutes.[^mit] Multi-product scale-ups (Rippling) run large human outbound teams; developer-led companies (Vercel) automate inbound qualification with an agent.[^rippling][^vercel]

### Evidence gaps

- No independent, controlled measurement of AI SDR results was found; all figures are self-reported or disputed.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^rippling]: SaaStr, "The revenue playbook: Rippling's top 3 growth tactics at scale", undated.
[^ramp]: Pocus, "Scaling go-to-market: lessons from building a revenue engine at Ramp", 2024-02-27.
[^vercel]: SaaStr, "Top 5 learnings from Vercel's COO", 2026 (self-reported results).
[^clayanth]: Clay, "How Anthropic 3x'd enrichment coverage with Clay", vendor case study, undated.
[^ebsta]: Ebsta and Pavilion, "GTM benchmarks 2025", vendor dataset, 2025.
[^gustate]: Growth Unhinged, "2026 State of B2B GTM report", survey, 2026-10-14.
[^eleven]: TechCrunch, "a16z- and Benchmark-backed 11x has been claiming customers it doesn't have", 2025-03-24.
[^hbr]: Oldroyd, McElheran and Elkington, "The short life of online sales leads", Harvard Business Review, 2011-03 (one author ran a sales-software vendor).
[^mit]: InsideSales.com and MIT, "Lead response management study" (summary), vendor, 2007-10.
[^pedowitz]: Pedowitz Group, "What SLAs should exist between sales and marketing", vendor, undated.
[^frgtm]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^gamma]: SaaStr, "Gamma's CEO: why getting to $100M ARR without a sales team worked", undated.
