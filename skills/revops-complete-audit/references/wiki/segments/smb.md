---
type: Segment
title: "Small business (SMB)"
description: "The company being audited is a small business: a small team, few specialist roles, and one person often owning several areas. Headcount and revenue bands vary by source."
status: stable
tags: [segment, size]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: bvp, resource: /sources/bvp-scaling-to-100m.md }
  - { id: captivate, resource: /sources/captivateiq-clawbacks-2025.md }
  - { id: fpp3, resource: /sources/hyndman-fpp3-forecast-accuracy.md }
  - { id: gainsight, resource: /sources/gainsight-csm-ratio-2022.md }
  - { id: gongbant, resource: /sources/gong-bant.md }
  - { id: saasspend, resource: /sources/saas-capital-spending-2026.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: gustate, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: ramp, resource: /sources/pocus-ramp-megan-yen-2024.md }
  - { id: lovable100, resource: /sources/techcrunch-lovable-100m-2025.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: hale, resource: /sources/yc-hale-pricing-101.md }
  - { id: kbcm, resource: /sources/successcoaching-kbcm-coverage.md }
  - { id: mehta, resource: /sources/saastr-mehta-cs-2025.md }
  - { id: rotate, resource: /sources/hubspot-rotate-owners.md }
  - { id: hygiene, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: sixmonth, resource: /sources/tunguz-six-month-quotas-2018.md }
  - { id: k30, resource: /sources/kellblog-coverage-short-cycles.md }
---

# Small business (SMB) focus

## Definition

Working definition: The company being audited is a small business: a small team, few specialist roles, and one person often owning several areas. Headcount and revenue bands vary by source.[^unsourced] Open question: whether this axis should also cover the size of the customers it sells to.

## How practice differs

- **Spend:** a small company spends a smaller share of revenue on selling.[^saasspend] At $3–5M ARR, median selling cost was 12% and marketing 8% of ARR in a 2026 survey of 1,000+ private B2B SaaS companies.[^saasspend]
- **Few managers, small teams:** SDR leaders at companies under $5M revenue manage about 3.6 SDRs each, against 8.1 at $500M+.[^bridgesdr] Small companies with heavy AI use ran GTM teams of 13 people against 21 for others below $25M ARR, in one investor survey.[^iconiq25]
- **Founders still sell:** founder-led sales is the main motion for 26% of companies at $1–10M ARR.[^gustate]
- **Expansion is a small share:** expansion was 23% of new ARR at $1–5M and 34% at $5–20M, against 60% above $50M, in a 2025 survey.[^highalpha]
- **How AI-native apps and YC startups fit:** some AI-native companies stay small in headcount while revenue grows large.[^lovable100][^gamma] Lovable had 45 staff at $100M ARR, and Gamma about 50 staff at $100M+ (company and practitioner figures).[^lovable100][^gamma] By team size they are small businesses; by revenue they are not. The auditor decides which lens applies. YC startups usually enter this segment from [Early-stage](early-stage.md).

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Ramp (early) | Small team, cold email | 5 sellers, 1 partnerships, no marketing | [^ramp] |
| Lovable (AI-native, small team) | Prosumer PLG | $100M ARR with 45 staff (Jul 2025) | [^lovable100] |
| Gamma (AI-native, small team) | No sales team for most of its run | $100M+ ARR, about 50 staff, profitable (practitioner write-up) | [^gamma] |
| Private SaaS at $3–5M ARR (cohort) | Spend benchmark | Selling 12%, marketing 8% of ARR (2026) | [^saasspend] |

## What good looks like

