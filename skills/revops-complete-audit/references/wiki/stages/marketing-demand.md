---
type: Stage
title: Marketing and demand
description: "Layer 1 hub for marketing and demand: who the company sells to, how demand is created, scored, routed and turned into opportunities sales accepts."
status: stable
x-revops-order: 1
tags: [stage, marketing, sdr, lead-lifecycle, icp]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: visionary, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: saascap, resource: /sources/saas-capital-spending-2026.md }
  - { id: hbr, resource: /sources/hbr-2011-short-life-online-leads.md }
  - { id: bridge, resource: /sources/bridge-group-sdr-2025.md }
  - { id: zs, resource: /sources/sellingpower-zs-territory-balance.md }
  - { id: gu, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: kazanjy, resource: /sources/lenny-kazanjy-founder-led-2022.md }
  - { id: gartner, resource: /sources/gartner-cmo-spend-2025-martech.md }
  - { id: aleph, resource: /sources/aleph-benchmarkit-cac-2026.md }
  - { id: wbd, resource: /sources/wbd-sales-team-pods.md }
  - { id: gitsla, resource: /sources/gitlab-sales-development-sla.md }
  - { id: fw2021, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: pql, resource: /sources/productled-pql.md }
  - { id: f2p, resource: /sources/growth-unhinged-free-to-paid-2026.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: atl, resource: /sources/atlassian-10k-fy2026.md }
  - { id: dd25, resource: /sources/datadog-10k-2025.md }
  - { id: lenny, resource: /sources/lenny-poyar-free-to-paid-2023.md }
  - { id: decibel, resource: /sources/decibel-technical-bdrs.md }
  - { id: hubs, resource: /sources/hubs-10k-2025.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: vercel, resource: /sources/saastr-vercel-coo.md }
  - { id: tunguz, resource: /sources/tunguz-vercel-lead-agent-2025.md }
  - { id: gitmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: vanta, resource: /sources/firstround-case-vanta-2026.md }
  - { id: pedguide, resource: /sources/pedowitz-sla-guide.md }
  - { id: iconiqgtm, resource: /sources/iconiq-gtm-2026.md }
---

# Marketing and demand

## Summary

This stage covers everything before an account executive (AE) accepts an opportunity: who the company sells to (the ideal customer profile, or ICP), how marketing creates demand, how leads move through written stages, and how business development (SDR/BDR) turns interest into qualified meetings. It is the first of six stages; the next is [Sales and deal execution](sales-deal-execution.md).

What good looks like across the stage:

- **The ICP is CRM data, not a slide.** In one vendor survey, companies with formal ICP scoring converted MQLs to sales-qualified leads at 21.4% against 9.8% without, a correlation.[^visionary]
- **Marketing is judged on pipeline quality.** Sales accepts roughly 70% or more of marketing qualified leads (MQLs) in operator practice;[^operator] private B2B SaaS spent a median 8% of ARR on marketing in 2026.[^saascap]
- **Response is tiered by intent.** Leads tried within an hour were nearly seven times as likely to qualify as those tried an hour later (2011 research).[^hbr]
- **SDR credit counts meetings the AE converts,** and headcount comes from a capacity plan that includes ramp and attrition.[^bridge][^operator]
- **Territories are balanced on potential:** one consultancy found 56% of the territories it studied 15% or more out of balance.[^zs]

The main failures are undefined lifecycle stages, slow lead response, marketing measured on lead volume, and an ICP nobody can query. Marketing operations, sales operations and the RevOps leader usually share ownership; lead stages and lead SLAs live on [Lead lifecycle](../connective/lead-lifecycle.md).

## Areas and topics in this stage

