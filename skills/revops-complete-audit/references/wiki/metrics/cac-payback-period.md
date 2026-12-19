---
type: Metric
title: "CAC payback period"
description: "Months of gross profit from new customers needed to recover the sales and marketing cost of winning them."
status: stable
tags: [sales, efficiency, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.cac_payback_period
x-revops-synonyms: ["CAC payback", "payback period"]
x-revops-hint: "S&M spend lagged one quarter / (new recurring revenue x gross margin), in months; use subscription gross margin, leave out services, and state whether new MRR, new-customer ARR or net new ARR is the revenue term."
x-revops-spec: { kind: composite, unit: months, aggregation: formula, window: quarter, cohort: none, grain: company, excludes: [one_off_revenue], splits: [segment], inputs: [customer-acquisition-cost, gross-margin, net-new-arr], direction: lower_better }
sources:
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: skok, resource: /sources/skok-saas-metrics-2.md }
  - { id: cjcomps, resource: /sources/cj-public-comps-2026-10.md }
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: bvp100, resource: /sources/bvp-scaling-to-100m.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: poyar, resource: /sources/poyar-saas-benchmarks-2025.md }
  - { id: tunguzltv, resource: /sources/tunguz-ltv-cac-2017.md }
  - { id: bmkr, resource: /sources/benchmarkit-2025.md }
  - { id: cj25, resource: /sources/clouded-judgement-2025-12-26.md }
  - { id: bvplaws, resource: /sources/bvp-10-laws-of-cloud-2019.md }
  - { id: alephcac, resource: /sources/aleph-benchmarkit-cac-2026.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# CAC payback period

## Definition

How many months of gross profit from newly acquired revenue it takes to pay back the sales and marketing cost of acquiring it.[^sacksm][^skok]

## Formula

- **Per new revenue:** S&M spend ÷ (new MRR × gross margin), in months.[^sacksm]
- **Public-company version:** previous-quarter S&M ÷ (net new ARR in the quarter × gross margin) × 12, in months.[^cjcomps]
- **Inputs:** [Customer acquisition cost](customer-acquisition-cost.md), [Gross margin](gross-margin.md), and new or [net new ARR](net-new-arr.md).[^sacksm][^cjcomps]
- **Window:** a quarter, with S&M lagged one period.[^cjcomps]
- **Survey glossary version:** S&M ÷ (new-customer ARR × subscription gross margin) × 12.[^bmkr]
- **Excluded:** services revenue, by using recurring revenue and subscription gross margin.[^bmkr]
- The versions differ in their revenue term (new MRR, new-customer ARR or net new ARR), so state which is used.

### Observed cohort payback

To verify when costs were actually recovered, track cumulative gross profit from the acquired customer cohort against the attributable sales and marketing cost of that cohort. Observed payback is the first age when the cumulative amount reaches that cost. A cost divided by one month's gross profit is a run-rate estimate whose interpretation depends on a steady gross-profit assumption. Use the same cohort entry event, cost allocation, and observation age in both periods. Document launch PR and shared-cost treatment, report linkage and outcome coverage, and mark recovery unobserved if the cohort is immature or has yet to break even. These rules follow from how the recovery calculation is defined.

## When and how it is measured

Quarterly, usually on the P&L and cash slide because it needs P&L inputs.[^kboard] By segment as well as overall.[^bvp100]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| SaaS guideline | Under 12 months; best 5–7 months | 2013 | Skok[^skok] | practitioner |
| Bessemer cloud portfolio | Targets: under 12 months SMB, 18 mid-market, 24 enterprise; average 15 months at $1–10M ARR, rising with scale | 2021 | Bessemer[^bvp100] | practitioner |
| private software, median $22M ARR (secondary, small sample) | Median 21 months (plan: 19 then 17) | 2026 | KeyBanc via SaaStr[^keybanc] | practitioner |
| Private B2B SaaS and AI-native | Median 16 months (18 in 2024); 25th percentile 10 (from 12); bottom quartile 24 or more | 2025 data; 342 companies, 198 reported payback | Aleph x Benchmarkit[^alephcac] | vendor |
| Same, by growth and contract size | 10 months at over 50% growth, 22 at 21–30%; 11 months under $5,000 ACV, 22 at $50,000–100,000 | same | Aleph x Benchmarkit[^alephcac] | vendor |
| Same, by market | 14 months horizontal, 18 vertical | same | Aleph x Benchmarkit[^alephcac] | vendor |
| public cloud companies | Median 31 months, gross-margin adjusted | 2026-10 | Clouded Judgement[^cjcomps] | practitioner |
| public cloud | Median 36 months | 2025-12-26 | Clouded Judgement[^cj25] | practitioner |
| by segment, gross-margin basis | About 6–18 months SMB, up to 24–36 months enterprise | 2019 | Bessemer[^bvplaws] | practitioner |

## What good looks like

- Payback is computed on gross profit, not revenue.[^sacksm][^cjcomps]
- It is reported by segment against the segment's target.[^bvp100]
- It is read with NRR: in one survey companies with high NRR and short payback averaged 71% growth and a 47% Rule of 40 score; low NRR and long payback averaged 10% and 5%.[^poyar]
- **By company type:** SMB and product-led companies should pay back fastest; enterprise companies can take up to about two years.[^bvp100] Payback is computed on gross margin, so lower-margin companies take longer to pay back the same CAC.[^sacksm] Early-stage companies use payback instead of LTV:CAC because it needs less history.[^tunguzltv]

## Pitfalls

- **Revenue instead of gross profit** shortens payback falsely.[^sacksm]
- **Mixing versions** against benchmarks: the public-company version uses net new ARR, the survey version new-customer ARR.[^cjcomps][^bmkr]
- **Payback beyond 12 months** strains cash for startups with expensive capital.[^skok]

[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.
[^skok]: Skok, "SaaS Metrics 2.0", For Entrepreneurs, 2013, updated.
[^cjcomps]: Ball, Clouded Judgement weekly comps, 2026-10-30.
[^kboard]: Kellogg, "The First Three Slides of a SaaS Board Deck", 2020-05-10.
[^bvp100]: Bessemer, "Scaling to $100 Million", 2021-09-21.
[^keybanc]: Lemkin, SaaStr, on KeyBanc's 2026 software survey (secondary), 2026-11-19.
[^poyar]: Poyar, "The 2025 SaaS Benchmarks report", Growth Unhinged, 2025-11-12.
[^tunguzltv]: Tunguz, "The False Confidence of the LTV/CAC Ratio", 2017-11-09.
[^bmkr]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks" (full report), 2025.
[^cj25]: Ball, "Clouded Judgement 12.26.25", 2025-12-26 (public cloud medians).
[^bvplaws]: Bessemer, "10 laws of cloud", 2019-06-19.
[^alephcac]: Aleph, "CAC payback period SaaS 2026", 2026-06-01. Vendor summary of a vendor and advisor survey; its "top quartile 6 months" line conflicts with its 25th-percentile figure, so it is not used.