- **ICP and routing:** the ICP is written in terms of contract value and churn risk, not headcount alone.[^bvp] Leads go to a round robin, which mainstream CRMs can automate.[^rotate]
- **Pipeline:** 3–5 short stages with BANT or a similar light method.[^gongbant] Early-stage deals with no recent activity close automatically.[^hygiene]
- **Roles and capacity:** below about $25,000 deal size, AE and CSM roles are often merged.[^bridgeae] Low-touch CSMs cover about 144 accounts each in one vendor's figures.[^gainsight]
- **Quotas and pay:** while the sales process is still being learned, quotas run for six months with a right to adjust, or early AEs work on objectives with a guaranteed draw (one practitioner's view).[^sixmonth] If clawbacks on early churn are used, the trigger and window are written in the plan; one vendor suggests 6–12 months for subscriptions.[^captivate]
- **Forecasting:** on short cycles the forecast is built in layers (open deals, early demand, planned demand generation), and its error is checked against a seasonal naive benchmark.[^k30][^fpp3]
- **Benchmarks to check against:**
  - Median gross and net retention of 92% and 104% at $1–5M ARR, with upper-quartile net retention of 110%, in a 2025 survey.[^highalpha]
  - Selling 12% and marketing 8% of ARR at $3–5M ARR.[^saasspend]
  - Where the company serves SMB customers, CSMs cover about 110 accounts and $1.2M ARR each (secondary summary of a 2025 investor survey).[^kbcm] Gross retention of 75–85% is a practitioner rule of thumb for SMB-focused products.[^mehta]
  - Pricing is tested, because SMB buyers are the hardest to price for, in one YC talk.[^hale]
- **By company type:** compared with [mid-market](mid-market.md), SDR leaders manage fewer reps each (about 3.6 under $5M revenue).[^bridgesdr] A small AI-native team (Lovable, Gamma) relies on self-serve and automation rather than added sellers.[^lovable100][^gamma]

### Evidence gaps

- Most benchmarks are by ARR band, not headcount; no source defines SMB by team size.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^bvp]: Bessemer Venture Partners, "Scaling to $100 million", 2021-09-21.
[^captivate]: CaptivateIQ, "Sales commission clawbacks", 2025-05-07.
[^fpp3]: Hyndman and Athanasopoulos, "Forecasting: principles and practice", 3rd edition, online, read 2026-12-11.
[^gainsight]: Gainsight, "What is the right CSM to customer ratio?", 2022-07-29.
[^gongbant]: Costet, "BANT", Gong blog, 2022-09-19.
[^saasspend]: SaaS Capital, "2026 Spending benchmarks for private B2B SaaS companies", 2026-06-10.
[^highalpha]: High Alpha, "2025 SaaS benchmarks report", survey, 2025.
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^gustate]: Growth Unhinged, "2026 State of B2B GTM report", survey, 2026-10-14.
[^iconiq25]: SaaStr, "GTM in the age of AI: top 10 learnings from ICONIQ's 2025 B2B SaaS report" (secondary write-up of an investor survey), undated.
[^ramp]: Pocus, "Scaling go-to-market: lessons from building a revenue engine at Ramp", 2024-02-27.
[^lovable100]: TechCrunch, "Eight months in, Swedish unicorn Lovable crosses the $100M ARR milestone", 2025-07-23.
[^gamma]: SaaStr, "Gamma's CEO: why getting to $100M ARR without a sales team worked", undated.
[^hale]: Hale, "Startup pricing 101", YC Library, 2019-09-06.
[^kbcm]: SuccessCOACHING, "Customer success coverage data: the retention reckoning", 2026-07 (secondary summary of the KeyBanc and Sapphire survey).
[^mehta]: SaaStr, "The top 10 customer success metrics investors really care about in 2025" (Gainsight CEO, practitioner), undated.
[^rotate]: HubSpot, "Assign and rotate record owners using workflows", product documentation, undated.
[^hygiene]: RevOps Co-op, "9 easy fixes for better pipeline hygiene", 2025-05-13.
[^sixmonth]: Tunguz, "Six-month quotas", 2018-11-25.
[^k30]: Kellblog, "Pipeline coverage and forecast with a 30-day sales cycle", 2023-07-26.