- [Marketing](../areas/marketing.md): how much to spend, which channels, how pipeline credit is recorded and how product sign-ups become sales signals.
- [Business development (SDR/BDR)](../areas/sdr-bdr.md): how inbound and outbound interest become meetings an AE accepts, how SDRs are paid and sized, and how to test AI SDRs.
- [ICP, segmentation and territories](../connective/icp-segmentation-territories.md): who to sell to, how to split the market into segments, and how accounts are divided among people.
- [Lead lifecycle](../connective/lead-lifecycle.md): the home of lead stage definitions, scoring, routing, recycling and lead SLAs.

## What good looks like

**Early-stage companies.** Founder-led selling is the main motion for 44% of companies under $1M ARR in one 2026 survey.[^gu] The founder and a couple of sellers show repeatable conversion before SDRs are hired.[^kazanjy] Budget is not set from large-enterprise benchmarks: the best-known one samples mostly companies with over $1B revenue.[^gartner] Simple A/B/C fit tiers and same-day follow-up beat predictive scoring built on a handful of closed deals (operator practice).[^operator]

**SMB, mid-market and enterprise.** Payback is read by contract size: median CAC payback was 16 months in one vendor dataset, 11 months under $5K ACV and 22 months at $50–100K.[^aleph] Product-led entry leads deals under $5K (35%), inbound and outbound lead the $5–50K band, and outbound, inbound and account-based marketing lead deals over $50K, in one 2026 survey.[^gu] In mid-market inside sales, the classic pod is about one SDR to 2–2.4 AEs, with written handoff criteria;[^bridge][^wbd] one public company answers new MQLs within 2 working hours.[^gitsla] In enterprise, the lifecycle tracks buying groups and accounts, not single leads.[^fw2021] Below about $25K average deal size, roles consolidate and a separate SDR layer is less common.[^bridgeae]

**Product-led and hybrid companies.** The product is the first channel. A product qualified lead (PQL) passes fit, value and intent tests before sales sees it;[^pql] median free-to-paid conversion within six months was 8% in a 2026 survey of 200 products.[^f2p] SDRs work accounts past product-usage thresholds rather than calling every sign-up.[^posthog] Atlassian, a self-serve-first platform, earned over 90% of FY2026 revenue from accounts that existed a year earlier, so demand plans cover the installed base, not only new logos.[^atl]

**Usage-based, API and data products.** Consumption is the buying signal: customers expand self-serve first, as at Datadog.[^dd25] Developer tools convert free-to-paid at about half the rate of other products, so they are judged against their own benchmark,[^lenny] and technical BDRs are measured on moving developers toward production use, not on contact attempts.[^decibel]

**Partner and channel.** Partners are measured as a source: at HubSpot, partner-involved customers were about 25% of customers and 49% of revenue.[^hubs]

**AI-native companies and AI in the motion.** Gamma, an AI-native product, began selling by answering inbound from teams.[^gamma] Vercel ran its AI lead agent in shadow mode for six weeks against a human baseline before letting it act; all AI SDR results found so far are self-reported.[^vercel][^tunguz]

**Across all types.** A lead source is required on import and automation changes go through change control, so pipeline credit is recorded once.[^gitmops] Channels are compared on win rate, contract value and cycle, not lead count (vendor data).[^ebsta] Vanta's CRO hired the wrong seller profiles for 6–8 months because no data separated kinds of demand.[^vanta]

## Key metrics

