---
type: Metric
title: "Quota-to-OTE ratio"
description: "A seller's annual quota divided by their on-target earnings: how much they must sell for each unit of target pay."
status: stable
tags: [planning, compensation, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.quota_to_ote_ratio
x-revops-synonyms: ["quota-to-OTE multiple"]
x-revops-hint: "Annual quota / annual OTE (base plus incentive at 100% of quota) per role, with quota in the same revenue measure as commission, usually recurring value, not total contract value."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: ratio_of_sums, window: year, cohort: none, grain: plan_version, splits: [role], direction: band }
sources:
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: bridge17, resource: /sources/skok-bridge-ae-2017.md }
  - { id: bridgesdr, resource: /sources/bridge-group-sdr-2025.md }
  - { id: consensus, resource: /sources/consensus-se-report-2026.md }
  - { id: lemkin, resource: /sources/saastr-first-comp-plan.md }
  - { id: skok, resource: /sources/skok-sales-comp.md }
  - { id: poly, resource: /sources/polychrome-efficient-growth-sales-2023.md }
  - { id: battery, resource: /sources/battery-first-comp-plan-2025.md }
x-revops-relations:
  - { rel: measures, to: /connective/gtm-planning-quotas.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/compensation-analyst.md, note: "set with finance when quotas and pay are set" }
---

# Quota-to-OTE ratio

## Definition

The annual quota of a role divided by its on-target earnings (OTE: base salary plus the incentive
paid at 100% of quota). It shows whether a role's cost is in line with what it is asked to
sell.[^bridgeae][^skok]

## Formula

- Annual quota ÷ annual OTE, per role.
- Use the same revenue measure as the quota and the commission, usually annual or monthly
  recurring value rather than total contract value.[^skok]

## When and how it is measured

Once a year, when quotas and pay are set; checked again if either changes.[^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| AEs | 4.6 median (4.2 in 2024); median quota $960,000, median OTE $200,000 | 2026; 158 B2B companies | Bridge Group[^bridgeae] | survey |
| Software AEs | median quota $875,000 against $960,000 overall | 2026; same | Bridge Group[^bridgeae] | survey |
| AEs | 5.3 | 2017; 384 respondents, different sample | Bridge Group via For Entrepreneurs[^bridge17] | survey |
| SMB; mid-market and enterprise | about 3x; 4–5x | undated (about 2024) | Lemkin[^lemkin] | practitioner |
| Once the sales process works | at least 5x; 6–8x for high performers | undated (about 2016) | Skok[^skok] | practitioner |
| Example plan | 5x ($200,000 OTE on $1M quota, 50/50 split) | 2023 | Polychrome[^poly] | practitioner |
| SDRs | median OTE $80,000 at a 68:32 base-to-variable split; median monthly quota 10 first meetings held | 2025; 351 companies | Bridge Group[^bridgesdr] | survey |
| Sales engineers | median base $143,750, median OTE approaching $192,750 | 2026; 423 presales professionals | Consensus[^consensus] | vendor survey |
| AE pay mix | 50/50 base and variable is common in SaaS | 2025 | Battery Ventures[^battery] | practitioner |

Practitioners disagree: 3–5x by segment (Lemkin) against at least 5x (Skok). The survey median of 4.6
sits between them.[^lemkin][^skok][^bridgeae] Note that $960,000 ÷ $200,000 is 4.8; the 4.6 is
presumably a median of each company's ratio, not a ratio of medians (inference).[^unsourced]

## What good looks like

- The ratio is set per role and per quota type when the plan is built, and written into the plan.[^unsourced]
- The ratio is compared each year with a current survey, such as the 2026 AE median of 4.6; older figures, such as 5.3 in 2017, come from a different sample and aren't a trend.[^bridgeae][^bridge17]
- The ratio rises with deal size: about 3x for SMB and 4–5x for mid-market and enterprise in one practitioner's rule.[^lemkin]
- The ratio is always read next to [Quota attainment](quota-attainment.md): a high ratio with most sellers below quota means quotas are too high.[^unsourced]
- **By company type:** below about $25,000 average deal size, AEs often also own renewal and expansion, so the ratio should use the whole quota they carry.[^bridgeae] For usage-based pricing, say whether quota is on committed or consumed revenue.[^unsourced]

## Pitfalls

- Mixing total contract value into the quota inflates the ratio.[^skok]
- The ratio means different things for new business, expansion and renewal quotas, since renewal commission is usually much lower.[^skok]

[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^bridge17]: The Bridge Group, "2017 SaaS AE metrics report", as published on For Entrepreneurs, 2017.
[^bridgesdr]: The Bridge Group, "2025 SDR models and metrics report", 2025-02-06.
[^consensus]: Consensus, "2026 sales engineering compensation and workload report", 2026-04-29 (vendor).
[^lemkin]: Lemkin, "8 top tips to building your very first sales comp plan", SaaStr, undated, about 2024 (practitioner).
[^skok]: Skok, "SaaS sales compensation: how to design the right plan", For Entrepreneurs, undated, about 2016 (practitioner).
[^poly]: Polychrome Capital, "Efficient growth deep dive: sales", 2023-09-12 (investor blog).
[^battery]: Binch, "Building your first sales compensation plan", Battery Ventures, 2025-01-23 (practitioner).
