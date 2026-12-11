---
type: Segment
title: "Hybrid motion"
description: "More than one motion at once, for example self-serve plus sales-assisted."
status: stable
tags: [segment, motion]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: datadog, resource: /sources/datadog-s1-2019.md }
  - { id: zoom, resource: /sources/zoom-s1-2019.md }
  - { id: echai, resource: /sources/echai-hybrid-comp.md }
  - { id: team, resource: /sources/atlassian-10k-fy2026.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: mdb10q, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: snow10k, resource: /sources/snowflake-10k-fy2026.md }
  - { id: ramp, resource: /sources/ramp-60b-2026.md }
  - { id: zm10k, resource: /sources/zm-10k-fy2026.md }
  - { id: openai, resource: /sources/openai-1m-businesses-2025.md }
  - { id: openaient, resource: /sources/openai-next-phase-enterprise-2026.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: replit, resource: /sources/techcrunch-replit-2026-05.md }
  - { id: gu, resource: /sources/growth-unhinged-free-to-paid-2026.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: hubs, resource: /sources/hubs-10k-2025.md }
  - { id: verna, resource: /sources/verna-pls-guide-2023.md }
---

# Hybrid motion

## Definition

Working definition: More than one motion at once, for example self-serve plus sales-assisted.[^unsourced]

## How practice differs

- Hybrid companies usually keep one base of accounts with several lanes: self-serve, inside sales,
  enterprise sales, and expansion. Datadog's and Zoom's IPO filings both describe this.[^datadog][^zoom]
- The lifecycle has to say how product signals join it, who owns accounts that already pay, and how
  reps are credited. See [Lead lifecycle](../connective/lead-lifecycle.md), section "Hybrid:
  self-serve and sales together".
- The lines between lanes are usually set by account size or spend. See
  [ICP, segmentation and territories](../connective/icp-segmentation-territories.md).
- **Billing differs by lane:** MongoDB bills self-serve cloud customers monthly in arrears on usage, while customers sold by its sales force usually sign annual contracts.[^mdb10q] It even annualises ARR differently: 30 days of usage for self-serve, 90 days for direct.[^mdb10q]
- **Who each lane serves:** Snowflake's 10-K says analysts, engineers and developers engage through self-service, executives through direct sales, and many organisations start with a self-service trial.[^snow10k] Atlassian uses word of mouth and low-touch demand for trial and first expansion, then field sales, solution sales and channel partners for large enterprises; its 10-K notes enterprise sales brings longer cycles and less predictability.[^team]
- **Human touch is common even in self-serve:** 80% of trial products and 70% of freemium products add human touchpoints for enterprise users.[^gu] High-growth companies project about 20% of revenue from self-serve, against about 10% at peers, in one investor survey.[^iconiq26]
- **How AI labs and AI-native apps fit:**
  - **AI labs** run consumer-to-enterprise funnels: OpenAI reported over 800 million weekly ChatGPT users, over 7 million work seats and over 1 million paying business customers in Nov 2025.[^openai] By April 2026 enterprise was over 40% of its revenue, with consultancies and data platforms as partners.[^openaient]
  - **AI-native apps** often add sales late and narrowly.[^gamma] Gamma had no sales team for most of its run to $100M+ ARR; sales began by picking up unanswered team and department inbound, and forward-deployed staff support enterprise (practitioner write-up).[^gamma] Replit's CEO says enterprises such as Zillow and Meta adopted first and then bought enterprise plans.[^replit]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Atlassian | Low-touch flywheel plus enterprise field sales and partners | 57,334 customers above $10k Cloud ARR (Jun 2026); over 90% of fiscal 2026 revenue from accounts that existed a year earlier | [^team] |
| Figma | Self-serve on figma.com plus direct sales for set-up, upgrades and expansion | Net dollar retention 136% (2025); revenue up 41% | [^figma] |
| MongoDB | Self-serve cloud billed in arrears; sales-led annual contracts | 3,080 customers above $100k ARR (Oct 2026) | [^mdb10q] |
| Snowflake | Self-service trials for practitioners, direct sales for executives | 733 customers above $1M trailing product revenue (Jan 2026) | [^snow10k] |
| Ramp | Free self-serve sign-up and demo-led sales from startup to enterprise | Over $2B annualised revenue, 85,000 businesses (2026, company figures) | [^ramp] |
| Zoom | Enterprise sales plus self-serve Online | Enterprise 60.3% and Online 39.7% of fiscal 2026 revenue; Online monthly churn 2.8% | [^zm10k] |
| HubSpot | Freemium plus sales plus Solutions Partners | Net retention 103.5% (2025) | [^hubs] |
| OpenAI (AI lab) | Consumer to work seats to enterprise | Enterprise over 40% of revenue (Apr 2026) | [^openaient] |

## What good looks like

- **Lanes:** one account base with self-serve, inside sales and enterprise tiers.[^datadog] Accounts route to sales on a written product-qualified score; one practitioner's example sends accounts scoring 80+ out of 100, recomputed daily, to sales.[^verna] Each lane has its own billing and ARR rule, written down, as MongoDB discloses.[^mdb10q]
- **Ownership:** customer success owns renewals and expansion for paying accounts.[^datadog]
- **Pay:** a rep is credited for self-serve revenue only where they played a part, with quota sized to include it, and a sample of self-serve closures is audited each quarter.[^echai]
- **Reporting:** revenue share and retention are reported per lane, as Zoom reports Enterprise and Online separately.[^zm10k] Customers above a spend tier are tracked to show the sales lane is working.[^team][^snow10k]
- **By company type:** data infrastructure (Snowflake, MongoDB) splits lanes by buyer and billing; collaboration tools (Atlassian, Figma) by account size; AI labs (OpenAI) by consumer, seat and enterprise tiers.[^snow10k][^mdb10q][^team][^figma][^openai]

### Evidence gaps

- No source gives benchmarks for routing thresholds between lanes or for forecast error by lane.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^datadog]: Datadog, S-1, 2019.
[^zoom]: Zoom Video Communications, S-1, 2019-03-22.
[^echai]: eChai, "How do the best companies pay reps in a hybrid or product-led motion", undated.
[^team]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^figma]: Figma, 10-K for 2025, filed 2026-02-18.
[^mdb10q]: MongoDB, 10-Q for the quarter to 31 October 2026, filed 2026-12-01.
[^snow10k]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^ramp]: Ramp, "Ramp at $60B: the end of the beginning", company post, 2026-10-15.
[^zm10k]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^openai]: OpenAI, "1 million businesses putting AI to work", 2025-11-05.
[^openaient]: OpenAI, "The next phase of enterprise AI", 2026-04-08.
[^gamma]: SaaStr, "Gamma's CEO: why getting to $100M ARR without a sales team worked", undated.
[^replit]: TechCrunch, interview with Replit's CEO, 2026-05-01.
[^gu]: Growth Unhinged, "A new look at free-to-paid conversion", 2026-02-04.
[^iconiq26]: ICONIQ, "State of go-to-market 2026", undated.
[^verna]: Verna, "B2B product-led sales guide", 2023-04-14.
[^hubs]: HubSpot, 10-K for 2025, filed 2026-02-11.