| Metric | What it tells you | Headline benchmark |
|---|---|---|
| [Marketing spend ratio](../metrics/marketing-spend-ratio.md) | Whether spend is in line with similar companies | Median 8% of ARR, private B2B SaaS, 2026[^saascap] |
| [CAC payback period](../metrics/cac-payback-period.md) | How long new customers take to repay what they cost to win | Median 16 months (vendor dataset)[^aleph] |
| [MQL acceptance rate](../metrics/mql-acceptance-rate.md) | Whether marketing's leads are ones sales wants | 70–90% target in one consultancy template[^pedguide] |
| [Lead stage conversion rate](../metrics/lead-stage-conversion-rate.md) | Where leads stall between stages | MQL to SQL 18.7% with documented handoff criteria against 11.2% without (agency client data)[^visionary] |
| [Time to first touch](../metrics/time-to-first-touch.md) | Whether hand-raisers are answered while they are interested | Within an hour: nearly 7 times as likely to qualify (2011 research)[^hbr] |
| [SDR meeting conversion rate](../metrics/sdr-meeting-conversion-rate.md) | Whether SDR meetings become real opportunities | Median quota 10 meetings held or 6 converted a month (2025 survey)[^bridge] |
| [Pipeline per SDR](../metrics/pipeline-per-sdr.md) | SDR productivity in pipeline value | Median $3.78M a year (2025 survey)[^bridge] |
| [Sourced pipeline share](../metrics/sourced-pipeline-share.md) | Which team or channel created the pipeline | Marketing-generated 15–20% of pipeline at high-growth B2B software companies (investor survey)[^iconiqgtm] |
| [Territory potential balance](../metrics/territory-potential-balance.md) | Whether territories give sellers a fair chance | 56% of studied territories 15% or more out of balance[^zs] |

## Top failure modes

- [Undefined lifecycle stages](../failure-modes/undefined-lifecycle-stages.md): MQL means something different to each team, so nothing reconciles.
- [Slow or untiered lead response](../failure-modes/slow-untiered-lead-response.md): hand-raisers wait in the same queue as content downloads.
- [Marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md): volume rises while accepted pipeline does not.
- [ICP not usable in data](../failure-modes/icp-not-in-data.md): the ICP can't drive scoring, routing or territories.
- [SDR handoff without agreed criteria](../failure-modes/sdr-handoff-without-criteria.md): meetings are held but AEs reject them.
- [Stale scoring model](../failure-modes/stale-scoring-model.md): scores no longer predict closed-won deals.
- [Leads at owned accounts misrouted](../failure-modes/owned-account-leads-misrouted.md): customers' new requests go to SDRs instead of their AE or CSM.
- [Self-serve and sales run as separate funnels](../failure-modes/self-serve-and-sales-split.md): product signals never reach the account's rep.

## Handoffs in and out

