---
type: Segment
title: "Simple deals"
description: "Deal complexity axis: purchases one person can decide, on standard terms, with no formal technical, security or procurement review."
status: stable
tags: [segment, complexity]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: k30, resource: /sources/kellblog-coverage-short-cycles.md }
  - { id: kenough, resource: /sources/kellblog-enough-pipeline.md }
  - { id: gongbant, resource: /sources/gong-bant.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: klue, resource: /sources/klue-win-loss-program.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: fpp3, resource: /sources/hyndman-fpp3-forecast-accuracy.md }
  - { id: gustate, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: gu, resource: /sources/growth-unhinged-free-to-paid-2026.md }
  - { id: ramp, resource: /sources/pocus-ramp-megan-yen-2024.md }
  - { id: sacra, resource: /sources/sacra-cursor-100m-2025.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: intercom, resource: /sources/intercom-pricing-fin.md }
  - { id: zoom, resource: /sources/zm-10k-fy2026.md }
  - { id: hygiene, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: hbrleads, resource: /sources/hbr-2011-short-life-online-leads.md }
---

# Simple deals

## Definition

Working definition: a purchase is simple when one person, or a small team, can decide it on standard terms, without a formal technical evaluation, security review or procurement process. It is one of two values on the deal-complexity axis, with [Complex deals](complex-deal.md).[^unsourced]

## How practice differs

- **Pipeline:** fewer, shorter stages and a light qualification method such as BANT.[^gongbant] Early-stage deals with no recent activity can be closed automatically.[^hygiene]
- **Coverage:** with a cycle of about a month, quarterly coverage means little; measure monthly.[^k30] Reps carry more open deals at once than reps on complex deals.[^kenough]
- **Roles:** below about $25,000 average deal size, AE and customer success roles tend to merge.[^bridgeae]
- **Win/loss:** too many deals to interview every buyer; AI-led interviews or surveys cover the volume.[^klue]
- **Forecasting:** most of the period's deals do not exist yet when it starts, so the forecast is built in layers: open deals, early demand in the funnel and planned demand generation.[^k30]
- **Motion by deal size:** deals under $5,000 are most often led by PLG (35% of respondents), while $5,000–50,000 deals lean on inbound (31%) and outbound (25%), in a 2026 survey.[^gustate]
- **Self-serve buying:** many simple deals close with no seller.[^gu] Trials that require a credit card convert at about 30%, more than 5x trials that do not, across 200 B2B products.[^gu] Outcome-priced AI agents can be bought by the unit with a published price, such as Intercom's $0.99 per resolved outcome.[^intercom]
- **Retention is the weak spot:** contracts under $10,000 ACV are the most challenged for retention in one 2025 survey.[^highalpha] Median gross retention was 90% under $12,000 ACV against 95% above $250,000 in another.[^saascap]
- **How AI-native apps fit:** AI-native self-serve products sell very small deals in very large numbers.[^sacra][^gamma] Cursor's average ACV was about $276 at about $100M ARR (Sacra estimate).[^sacra] Gamma had about 600,000 paying subscribers at about $167 a year each (practitioner write-up).[^gamma]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Ramp (early) | Cold email to a short sales cycle | Customers converted within 30 days of a meeting | [^ramp] |
| Cursor (AI-native) | Individual developers paying $20–40 a month | About 360,000 customers at about $276 average ACV (Sacra estimate) | [^sacra] |
| Gamma (AI-native) | Self-serve subscriptions, no sales team for most of its run | About 600,000 paying subscribers, about $167 a year each | [^gamma] |
| Zoom Online | Self-serve plan | Average monthly churn 2.8% (fiscal 2026) | [^zoom] |

## What good looks like

- **Leads:** first contact is attempted within an hour; in one audit, firms that tried within an hour were nearly seven times as likely to qualify the lead as those that waited longer.[^hbrleads]
- **Pipeline:** 3–5 stages with light qualification such as BANT.[^gongbant] Stale early-stage deals close automatically on last-activity date.[^hygiene]
- **Coverage:** coverage is measured monthly on short cycles, and reps carry more open deals than on complex deals.[^k30][^kenough]
- **Roles and win/loss:** below about $25,000 deals, AE and CSM roles may merge.[^bridgeae] Surveys or AI-led interviews cover loss reasons at volume.[^klue]
- **Forecasting:** a weekly team number from history and stage conversion, with error checked against a simple benchmark.[^fpp3]
- **Benchmarks to check against:**
  - Median free-to-paid conversion within 6 months was 8% across 200 B2B products; credit-card trials reached about 30%.[^gu]
  - Expansion deals closed in 52 days on average against 91 for new business, and won 45% of the time against 19%, in one vendor dataset.[^ebsta]
  - For ACV under $10,000, a 2025 survey found the weakest retention, so gross retention at that price point is reported on its own.[^highalpha]
- **By company type:** compared with [complex deals](complex-deal.md), automation and rates do the work that deal reviews do there. AI-native self-serve apps (Cursor, Gamma) run on conversion and churn rates with little or no sales team; a self-serve plan inside a larger company (Zoom Online) reports churn monthly.[^sacra][^gamma][^zoom]

### Evidence gaps

- No source gives win rates or cycle lengths specifically for deals under $5,000.

[^k30]: Kellogg, "What do pipeline coverage and forecast mean when your sales cycle is 30 days?", Kellblog, 2023-07-26.
[^kenough]: Kellogg, "Do we have enough pipeline?", Kellblog, 2019-11-01.
[^gongbant]: Costet, "BANT", Gong blog, 2022-09-19.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^klue]: McQueen, "What is win-loss analysis, and how do you build a program?", Klue, 2026-07-20.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^fpp3]: Hyndman and Athanasopoulos, "Forecasting: principles and practice", 3rd edition, online, read 2026-12-11.
[^gustate]: Growth Unhinged, "2026 State of B2B GTM report", survey, 2026-10-14.
[^gu]: Growth Unhinged, "A new look at free-to-paid conversion", 2026-02-04.
[^ramp]: Pocus, "Scaling go-to-market: lessons from building a revenue engine at Ramp", 2024-02-27.
[^sacra]: Sacra, "Cursor at $100M ARR", 2025-02-05 (estimate).
[^gamma]: SaaStr, "Gamma's CEO: why getting to $100M ARR without a sales team worked", undated.
[^highalpha]: High Alpha, "2025 SaaS benchmarks report", survey, 2025.
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", survey, 2025-09.
[^ebsta]: Ebsta and Pavilion, "GTM benchmarks 2025", vendor dataset, 2025.
[^intercom]: Intercom, pricing page (Fin AI Agent), undated.
[^zoom]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^hygiene]: RevOps Co-op, "9 easy fixes for better pipeline hygiene", 2025-05-13.
[^hbrleads]: Oldroyd, McElheran and Elkington, "The short life of online sales leads", Harvard Business Review, 2011-03.
