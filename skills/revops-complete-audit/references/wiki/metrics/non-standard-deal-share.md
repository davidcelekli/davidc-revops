---
type: Metric
title: "Non-standard deal share"
description: "Share of closed-won deals that needed at least one approval beyond the rep's authority or carried a term outside the approved standards, with the share fully approved before signature."
status: stable
tags: [deal-desk, contracts]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.non_standard_deal_share
x-revops-synonyms: []
x-revops-hint: "Closed-won deals with at least one non-standard element / all closed-won deals in the quarter, by count and by value; a deal counts once in the share but in every type it has."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: quarter, cohort: closed_in_period, grain: opportunity, excludes: [automatic_renewals], splits: [request_type], direction: lower_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: commonpaper, resource: /sources/common-paper-benchmark.md }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: saastrsponsor, resource: /sources/saastr-dont-overdiscount.md }
  - { id: worldcc, resource: /sources/worldcc-negotiated-terms-2024.md }
x-revops-relations:
  - { rel: measures, to: /areas/deal-desk.md }
  - { rel: owned_by, to: /roles/deal-desk.md }
---

# Non-standard deal share

## Definition

The share of closed-won deals that were non-standard. One operator's definition: a deal is non-standard if it crosses at least one approval threshold, has custom terms, or combines product mix, payment terms and billing terms outside the standards finance and RevOps approved.[^operator] One public company treats payment terms other than net 30, and ramps whose periods aren't 12 months, as needing approval.[^gitdd]

A companion measure: of non-standard deals, the share approved by every required desk before signature; one operator's rule was that a deal moved only once every desk had approved it.[^operator]

## Formula

- **Share:** closed-won deals with at least one non-standard element ÷ all closed-won deals, by count and by value, per quarter. This page's choice of formula.[^unsourced]
- **By type:** discount above band; payment terms; billing frequency; term length or ramp; auto-renewal or uplift change; redlines; custom product; roadmap dependency. A deal can count in several.[^gitdd][^operator]
- **Approval completeness:** non-standard deals with every required approval dated before signature ÷ non-standard deals; one company requires approval before the quote is sent and again after any edit.[^gitorder]
- **Exclude:** renewals that renewed automatically on unchanged terms.[^unsourced]

## When and how it is measured

From approval records on quotes and from structured term fields on the opportunity or contract.[^gitorder] Terms outside the record are how one public company came to recognise revenue without considering them, so sample signed contracts each quarter against the records.[^evolv]

## Benchmarks

No benchmark for the share of non-standard deals was found. Related figures:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Smaller technology companies' signed agreements | Payment 30 days from invoice in 62%; annual term 70%; billing monthly 48%, annually 46%, quarterly 5%; auto-renewal 90%; automatic price increase 29%, most often 5–8% | 2024, users of one contract-standard vendor, skewed to standard templates | Common Paper[^commonpaper] | vendor |
| Event sponsors at one company (not software) | Standard Net 30 half closed most and fastest; next-year renewal 43% on standard discount vs 38% on non-standard terms | undated, 200+ sponsors, one company's own test | SaaStr[^saastrsponsor] | practitioner |
| Contract terms most negotiated | Limitation of liability, then price, then indemnification | 2024 association survey | World Commerce & Contracting[^worldcc] | survey |

## What good looks like

- "Standard" is written down: approved product mixes, payment terms, billing frequencies, term lengths and renewal terms.[^operator][^gitdd]
- Every non-standard element is captured in a structured field or approval record, not free text.[^gitorder]
- All non-standard deals have every required approval before signature.[^gitorder]
- The share and its types are reviewed quarterly; a type that is approved almost every time becomes part of the standard.[^unsourced]
- **By company type:** at one operator's company mid-market deals could not redline and enterprise deals could only above a size floor, so the enterprise share and its types differ; read the type breakdown, not the total.[^operator]

## Pitfalls

- A low share can mean terms are being agreed off the record, not that deals are clean. Check signed contracts.[^evolv]
- A very high share is not a sign that exceptions pay: in one company's test, non-standard terms did not improve closing or renewal.[^saastrsponsor]
- Counting by deal hides that a few large deals carry most of the non-standard value; report by value too.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^commonpaper]: Common Paper, contract benchmark, second edition, 2024 (vendor).
[^gitdd]: GitLab Handbook, "Deal desk", modified 2026-10-12.
[^gitorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed 2026-03.
[^saastrsponsor]: Lemkin, "Don't overdiscount when things get harder", SaaStr (one company's sponsor test, not software).
[^worldcc]: World Commerce & Contracting, "Most negotiated terms", 2024.
