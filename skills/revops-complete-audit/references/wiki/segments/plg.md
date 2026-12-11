---
type: Segment
title: "Product-led growth (PLG)"
description: "Users find, try and often buy the product themselves; sales, if any, follows usage."
status: stable
tags: [segment, motion]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: chartmogul, resource: /sources/chartmogul-conversion-2026.md }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: echai, resource: /sources/echai-hybrid-comp.md }
  - { id: lenny, resource: /sources/lenny-poyar-free-to-paid-2023.md }
  - { id: snowflake, resource: /sources/snowflake-s1-2020.md }
  - { id: gu, resource: /sources/growth-unhinged-free-to-paid-2026.md }
  - { id: openview, resource: /sources/openview-product-benchmarks-2023.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: team, resource: /sources/atlassian-10k-fy2026.md }
  - { id: figmas1, resource: /sources/figma-s1-2025.md }
  - { id: figma10k, resource: /sources/figma-10k-fy25.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: hubs, resource: /sources/hubs-10k-2025.md }
  - { id: zoom, resource: /sources/zm-10k-fy2026.md }
  - { id: sacra, resource: /sources/sacra-cursor-100m-2025.md }
  - { id: cursor, resource: /sources/cursor-series-d-2025.md }
  - { id: lovable100, resource: /sources/techcrunch-lovable-100m-2025.md }
  - { id: lovable400, resource: /sources/techcrunch-lovable-400m-2026.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: replit, resource: /sources/techcrunch-replit-2026-05.md }
  - { id: openai, resource: /sources/openai-1m-businesses-2025.md }
  - { id: cmchurn, resource: /sources/chartmogul-ai-churn-wave.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: a16zret, resource: /sources/a16z-ai-retention-2025.md }
  - { id: plpql, resource: /sources/productled-pql.md }
  - { id: pocuspql, resource: /sources/pocus-pql-guide-2021.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
---

# Product-led growth (PLG)

## Definition

Working definition: Users find, try and often buy the product themselves; sales, if any, follows usage.[^unsourced]

## How practice differs

- **Entry point:** the free trial is the most common entry (57% of 200 B2B products), then freemium (26%), reverse trial (7%), interactive demo (7%) and paid trial (4%).[^gu] Trials that require a credit card convert at about 30%, more than 5x trials that do not.[^gu]
- **Sales comes early, not late:** 47% of PLG companies had a sales team before $1M ARR, and 73% by the $1–5M stage, in a 2023 survey.[^openview] 80% of trial products and 70% of freemium products add human touchpoints for enterprise users.[^gu] Figma began charging in 2017 and hired its first sales rep in 2018.[^figmas1]
- **Signals:** tracking product-qualified leads or accounts was linked to a 61% higher chance of fast growth in the same 2023 survey, and outreach to free sign-ups to +28%.[^openview]
- **Spend tiers:** PLG companies prove land-and-expand by counting customers above a spend line, not logos (see the table).[^team][^figma10k][^ddog10q]
- **Retention:** self-serve customers churn more.[^highalpha][^zoom] Median gross retention was 87% for self-service against 90% for direct sales in one 2025 survey.[^highalpha] Zoom's self-serve Online business churned 2.8% of customers a month in fiscal 2026.[^zoom]
- **How AI-native apps, AI labs and YC startups fit:**
  - **AI-native apps** show very fast PLG growth, but most figures are company claims or estimates.[^cursor][^lovable400][^sacra] Cursor passed $1B annualised revenue by Nov 2025 with over 300 staff (company figures).[^cursor] Lovable went from $100M to $400M ARR between Jul 2025 and Feb 2026 with 146 staff (company figures via TechCrunch).[^lovable400] Gamma passed $100M ARR with about 50 staff and no sales team for most of the run (practitioner write-up).[^gamma]
  - AI-native products convert trials faster at scale: 56% trial-to-paid at $100M+ ARR against 32% for traditional SaaS in one investor survey.[^iconiq25] Free trial is the main entry for 43% of AI-native products against 61% of SaaS.[^gu]
  - Retention for low-priced AI-native self-serve is weak: median gross retention 23% under $50 a month against 70% above $250 (vendor billing data).[^cmchurn] Measure cohorts from month 3, after early "tourists" leave.[^a16zret]
  - **AI labs** run a consumer-scale version: OpenAI had over 800 million weekly ChatGPT users, over 7 million ChatGPT for Work seats and over 1 million paying business customers in Nov 2025.[^openai]
  - **YC and seed startups:** see [Early-stage](early-stage.md) for when the first seller is hired.

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Atlassian | Word-of-mouth flywheel; sales team expands large enterprises | 57,334 customers above $10k Cloud ARR at Jun 2026 (45,842 in 2024) | [^team] |
| Figma | Product virality; self-serve plus direct sales | Net dollar retention 136% (2025); 13,861 customers above $10k ARR, 1,405 above $100k | [^figma10k] |
| Figma at IPO | Expansion headroom | 78% of the Forbes Global 2000 used Figma, but only 24% spent over $100k ARR | [^figmas1] |
| Datadog | Land-and-expand; customers expand self-service | About 4,860 customers above $100k ARR held 91% of ARR (Sep 2026) | [^ddog10q] |
| HubSpot | Freemium, then paid Hubs; low-touch in-product purchases | Net retention 103.5% (2025) | [^hubs] |
| Zoom Online | Self-serve plan | Average monthly churn 2.8% (fiscal 2026); 74.9% of Online MRR from customers with 16+ months' tenure | [^zoom] |
| Cursor (AI-native) | Bottom-up developer adoption | About $100M ARR at end-2024, about 12 months from $1M; about $276 average ACV (Sacra estimate) | [^sacra] |
| Lovable (AI-native) | Prosumer PLG, Business tier with self-serve SSO to move upmarket | $100M ARR with 45 staff (Jul 2025); lost $1.5M ARR in one day after a tier change | [^lovable100] |
| Replit (AI-native) | Mostly inbound and product-led; enterprises adopt, then buy | CEO says net retention reaches 300% in some cases (unaudited executive claim) | [^replit] |

## What good looks like

- **Leads:** a PQL meets fit, value (reached activation) and intent tests, and PQLs from existing customers go to customer success, not sales.[^plpql][^pocuspql] Usage-based signals are tracked, which one survey linked to faster growth.[^openview]
- **Pipeline:** sales leads come from automated product and billing thresholds, with a realistic path to a set annual spend ($20,000 at PostHog), not from every signup.[^posthog]
- **Conversion:** free-to-paid conversion is measured on cohorts and kept apart from sales win rates.[^lenny][^chartmogul] Median free-to-paid within 6 months was 8% across 200 B2B products, and the top fifth converted at 10x the bottom fifth; credit-card trials reached about 30%.[^gu] Trial or POC-to-paid ran about 50% in 2026 in one investor survey.[^iconiq26]
- **Quotas and credit:** quota includes self-serve revenue in assigned accounts, credited only where the seller was involved, within a set window.[^echai]
- **Retention:** self-serve churn is reported monthly and apart from sales-led retention, as Zoom does.[^zoom] For AI-native products, gross and net retention are reported by price band.[^cmchurn]
- **By company type:** once a sales team is added ([hybrid motion](hybrid-motion.md)), accounts move to sellers when they cross a spend threshold. Public filings track customers above such a spend line.[^datadog][^snowflake] Atlassian uses $10k Cloud ARR, Datadog $100k ARR.[^team][^ddog10q] AI-native PLG companies (Cursor, Lovable, Gamma) run very small teams relative to revenue, by company figures and estimates.[^cursor][^lovable400][^gamma]

### Evidence gaps

- PQL conversion benchmarks are from 2021–2023 surveys; no recent named-company figure was found.
- No source gives CAC payback for PLG against sales-led companies.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^chartmogul]: ChartMogul, "SaaS conversion report", 2026-03-18.
[^datadog]: Datadog, S-1, 2019.
[^echai]: eChai, "How do the best companies pay reps in a hybrid or product-led motion", undated.
[^lenny]: Poyar and Rachitsky, "What is a good free-to-paid conversion rate?", Lenny's Newsletter, 2023-08-01.
[^plpql]: ProductLed, "How to define PQLs", vendor, 2021-09-02.
[^pocuspql]: Pocus, "Definitive PQL guide, part 3", vendor, 2021-11-04.
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^snowflake]: Snowflake, S-1, 2020.
[^gu]: Growth Unhinged, "A new look at free-to-paid conversion", 2026-02-04 (200 B2B products, with ChartMogul and ProductLed).
[^openview]: OpenView, "2023 Product benchmarks report", survey, 2023.
[^iconiq26]: ICONIQ, "State of go-to-market 2026", undated.
[^iconiq25]: SaaStr, "GTM in the age of AI: top 10 learnings from ICONIQ's 2025 B2B SaaS report" (secondary write-up of an investor survey), undated.
[^team]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^figmas1]: Figma, S-1, 2025.
[^figma10k]: Figma, 10-K for 2025, filed 2026-02-18.
[^ddog10q]: Datadog, 10-Q for the quarter to 30 September 2026, filed 2026-11-04.
[^hubs]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^zoom]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^sacra]: Sacra, "Cursor at $100M ARR", 2025-02-05 (estimate).
[^cursor]: Cursor, Series D announcement, 2025-11-13.
[^lovable100]: TechCrunch, "Eight months in, Swedish unicorn Lovable crosses the $100M ARR milestone", 2025-07-23.
[^lovable400]: TechCrunch, "Lovable says it added $100M in revenue last month alone with just 146 employees", 2026-03-11.
[^gamma]: SaaStr, "Gamma's CEO: why getting to $100M ARR without a sales team worked", undated.
[^replit]: TechCrunch, interview with Replit's CEO, 2026-05-01.
[^openai]: OpenAI, "1 million businesses putting AI to work", 2025-11-05.
[^cmchurn]: ChartMogul, "SaaS retention: the AI churn wave", vendor data, 2025-12-10.
[^highalpha]: High Alpha, "2025 SaaS benchmarks report", survey, 2025.
[^a16zret]: Andreessen Horowitz, "AI retention benchmarks", 2025-09-10.
