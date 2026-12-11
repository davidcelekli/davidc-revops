---
type: Segment
title: "Early-stage"
description: "The company being audited is before repeatable sales: founders or a first few reps sell, and most process is informal."
status: stable
tags: [segment, size]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: zoltners, resource: /sources/zoltners-hbr-2006-structure-life-cycle.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: hale, resource: /sources/yc-hale-pricing-101.md }
  - { id: gustate, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: openview, resource: /sources/openview-product-benchmarks-2023.md }
  - { id: ramp, resource: /sources/pocus-ramp-megan-yen-2024.md }
  - { id: contrary, resource: /sources/contrary-clay-2025.md }
  - { id: degnan, resource: /sources/captivateiq-degnan-snowflake-comp-2026.md }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
  - { id: bvpai, resource: /sources/bvp-state-of-ai-2025.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: figmas1, resource: /sources/figma-s1-2025.md }
  - { id: sacra, resource: /sources/sacra-cursor-100m-2025.md }
  - { id: lovable100, resource: /sources/techcrunch-lovable-100m-2025.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: saasspend, resource: /sources/saas-capital-spending-2026.md }
  - { id: eleven, resource: /sources/techcrunch-11x-2025.md }
  - { id: gamma, resource: /sources/saastr-gamma-100m-no-sales-team.md }
  - { id: bvpprice, resource: /sources/bvp-ai-pricing-playbook-2026.md }
  - { id: frgtm, resource: /sources/firstround-gtm-questions-2023.md }
  - { id: p9, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: tunguz, resource: /sources/tunguz-six-month-quotas-2018.md }
---

# Early-stage

## Definition

Working definition: The company being audited is before repeatable sales: founders or a first few reps sell, and most process is informal.[^unsourced] Open question: whether this axis should also cover the size of the customers it sells to.

## How practice differs

- **Founders sell:** founder-led sales is the primary motion for 44% of companies under $1M ARR and 26% at $1–10M, in a 2026 survey.[^gustate] YC's Pete Koomen argues that selling before product-market fit is a different, experimental job that belongs to a founder, run in a tight loop with the people building the product.[^koomen]
- **Pricing is an experiment:** price from what the problem costs the customer, and treat each pricing conversation as a test.[^koomen] YC's Kevin Hale, citing a survey of 500+ SaaS companies, calls pricing a higher-leverage lever than acquisition or retention, and SMB the hardest segment to price for (2019 talk).[^hale] For AI products, Bessemer recommends a base platform fee plus usage or outcome tiers for most early-stage companies.[^bvpprice]
- **Implementation decides the first renewal:** Koomen calls treating implementation as the customer's job the biggest mistake.[^koomen] Optimizely closed six-figure deals and found at renewal that customers had not run a single test.[^koomen]
- **First channels are narrow:** Ramp's first repeatable channel was cold email, with five sellers, one partnerships person and no marketing.[^ramp] Clay's first wedge was cold-email agencies, before enterprise in early 2024.[^contrary]
- **First seller timing:** 47% of PLG companies had sales before $1M ARR and 73% by the $1–5M stage in a 2023 survey.[^openview] Figma started charging in 2017 and hired its first sales rep in 2018.[^figmas1]
- **Set a new-logo floor early:** Snowflake's early reps had a minimum of eight new logos a year.[^degnan] Its former CRO says that when new logos were devalued later, reps drifted to the installed base and new-logo pipeline dried up within two to three years.[^degnan]
- **How YC startups and AI-native apps fit:**
  - **YC and seed startups** are the core of this segment: founder-led, experimental pricing, and implementation owned by the company.[^koomen][^hale]
  - **AI-native apps** can grow out of this segment fast.[^bvpai] Bessemer's "Supernovas" averaged about $40M ARR in year 1 with about $1.13M ARR per employee, but about 25% gross margin and fragile retention. "Shooting Stars" averaged about $3M in year 1 at about 60% gross margin (20 startups, 2025).[^bvpai] Cursor reached about $100M ARR about 12 months after $1M (Sacra estimate).[^sacra] Lovable passed $100M ARR eight months after launch with 45 staff.[^lovable100]
  - **Services-led AI startups** selling complex workflows often reach $5–20M+ ARR in their first two years with hands-on implementation, in a16z's view.[^a16zsvc]
  - **Caution:** early AI revenue claims need checking.[^eleven] An employee of one AI SDR startup told TechCrunch it counted contracts with three-month break clauses as ARR; the company said it reports contracted ARR.[^eleven]
