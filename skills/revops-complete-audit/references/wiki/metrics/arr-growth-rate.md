---
type: Metric
title: "ARR growth rate"
description: "How much annual recurring revenue grew over the last 12 months: ending ARR against ARR a year earlier, as a percentage."
status: draft
tags: [reporting, finance, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.revops-operating-system.arr_growth_rate
x-revops-synonyms: ["ARR growth", "year-over-year ARR growth", "YoY ARR growth"]
x-revops-hint: "(Ending ARR - ARR 12 months earlier) / ARR 12 months earlier, recurring revenue only; say whether acquired ARR and currency moves are in it, and never swap in revenue growth."
x-revops-spec: { kind: ratio, unit: percent, aggregation: formula, window: trailing_12m, cohort: none, grain: company, excludes: [one_off_revenue, bookings_amounts], splits: [segment], inputs: [net-new-arr], direction: higher_better }
sources:
  - { id: crwd, resource: /sources/crowdstrike-10k-fy2026.md }
  - { id: bentley, resource: /sources/bentley-10k-2025.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: iconiq, resource: /sources/iconiq-gtm-2026.md }
  - { id: poyar, resource: /sources/poyar-saas-benchmarks-2025.md }
  - { id: scg25, resource: /sources/saas-capital-growth-2025.md }
  - { id: sapphire, resource: /sources/sapphire-keybanc-saas-survey-2025.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: openview, resource: /sources/openview-product-benchmarks-2023.md }
  - { id: salesforce, resource: /sources/salesforce-10k-fy2026.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: mongodb, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: bvp, resource: /sources/bvp-10-laws-of-cloud-2019.md }
  - { id: cmacv, resource: /sources/chartmogul-acv-guide-2020.md }
  - { id: stripeacv, resource: /sources/stripe-acv-guide-2026.md }
  - { id: scg26, resource: /sources/saas-capital-growth-2026.md }
  - { id: bmk, resource: /sources/benchmarkit-2025-site.md }
  - { id: bmkr, resource: /sources/benchmarkit-2025.md }
  - { id: cj25, resource: /sources/clouded-judgement-2025-12-26.md }
  - { id: cjcomps, resource: /sources/cj-public-comps-2026-10.md }
  - { id: a16zapps, resource: /sources/a16z-ai-app-revenue-2025.md }
  - { id: bvpai, resource: /sources/bvp-state-of-ai-2025.md }
  - { id: pacesetter, resource: /sources/saastr-iconiq-pacesetter-2026.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "headline board figure; finance usually co-owns the ARR definition" }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: input_to, to: /metrics/rule-of-40.md, note: "the growth term when the company scores on ARR growth" }
---

# ARR growth rate

## Definition

The percentage change in annual recurring revenue (ARR) over the last 12 months: ARR at the end of the period against ARR a year earlier. ARR is 12 times monthly recurring revenue, with one-off revenue such as services and pilots left out.[^sacksm] Ending ARR and its growth rate are the two figures one board-deck author says best drive a software company's valuation.[^kboard]

## Formula

- **ARR growth rate** = (ARR at the end of the period − ARR 12 months earlier) ÷ ARR 12 months earlier. The numerator is the [net new ARR](net-new-arr.md) added over those 12 months.[^unsourced]
- **Numerator and denominator:** both are ARR balances at a date, built the same way: annualised value of recurring contracts, as CrowdStrike and Bentley define it.[^crwd][^bentley]
- **Window:** trailing 12 months, reported each quarter. Monthly compound growth is a different figure: 10% a month is about three times a year.[^sacksm]
- **Excluded:** one-off revenue (services, set-up fees, pilots)[^sacksm] and bookings amounts such as total contract value, which covers the whole term.[^stripeacv]
- **State:** whether acquired ARR is included, and whether growth is at reported or constant exchange rates. Bentley reports ARR at spot rates and growth at constant currency.[^bentley]

## When and how it is measured

Each quarter, from the ARR balance at quarter end and the balance four quarters earlier, with the [ARR bridge](arr-bridge.md) explaining the change. It sits on the board's key-metrics slide next to ending ARR, new ARR and customer count.[^kboard] Read it against the company's size: one survey shows 25% is below the median at $2M ARR but above it at $20M ARR.[^scg25]

## Benchmarks

