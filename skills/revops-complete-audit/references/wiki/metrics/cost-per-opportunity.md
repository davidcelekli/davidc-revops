---
type: Metric
title: "Cost per opportunity"
description: "Marketing spend in a period divided by the qualified new-business opportunities created from it, with cost per dollar of pipeline as a variant."
status: draft
tags: [marketing, pipeline, efficiency]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.marketing-demand.cost_per_opportunity
x-revops-synonyms: ["cost per SQO", "cost per qualified opportunity", "cost per pipeline opportunity"]
x-revops-hint: "Marketing spend in the period ÷ qualified new-business opportunities created in the period; leave out unqualified, duplicate and renewal opportunities, and state the qualification stage used."
x-revops-spec: { kind: amount, unit: currency, aggregation: ratio_of_sums, window: period, cohort: created_in_period, grain: opportunity, excludes: [unqualified_opportunities, duplicates, renewals], splits: [channel, source], direction: lower_better }
sources:
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: intempt, resource: /sources/intempt-iconiq-gtm-2026-costs.md }
  - { id: onlycfo, resource: /sources/onlycfo-state-of-gtm-2026.md }
  - { id: metadata, resource: /sources/metadata-b2b-benchmark-2026.md }
  - { id: hockey, resource: /sources/hockeystack-labs-2024-benchmark.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: fw2021, resource: /sources/forrester-revenue-waterfall-2021.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: skok, resource: /sources/skok-saas-metrics-2.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "spend and opportunity source data; sales operations owns the qualification stage" }
  - { rel: input_to, to: /metrics/customer-acquisition-cost.md, note: "one link in the funnel cost chain: cost per lead, cost per opportunity, then CAC once win rate is applied" }
---

# Cost per opportunity

## Definition

