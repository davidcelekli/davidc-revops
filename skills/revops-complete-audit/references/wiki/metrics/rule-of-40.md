---
type: Metric
title: "Rule of 40"
description: "Revenue growth rate plus profit margin; 40% or more is the target for scaled software companies."
status: stable
tags: [finance, board, public-company]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.rule_of_40
x-revops-synonyms: []
x-revops-hint: "Revenue or ARR growth % plus a profit margin % over the same 12 months; name which profit measure (EBITDA or free cash flow) is used."
x-revops-spec: { kind: composite, unit: percent, aggregation: formula, window: trailing_12m, cohort: none, grain: company, excludes: [one_off_revenue], inputs: [], direction: higher_better }
sources:
  - { id: feld, resource: /sources/feld-rule-of-40-2015.md }
  - { id: bvpx, resource: /sources/bvp-rule-of-x-2024.md }
  - { id: cjcomps, resource: /sources/cj-public-comps-2026-10.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: iconiqsos, resource: /sources/iconiq-state-of-software-2025.md }
  - { id: poyar, resource: /sources/poyar-saas-benchmarks-2025.md }
  - { id: bain, resource: /sources/bain-rule-of-40-2018.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# Rule of 40

## Definition

The sum of a company's growth rate and its profit margin, with 40% as the bar.[^feld][^bvpx] Brad Feld popularised it in 2015 after hearing it from a late-stage investor; Bessemer says it helped popularise it too.[^feld][^bvpx]

## Formula

- **Rule of 40 score = revenue (or ARR) growth % + profit margin %.**[^feld]
- **Profit measure varies:** Feld prefers EBITDA; public-company comps use free cash flow margin.[^feld][^cjcomps]
- **Growth measure varies:** year-over-year MRR, ARR or revenue.[^feld]
- **Window:** trailing or next 12 months, the same for both terms.[^cjcomps]
- **Excluded:** one-off services revenue from the growth term, in Feld's preference for MRR growth.[^feld]
- **Rule of X (Bessemer):** growth × multiplier (about 2 private, 2–3 public) + FCF margin.[^bvpx]

## When and how it is measured

On trailing or next 12 months, using the same window for both terms.[^cjcomps] Feld meant it for companies with at least about $50M revenue.[^feld]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| private software, median $22M ARR (secondary) | Median score 16%; only 6% met 40 | 2026 | KeyBanc via SaaStr[^keybanc] | practitioner |
| public cloud | Top decile about 48% (Rule of X about 80%); index average about 31% | 2024 | Bessemer[^bvpx] | practitioner |
| ICONIQ analysis | Best predictor of public valuation, ahead of growth and NRR | 2025 | ICONIQ[^iconiqsos] | survey |
| 800 B2B SaaS companies | High NRR + short CAC payback averaged 47% | 2025 | Poyar[^poyar] | survey |
| public software companies | 40% of 124 beat it in 2017; over 2013–2017, 25% of 86 beat it for three or more years and 16% in all five; those above had EV/revenue multiples about double those below | 2018, 124 and 86 companies | Bain[^bain] | research |

## What good looks like

- The profit measure is named on the slide.[^feld]
- At scale the score is at or above 40.[^feld][^bvpx]
- **By company type:** Early-stage companies should focus on getting to scale before the rule applies.[^feld] Near breakeven, Bessemer argues growth deserves 2–3x the weight of margin.[^bvpx] AI-native companies reach better scores through growth while margins are lower.[^poyar]

## Pitfalls

- **Mixed definitions** (EBITDA vs FCF, revenue vs ARR) make scores incomparable.[^feld]
- **Equal weighting** can push late-stage companies to cut growth for margin.[^bvpx]

[^feld]: Feld, "The Rule of 40% For a Healthy SaaS Company", 2015-02-03.
[^bvpx]: Deeter and Bondy, "The Rule of X", Bessemer, 2024-01-02.
[^cjcomps]: Ball, Clouded Judgement weekly comps, 2026-10-30.
[^keybanc]: Lemkin, SaaStr, on KeyBanc's 2026 software survey (secondary), 2026-11-19.
[^iconiqsos]: ICONIQ Growth, "State of Software 2025", report page, 2025.
[^poyar]: Poyar, "The 2025 SaaS Benchmarks report", Growth Unhinged, 2025-11-12.
[^bain]: Bain, "Hacking software's Rule of 40", 2018-12-20.