- **Team:** for how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Ramp (early) | Cold email first; customers converted within 30 days of a meeting | Early team: 5 sellers, 1 partnerships, no marketing | [^ramp] |
| Clay (seed to growth) | Agency wedge, community, then enterprise | Customers grew from about 120 to about 1,000 in 2023 (practitioner write-up) | [^contrary] |
| Snowflake (early GTM) | New-logo floor per rep | At least 8 new logos per rep per year (former CRO's account) | [^degnan] |
| Optimizely (YC example) | Six-figure enterprise deals without owned implementation | Customers had not run a single test by renewal a year later | [^koomen] |
| Figma (early PLG) | Charged from 2017, first rep 2018 | First sales hire about a year after charging began | [^figmas1] |
| Cursor (AI-native) | Developer PLG | About 12 months from $1M to $100M ARR, against 18 for Wiz, 20 for Deel and 24 for Ramp (Sacra estimate) | [^sacra] |
| 11x (cautionary) | AI SDR startup | An employee told TechCrunch it might report $14M ARR when contracts past the trial were about $3M; 11x said it reports contracted ARR and cited 79% retention | [^eleven] |

## What good looks like

- **ICP and territories:** the ICP is one written beachhead (firmographics plus readiness to change), and leads sit in an open pool or round robin.[^operator] The first channel is one narrow wedge, as at Ramp and Clay.[^ramp][^contrary]
- **Pipeline:** a basic funnel has five stages (meeting set, meeting held, qualified, optional trial or pilot, closed won), each with exit criteria every seller applies the same way.[^frgtm] Deals are reviewed weekly against last week's commitments, and deals with no next step are closed lost.[^p9] Implementation is a stage the company owns, not a handover to the customer.[^koomen]
- **Planning and quotas:** sellers are generalists, and specialists are added only as products and markets grow.[^zoltners] Quotas follow the stage: MBOs with a guaranteed draw while the process is learned, then a logo-count quota, then a six-month quota that can be adjusted; annual quotas come once results are predictable.[^tunguz] A new-logo target is written into the first plan.[^degnan]
- **Forecasting:** sellers give a commit and a best-case number before a weekly forecast meeting.[^frgtm] Point Nine's rule: forecast is closed won plus committed plus a conservative share of in-play deals; best case adds all in-play deals.[^p9]
- **Benchmarks to check against:**
  - Median net retention under $1M ARR was 100%, with gross retention 92%, in a 2025 survey; expansion was only 15% of new ARR at that size.[^highalpha]
  - At $3–5M ARR, median selling cost was 12% and marketing 8% of ARR in a 2026 survey of 1,000+ private companies.[^saasspend]
  - SDR managers at companies under $5M revenue lead about 3.6 SDRs each.[^bridgesdr]
  - ARR is checked for contracts still inside a trial or break clause, the issue reported at one AI SDR startup.[^eleven]
- **By company type:** a YC enterprise startup is founder-led and implementation-heavy; an AI-native PLG app may run without a sales team for most of its growth, as Gamma did.[^koomen][^gamma]

### Evidence gaps

- No YC primary source gives an ARR threshold for the first sales hire.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^zoltners]: Zoltners, Sinha and Lorimer, "Match your sales force structure to your business life cycle", Harvard Business Review, July–August 2006 (read through a secondary summary).
[^koomen]: Koomen, "Enterprise sales for founders", YC Library, 2024-07-08.
[^hale]: Hale, "Startup pricing 101", YC Library, 2019-09-06.
[^gustate]: Growth Unhinged, "2026 State of B2B GTM report", survey, 2026-10-14.
[^openview]: OpenView, "2023 Product benchmarks report", survey, 2023.
[^ramp]: Pocus, "Scaling go-to-market: lessons from building a revenue engine at Ramp", 2024-02-27.
[^contrary]: Contrary Research, "Clay business breakdown", 2025-07-10.
[^degnan]: CaptivateIQ, "Chris Degnan on the comp mistakes fast-growing companies make", 2026-07-23 (one former CRO's account).
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^bvpai]: Bessemer Venture Partners, "The state of AI 2025", 2025-08-13 (20 startups; later years partly projected).
[^highalpha]: High Alpha, "2025 SaaS benchmarks report", survey, 2025.
[^figmas1]: Figma, S-1, 2025.
[^sacra]: Sacra, "Cursor at $100M ARR", 2025-02-05 (estimate).
[^lovable100]: TechCrunch, "Eight months in, Swedish unicorn Lovable crosses the $100M ARR milestone", 2025-07-23.
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^saasspend]: SaaS Capital, "2026 Spending benchmarks for private B2B SaaS companies", 2026-06-10.
[^eleven]: TechCrunch, "a16z- and Benchmark-backed 11x has been claiming customers it doesn't have", 2025-03-24.
[^bvpprice]: Bessemer Venture Partners, "The AI pricing and monetization playbook", 2026-02-10.
[^frgtm]: First Round Review, "The most common go-to-market questions from founders", 2023-06-06.
[^p9]: Point Nine, "Sales forecasts and pipeline reviews: why and how", 2020-12.
[^tunguz]: Tunguz, "Six-month quotas", 2018-11-25.
[^gamma]: SaaStr, "Gamma's CEO: why getting to $100M ARR without a sales team worked", undated.