What marketing pays for each qualified new-business opportunity: marketing spend in a period divided by the qualified opportunities created from it.[^unsourced] It sits between [cost per lead](../metrics/cost-per-lead.md) and [customer acquisition cost](../metrics/customer-acquisition-cost.md) in the funnel cost chain: cost per lead divided by the [lead-to-opportunity rate](../metrics/lead-stage-conversion-rate.md) gives cost per opportunity, and cost per opportunity divided by the [win rate](../metrics/opportunity-win-rate.md) gives the marketing part of CAC (arithmetic, this wiki's framing).[^unsourced] Forrester's revenue waterfall counts opportunities with buying groups rather than individual leads, which is why this metric is closer to revenue than CPL.[^fw2021]

**Variant: cost per dollar of pipeline.** Marketing spend ÷ the value of the opportunities it sourced. One vendor reports the inverse, pipeline per $1 of lead-generation spend, from opportunities its customers' CRMs credit to ad-generated leads.[^metadata]

## Formula

The bullets below are this wiki's working definition unless footnoted otherwise.

- **Numerator:** marketing spend in the period; say whether people and tools are included, because leaving out headcount flatters acquisition costs.[^skok]
- **Denominator:** new-business opportunities created in the period that reached the qualified or accepted stage, counted once each.
- **Window:** the month or quarter in which the opportunities were created. Long cycles mean spend and opportunities can fall in different periods; lag the spend for the cycle, as one investor does for CAC.[^sacksm]
- **Excluded:** opportunities before the qualified stage, duplicates and renewals. Expansion opportunities are reported separately.
- **Cost per dollar of pipeline:** the same numerator ÷ the amount of qualified sourced pipeline created in the period. Pipeline value includes open, won and lost opportunities, as in the vendor definition above.[^metadata]

## When and how it is measured

Monthly or quarterly by channel and source, from spend joined to CRM opportunities with a source field. Fix the qualification stage in writing before comparing periods. One vendor splits pipeline evenly when several campaigns touch the same deal; say which attribution rule is used.[^metadata]

## Benchmarks

Few sources report this metric, and none found states its method in full. Figures are vendor or practitioner reads.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| B2B SaaS, AI fully embedded in GTM against others | $8,300 against $8,700 (metric not defined) | Survey of 205 GTM executives, April 2025; secondary summary | ICONIQ via SaaStr[^iconiq25] | practitioner |
| B2B software, ICONIQ 2026 survey | About $8.5K–8.9K, similar with or without AI | GTM executives at 150+ B2B software companies, January 2026; read by a vendor, not checked against the report | Intempt[^intempt] | vendor |
| Same 2026 data, direction | Costs per lead and per opportunity fell year on year except in SMB | 2026 | OnlyCFO[^onlycfo] | practitioner |
| B2B companies, quarterly change | Cost per opportunity improved about 3% in Q3 2024, then rose about 85% in Q4 | 2024; 135 companies, about $690M spend, 1.1M opportunities | HockeyStack[^hockey] | vendor |
| B2B advertisers, cost per dollar of pipeline (derived) | $7.97 of sourced pipeline per $1 across channels (about $0.13 per pipeline dollar); $10.20 on LinkedIn (about $0.10) | 2025; 90 advertisers with connected CRMs, $43.3M spend | Metadata[^metadata] | vendor |

**Where sources disagree.** The ICONIQ reads put a typical figure near $8–9K;[^iconiq25][^intempt] one vendor's data swung by 85% in a single quarter, so a one-quarter figure says little.[^hockey]

### Named companies and their definitions

No public company disclosure of cost per opportunity was found in this research.[^unsourced]

## What good looks like

- The qualification stage that defines an opportunity is written down and fixed, so a change in the stage doesn't show up as a change in cost.[^unsourced]
- Cost per opportunity is tracked across several quarters, not read off one; one vendor's figure rose about 85% in a single quarter.[^hockey]
- Channels are funded on cost per opportunity or pipeline per dollar, not CPL; retargeting costs slightly more per lead than cold prospecting in one dataset but sources far more pipeline per dollar.[^metadata]
- The figure is read with the sales cycle; ICONIQ's 2026 survey shows average cycles of 19 weeks, up to 24 weeks for deals of $100K or more, so spend and opportunities often fall in different quarters.[^iconiq26]
- **By company type:** SMB-focused companies did not see the year-on-year fall in costs that others did in one 2026 read;[^onlycfo] LinkedIn-heavy B2B advertisers sourced more pipeline per dollar ($10.20) than the all-channel average ($7.97) in one vendor's data.[^metadata]

## Pitfalls

- **Unqualified opportunities counted.** Counting every opportunity created, including early ones that never pass qualification, makes the cost look low; state the stage.[^unsourced]
- **Renewals and expansions in the count.** They need little or no marketing spend; leaving them in hides the cost of new business.[^unsourced]
- **Attribution rule unstated.** Even splits, first touch and last touch give different counts per channel.[^metadata]
- **No lag for long cycles.** Average cycles near 19 weeks (see [sales cycle length](../metrics/sales-cycle-length.md)) mean this quarter's opportunities came partly from last quarter's spend; lag the spend.[^iconiq26][^sacksm]
- **Pipeline value inflated.** Cost per dollar of pipeline improves when reps put large amounts on early opportunities; use qualified pipeline only.[^unsourced]

[^iconiq25]: SaaStr, "GTM in the age of AI: top 10 learnings from ICONIQ's 2025 B2B SaaS report", undated (2025 survey).
[^intempt]: Chaudhary, "Your GTM team has seven jobs and three people", Intempt, 2026-07-31 (vendor; cites ICONIQ 2026).
[^onlycfo]: OnlyCFO, "2026 State of GTM benchmarks", 2026-03-25.
[^metadata]: Metadata, "2026 B2B paid media benchmark", 2026 (vendor; 2025 data).
[^hockey]: HockeyStack, "HockeyStack Labs 2024 benchmark report", 2025-12-15 (vendor).
[^iconiq26]: ICONIQ Growth, "State of Go-to-Market 2026", undated.
[^fw2021]: Forrester, "Forrester debuts next-generation B2B Revenue Waterfall", 2021-05-04 (press release).
[^sacksm]: Sacks and Ruby, "The SaaS metrics that matter", Craft Ventures, 2021-10-18.
[^skok]: Skok, "SaaS Metrics 2.0", For Entrepreneurs, 2013-01-16.
[^unsourced]: The agent's reasoning; needs a source.