Growth medians differ by tens of points between ARR bands, backing and pricing, so compare against the closest cohort. [Net new ARR](net-new-arr.md) points here for its benchmarks.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| private B2B SaaS, 1,000+ companies | Median ARR growth 22%; bootstrapped 20%, equity-backed 25% | 2026 | SaaS Capital[^scg26] | survey |
| private B2B SaaS | Median growth 26%; top quartile 50% | 2025 | Benchmarkit[^bmk] | survey |
| private B2B SaaS by backing and pricing | VC-backed 30%, PE-backed 13%; usage-based 44% against subscription 25% | 2025 report, 2024 growth | Benchmarkit[^bmkr] | survey |
| public cloud software | Median next-twelve-month growth 12% | 2025-12-26 | Clouded Judgement[^cj25] | practitioner |
| what one investor wants at Series A | Compound monthly growth ≥15% below $1M ARR, ≥10% above | 2021 | Craft Ventures[^sacksm] | practitioner |
| 800 B2B SaaS companies | Top quartile 300% a year below $1M ARR | 2025 | Poyar[^poyar] | survey |
| same survey | AI-native median growth 110% against 40% for other SaaS at $1–5M ARR | 2025 | Poyar[^poyar] | survey |
| companies a16z saw | Median enterprise AI app above $2M ARR in its first year (old best-in-class: $1M) | 2025 | a16z[^a16zapps] | practitioner |
| ten AI startups Bessemer classes as "Supernovas" (averages) | About $40M ARR in year one, $125M in year two | 2025 | Bessemer[^bvpai] | practitioner |
| public cloud companies | Median LTM revenue growth 16% | 2026-10 | Clouded Judgement[^cjcomps] | practitioner |
| ICONIQ's fastest-growing cohort ("Pacesetters") | Median about 900% growth below $10M ARR, 115% above $100M | 2026, secondary write-up of ICONIQ's index | SaaStr on ICONIQ[^pacesetter] | practitioner |
| Private B2B SaaS, all | median 25% in 2024, down from 30% in 2023 | 2025-06 report; self-reported survey | SaaS Capital[^scg25] | survey |
| Same, by size | 25% growth is below median at $2M ARR and above median at $20M ARR | same | SaaS Capital[^scg25] | survey |
| Private SaaS | ARR growth 15% in 2024, projected 20% for 2025 | 2025-11 report | KeyBanc and Sapphire[^sapphire] | survey |
| Private software, median ARR $22M | median growth 24% in 2025 | 2026-11, small sample, secondary summary | KeyBanc via SaaStr[^keybanc] | practitioner |
| B2B software by ARR band, second half of 2025 | year-over-year ARR growth: under $50M 111%; $50–100M 91%; $100M+ 33% | 2026, investor report, read from chart labels | ICONIQ[^iconiq] | practitioner (investor survey) |
| B2B SaaS by ARR band | under $1M 75%; $5–20M 30%; $20–50M 35%; over $50M 15% (labelled "growth", not stated as median; $1–5M is in the row above) | 2025-11, 800+ companies | High Alpha via Poyar[^poyar] | survey |
| AI-native companies by ARR band | median 100% under $1M; 90% at $5–20M; 60% at $20–50M; 40% over $50M | same | High Alpha via Poyar[^poyar] | survey |
| Respondents to a product benchmarks survey | about one-fifth growing at least 75% a year | 2023 | OpenView[^openview] | survey |

**Where sources disagree.** ICONIQ's 111% under $50M ARR is far above the 22–25% medians from SaaS Capital and KeyBanc. ICONIQ reads its own investor data, which leans to fast growers, while the surveys take any company that answers.[^iconiq][^scg25][^keybanc]

### Named companies and their definitions

| Company | Metric as named | Their definition | Value | As of |
|---|---|---|---|---|
| CrowdStrike | ARR | Annualised value of subscription contracts; contracts due in the next 12 months assumed to renew on current terms, and kept in ARR while a renewal is discussed | ARR up 24%; total revenue up 22%, subscription revenue up 21% | fiscal year to January 2026[^crwd] |
| Bentley Systems | Constant currency ARR growth rate | ARR at spot rates; growth compares current and prior ARR at the current year's budget exchange rates | 11.5% at constant currency; total revenue up 11.0% (10.1% at constant currency) | 2025[^bentley] |
| Datadog | ARR | Annual run-rate revenue of subscription agreements at a point in time: monthly run-rate × 12 | growth not taken here | 2025[^datadog] |
| MongoDB | ARR (usage product) | Annualises the prior 90 days of usage for direct customers and the prior 30 days for self-serve | growth not taken here | quarter to October 2026[^mongodb] |

## What good looks like