Each handoff is defined on the area page it leaves; the full index is on [Handoffs](../connective/handoffs.md#index-of-handoffs-defined-on-area-pages), which also holds service levels and breach tracking.

| Code | Direction | Crosses the stage boundary? | Defined on |
|---|---|---|---|
| MKT-H01 | Marketing → business development | Inside the stage | [Marketing](../areas/marketing.md#handoffs) |
| SDR-H02 | Business development → marketing (recycle and feedback) | Inside the stage | [SDR/BDR](../areas/sdr-bdr.md#handoffs) |
| MKT-H02 | Marketing → sales (direct to AE) | Out, to Sales and deal execution | [Marketing](../areas/marketing.md#handoffs) |
| SDR-H01 | Business development → sales (accepted opportunity) | Out, to Sales and deal execution | [SDR/BDR](../areas/sdr-bdr.md#handoffs) |
| MKT-H03 | Marketing → customer success (expansion interest at an existing customer) | Out, to Delivery and customer success | [Marketing](../areas/marketing.md#handoffs) |
| SAL-H05 | Sales → SDR/BDR or marketing nurture (rejected or recycled) | In, from Sales and deal execution | [Sales](../areas/sales.md#handoffs) |

The rules that sit on top of these handoffs (who works a lead at an owned account, acceptance deadlines, recycling) live on [Lead lifecycle](../connective/lead-lifecycle.md).

## Go deeper

- **Additional cases.** [eBay: Paid-search incrementality](../cases/public-ebay-paid-search.md), [Honeycomb: Co-sell registration and partner credit](../cases/public-honeycomb-partner-registration.md), [Shopify Inbox: Buyer signals and response guardrails](../cases/public-shopify-inbox-buyer-signals.md).
- **Templates:** [Lead and account routing rules spec](../templates/lead-account-routing-spec.md), [GTM data dictionary](../templates/gtm-data-dictionary.md), [Opportunity stage definitions](../templates/opportunity-stage-definitions.md) for the point where leads become opportunities, [Reference programme policy](../templates/reference-programme-policy.md).
- **Cases:** [Salesforce's first year running AI agents](../cases/public-salesforce-ai-agents-first-year.md), including its SDR agent on dormant leads; [Datadog's land-and-expand model](../cases/public-datadog-land-and-expand.md).
- **Roles:** [Marketing operations](../roles/marketing-operations.md), [Sales operations](../roles/sales-operations.md), [GTM strategy and planning](../roles/gtm-strategy-planning.md), [CRM administrator](../roles/crm-administrator.md), [GTM engineer](../roles/gtm-engineer.md), [RevOps leader](../roles/revops-leader.md).
- **Segments:** [Early-stage](../segments/early-stage.md), [PLG](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md), [Enterprise](../segments/enterprise.md), [Partner channel](../segments/partner-channel.md).
- **Further reading:** [PLG, pricing and packaging](../further-reading.md#plg-pricing-and-packaging); [GTM engineering and AI in GTM](../further-reading.md#gtm-engineering-and-ai-in-gtm); [RevOps craft and operations](../further-reading.md#revops-craft-and-operations).

[^visionary]: Visionary Marketing, "Demand gen funnel benchmarks 2026", April 2026 (vendor client data).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^saascap]: SaaS Capital, "2026 Spending Benchmarks for Private B2B SaaS Companies", 2026-06-10 (survey).
[^hbr]: Oldroyd, McElheran and Elkington, "The Short Life of Online Sales Leads", Harvard Business Review, March 2011.
[^bridge]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06 (survey of 351 companies).
[^zs]: Canaday, "Territorial dominance: perfect balance", Selling Power, 2010, quoting ZS Associates.
[^gu]: Growth Unhinged, "2026 State of B2B GTM", 2026-10-14 (survey of 300 GTM leaders).
[^kazanjy]: Lenny's Podcast, Pete Kazanjy, "Founder-led sales", 2022-12-15 (practitioner).
[^gartner]: MarTech, report on Gartner's 2025 CMO Spend Survey, 2025-05 (survey; read through a secondary report).
[^aleph]: Aleph and Benchmarkit, CAC payback benchmarks, 2026-06-01 (vendor; 198 companies reported payback).
[^wbd]: Winning by Design, "How to build a powerful sales team", undated.
[^gitsla]: GitLab Handbook, sales development response targets, 2026.
[^fw2021]: Forrester, "Forrester debuts next-generation B2B Revenue Waterfall", 2021-05-04.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22 (survey).
[^pql]: ProductLed, "How to define PQLs", 2021-09-02 (vendor).
[^f2p]: Growth Unhinged, ChartMogul and ProductLed, free-to-paid conversion study, 2026-02-04 (200 products).
[^posthog]: PostHog Handbook, sales pages, undated.
[^atl]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^dd25]: Datadog, 10-K for 2025.
[^lenny]: Poyar and Rachitsky, "What is a good free-to-paid conversion rate?", Lenny's Newsletter, 2023-08-01.
[^decibel]: Decibel, "Selling to developers and the role of technical BDRs", undated.
[^hubs]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^gamma]: SaaStr, Gamma at $100M ARR without a sales team, undated.
[^vercel]: SaaStr, "Top 5 learnings from Vercel's COO", 2026.
[^tunguz]: Tunguz, "Vercel's AI sales agents", 2025-11-30 (self-reported).
[^gitmops]: GitLab Handbook, "Marketing operations", modified 2026-11-04.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks" (vendor; 655K opportunities).
[^vanta]: First Round Review, In Depth podcast with Vanta's CRO Stevie Case, 2026-02-19 (self-reported).
[^pedguide]: The Pedowitz Group, "What SLAs should exist between sales and marketing", undated.
[^iconiqgtm]: ICONIQ, "State of Go-to-Market 2026", undated.
