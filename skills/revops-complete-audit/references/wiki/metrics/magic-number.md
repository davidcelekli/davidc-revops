---
type: Metric
title: "Magic number"
description: "New or net new ARR (or annualised revenue) generated per dollar of prior-period sales and marketing spend."
status: stable
tags: [sales, efficiency, board]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.revops-operating-system.magic_number
x-revops-synonyms: ["SaaS magic number", "net magic number", "gross magic number"]
x-revops-hint: "Net new ARR in the quarter / S&M expense of the prior quarter (lagged one quarter, not the same quarter); leave out services and pilots, and state which variant is used."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: ratio_of_sums, window: quarter, cohort: none, grain: company, excludes: [one_off_revenue], inputs: [net-new-arr], direction: higher_better }
sources:
  - { id: scale, resource: /sources/scale-magic-number-history-2020.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: tunguzmagic, resource: /sources/tunguz-magic-numbers-2013.md }
  - { id: iconiqsos, resource: /sources/iconiq-state-of-software-2025.md }
  - { id: bmkr, resource: /sources/benchmarkit-2025.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: siconiq, resource: /sources/saastr-iconiq-state-of-software-2025.md }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board deck" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "reported with finance for the board deck" }
---

# Magic number

## Definition

A measure of go-to-market efficiency: how much recurring revenue a period's sales and marketing spend produced.[^scale] Rory O'Driscoll of Scale Venture Partners coined it around 2005 while evaluating Omniture, which produced over $2 of first-year revenue per $1 of sales and marketing.[^scale]

## Formula

- **ARR version:** [net new ARR](net-new-arr.md) in the period ÷ S&M expense in the prior period.[^sacksm]
- **Gross and net versions:** one survey reports a "gross magic number" and one investor a "net magic number"; neither source read here defines them, so state which you use.[^keybanc][^siconiq]
- **Revenue version:** for companies that don't report ARR, the change in quarterly revenue annualised (× 4) ÷ prior-quarter S&M; this exact form is the wiki's reading, not a quoted source.[^unsourced]
- Several variants exist; all estimate incremental revenue per dollar of S&M.[^tunguzmagic]
- **Excluded:** one-time revenue such as services and pilots, which ARR leaves out.[^sacksm]
- **Window:** quarterly, with S&M lagged one quarter.[^sacksm]

## When and how it is measured

Quarterly, as an efficiency metric; one growth investor tracks a net magic number across its portfolio.[^iconiqsos]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Scale data on private SaaS | 0.7x is a healthy baseline; long-term private median about 0.7x, trending down | 2020 | Scale[^scale] | practitioner |
| public SaaS | About 0.8 for most companies | 2013 | Tunguz[^tunguzmagic] | practitioner |
| what one investor wants at Series A | Above 1 is ideal | 2021 | Craft Ventures[^sacksm] | practitioner |
| private software, median $22M ARR (secondary) | Gross magic number median 0.76 | 2026 | KeyBanc via SaaStr[^keybanc] | practitioner |
| private B2B SaaS | 0.75 the low-water mark, above 1.0 ideal | 2025 report | Benchmarkit[^bmkr] | survey |
| ICONIQ portfolio and select public companies | Top quartile sustain a net magic number of 1.5x or more | Q2 2025, 127 companies, secondary write-up | SaaStr on ICONIQ[^siconiq] | practitioner |

## What good looks like

- The variant (net or gross, ARR or revenue, lag) is stated on the slide, because several exist.[^tunguzmagic]
- It is trended over several quarters.[^scale]
- **By company type:** Enterprise sales-led companies with long cycles need a longer lag.[^sacksm]

## Pitfalls

- **Variant mismatch** against benchmarks.[^tunguzmagic]
- **Market cycle:** private-company sales efficiency has fallen when public valuations were high.[^scale]

[^scale]: Chang, "SaaS Metrics: A History of the Magic Number", Scale Venture Partners, 2020-09-11.
[^sacksm]: Sacks and Ruby, "The SaaS Metrics That Matter", Craft Ventures, 2021-10-18.
[^keybanc]: Lemkin, SaaStr, on KeyBanc's 2026 software survey (secondary), 2026-11-19.
[^tunguzmagic]: Tunguz, "Sales Efficiency Benchmarks for SaaS Startups", 2013-10-10.
[^iconiqsos]: ICONIQ Growth, "State of Software 2025", report page, 2025.
[^bmkr]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks" (full report), 2025.
[^unsourced]: The agent's reasoning; needs a source.
[^siconiq]: SaaStr, on ICONIQ's "State of software 2025", undated (secondary; 127 companies).
