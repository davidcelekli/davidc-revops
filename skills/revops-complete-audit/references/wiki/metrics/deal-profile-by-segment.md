---
type: Metric
title: "Deal profile by segment"
description: "Average deal size, sales cycle and win rate in each segment: the check that segments really differ."
status: stable
tags: [territories, segmentation]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.deal_profile_by_segment
x-revops-synonyms: []
x-revops-hint: "Per segment from closed opportunities in the period: median won contract value, median days opportunity to close, and won / (won + lost), each with its deal count; compare segments rather than reading one blended figure."
x-revops-spec: { kind: composite, unit: mixed, aggregation: formula, stats: [median, count], window: period, cohort: closed_in_period, grain: segment, splits: [segment], inputs: [opportunity-win-rate, sales-cycle-length], direction: context }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: tunguz, resource: /sources/tunguz-pipeline-analysis-2022.md }
  - { id: saascfo, resource: /sources/saascfo-grr-benchmark-2026.md }
  - { id: gartner, resource: /sources/gartner-midsize-enterprise.md }
  - { id: bvp, resource: /sources/bvp-scaling-to-100m.md }
  - { id: aleph, resource: /sources/aleph-benchmarkit-cac-2026.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: gu, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: iconiq, resource: /sources/iconiq-gtm-2026.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
x-revops-relations:
  - { rel: measures, to: /connective/icp-segmentation-territories.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/revops-analyst.md }
---

# Deal profile by segment

## Definition

For each segment, the median deal size, sales cycle length and win rate of closed opportunities in a
period. It tests whether segment lines really separate different kinds of deal. At one of the
maintainer's companies, size predicted deal size well because pricing followed usage and
seats.[^operator] Published size lines can't stand in for
this test: their author calls them arbitrary.[^gartner]

## Formula

- Per segment: median contract value of won deals, median days from opportunity to close, and won ÷
  (won + lost), with the number of deals.
- Compare across segments: check that deal size and cycle really differ between them.[^operator]
- Read cycle and close rate together: if conversion holds but cycles double, deals expected this
  quarter may close about half a year later.[^tunguz]

## When and how it is measured

Quarterly, from closed opportunities, tracked as a time series per customer segment alongside
pipeline by source, product and motion.[^tunguz] Report retention per segment too, not one blended
number.[^saascfo]

## Benchmarks

There is no benchmark for the size of the gaps between segments. These published cuts show how
outcomes move with contract value and segment:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| B2B SaaS, by ACV | CAC payback 11 months under $5K ACV, 22 months at $50–100K | 2025 actuals, 198 companies reporting payback | [^aleph] | vendor |
| B2B SaaS, horizontal vs vertical | CAC payback 14 vs 18 months; LTV:CAC 4.1x vs 5.6x | same | [^aleph] | vendor |
| SaaS companies, by ACV | Median gross/net retention 83%/98% under $1K ACV, 94%/104% at $50–100K; under $10K most challenged | 2025 survey | [^highalpha] | survey |
| Payback targets by segment | Under 12 months SMB, 18 mid-market, 24 enterprise | 2021, one investor | [^bvp] | practitioner |
| GTM leaders, main motion by deal size | Under $5K: product-led 35%; $5–50K: inbound 31%, outbound 25%; over $50K: outbound 31%, inbound 24%, ABM 19% | 2026, 300 respondents | [^gu] | survey |
| Software companies, sales cycle by segment | 2 months SMB, 3 mid-market, 8.5 enterprise (writer notes small sample) | KeyBanc 2026 survey, via SaaStr | [^keybanc] | practitioner (secondary) |
| High-growth software, sales cycle | Average 19 weeks; up to 24 weeks for $100K+ deals | 2026, 150+ GTM leaders | [^iconiq] | practitioner |

## What good looks like

- Every closed opportunity carries a segment set by a written rule.[^unsourced]
- Median deal size, cycle and win rate are reported per segment each quarter as a time
  series.[^tunguz]
- Deal size and cycle really differ between segments, and this is checked whenever the segment
  measure is chosen.[^operator]
- Payback targets differ by segment in the same direction as deal size.[^bvp]
- **By company type:** usage-priced and product-led companies also track spend cohorts, since the
  first deal understates value; this extension is an inference.[^unsourced]

## Pitfalls

- Small segments give noisy medians. Show the deal count and use a longer period.
- A blended figure hides segment differences; retention in particular should be cut by size,
  firmographics, cohort and product.[^saascfo]
- A segment field set once and never recalculated drifts as customers grow.

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interview, 2026-12-10, generalised.
[^tunguz]: Tomasz Tunguz, "Pipeline analysis playbook", 2022-08-18 (practitioner).
[^saascfo]: The SaaS CFO, "The new GRR median is 84%", 2026-06-30 (practitioner).
[^gartner]: Gartner glossary, "Midsize enterprise", undated.
[^bvp]: Bessemer Venture Partners, "Scaling to $100 million", 2021-09-21.
[^aleph]: Aleph and Benchmarkit, CAC payback benchmarks, 2026-06-01 (vendor; 198 companies reported payback).
[^highalpha]: High Alpha, "2025 SaaS Benchmarks Report", 2025 (survey).
[^gu]: Growth Unhinged, "2026 State of B2B GTM", 2026-10-14 (survey of 300 GTM leaders).
[^iconiq]: ICONIQ, "State of Go-to-Market 2026" (150+ GTM leaders).
[^keybanc]: SaaStr, "KeyBanc's 2026 AI x Software Survey", 2026-11-19 (secondary write-up).