- ARR growth is reported each quarter next to ending ARR and the ARR bridge, with a percentage-of-plan column.[^kboard]
- It is compared with companies of the same ARR band, not one overall median, because the bands differ by tens of points.[^scg25][^iconiq]
- Companies with material foreign revenue show growth at reported and constant currency, as Bentley does.[^bentley]
- ARR growth and revenue growth are shown together and the gap explained; at CrowdStrike ARR grew 24% while revenue grew 22%.[^crwd]
- The same growth figure feeds the [Rule of 40](rule-of-40.md); Bessemer's efficiency score adds ARR growth to free-cash-flow margin.[^bvp]
- **By company type:** under $50M ARR, ICONIQ's data shows growth above 100% and above $100M about a third of that.[^iconiq] AI-native companies grow about three times faster than other SaaS in one survey, and faster in every band.[^poyar] Where ARR annualises recent consumption, it moves with usage, so growth can vary from quarter to quarter.[^mongodb][^bentley]

## Pitfalls

- **Acquired ARR counted as growth.** Bentley's trailing recurring-revenue growth includes acquisitions, and its ARR definition, in the section read, doesn't mention them; CrowdStrike's definition, in the section read, is also silent.[^bentley][^crwd] Report organic growth separately when an acquisition closed in the window.[^unsourced]
- **Currency effects.** Bentley's ARR at spot rates rose from about $1,283M to $1,462M, about 13.9% (computed here from the two balances), against 11.5% at constant currency.[^bentley] Salesforce's current RPO growth of 16% included about three points from currency.[^salesforce]
- **Revenue growth is not ARR growth.** ARR is a forward run-rate,[^cmacv] while revenue is recognised over the period, so the two growth rates drift apart when growth speeds up or slows.[^unsourced] At CrowdStrike they were 24% and 22%.[^crwd]
- **One-off and bookings amounts.** Services, set-up fees and pilots are not ARR,[^sacksm] and total contract value covers the whole term, not one year.[^stripeacv]
- **Renewal assumptions.** CrowdStrike keeps a contract in ARR while a renewal is being discussed after it expires, so ending ARR depends on that rule.[^crwd]
- **Usage annualisation.** ARR built from 30 or 90 days of usage swings with consumption, so a quiet quarter shows as slower growth.[^mongodb]

[^crwd]: CrowdStrike, 10-K for fiscal 2026, filed 2026-03-05.
[^bentley]: Bentley Systems, 10-K for 2025, filed 2026-02-26.
[^sacksm]: Sacks, "The SaaS metrics that matter", 2021-10-18.
[^kboard]: Kellogg, "The first three slides of a SaaS board deck", Kellblog, 2020-05-10.
[^iconiq]: ICONIQ, "State of go-to-market 2026", undated (investor report).
[^poyar]: Poyar, "The 2025 SaaS benchmarks report: five key takeaways", Growth Unhinged, 2025-11-12 (High Alpha survey).
[^scg25]: SaaS Capital, "2025 B2B benchmarking: private SaaS company growth rates", 2025-06.
[^sapphire]: KeyBanc Capital Markets and Sapphire Ventures, "2025 SaaS survey", 2025-11.
[^keybanc]: SaaStr, "KeyBanc's 2026 AI x Software Survey", 2026-11-19 (secondary summary).
[^openview]: OpenView, "2023 product benchmarks report", 2023.
[^salesforce]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^datadog]: Datadog, 10-K for 2025, 2026.
[^mongodb]: MongoDB, 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^bvp]: Bessemer Venture Partners, "10 laws of cloud", 2019-06-19.
[^cmacv]: ChartMogul, "The leader's guide to annual contract value (ACV)", 2020-11-06 (vendor).
[^stripeacv]: Stripe, "Annual contract value (ACV) in SaaS", 2026-01-21 (vendor).
[^scg26]: SaaS Capital, "2026 private B2B SaaS company growth rate benchmarks", 2026.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^bmk]: Benchmarkit, 2025 B2B SaaS benchmarks web report (2024 data), 2025.
[^bmkr]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks" (full report), 2025.
[^cj25]: Ball, "Clouded Judgement 12.26.25", 2025-12-26 (public cloud medians).
[^cjcomps]: Ball, Clouded Judgement weekly comps, 2026-10-30.
[^a16zapps]: Moore and Andrusko, "What Working Means in the Era of AI Apps", a16z, 2025-06-06.
[^bvpai]: Bessemer, "The State of AI 2025", 2025-08-13.
[^pacesetter]: Lemkin, SaaStr, on ICONIQ's Pacesetter Index (secondary), 2026-09-18.
