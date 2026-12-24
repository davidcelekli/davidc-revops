---
type: Metric
title: "Marketing ROI"
description: "Margin attributable to marketing, net of marketing spend, divided by that spend; not the same as revenue-based return on ad spend."
status: draft
tags: [marketing, efficiency, attribution]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.marketing-demand.marketing_roi
x-revops-synonyms: ["return on marketing investment", "ROMI", "marketing return on investment"]
x-revops-hint: "(Incremental revenue from marketing × margin − marketing spend) ÷ marketing spend; use margin not revenue (that is ROAS), an attribution window longer than the sales cycle, and a holdout test where you can."
x-revops-spec: { kind: ratio, unit: percent, aggregation: formula, window: period, cohort: none, grain: company, excludes: [unattributed_customers], splits: [channel], inputs: [], direction: higher_better }
sources:
  - { id: masb, resource: /sources/masb-dictionary-mroi.md }
  - { id: roas, resource: /sources/masb-dictionary-roas.md }
  - { id: lewisrao, resource: /sources/lewis-rao-2015-qje-ad-returns.md }
  - { id: bnt, resource: /sources/blake-nosko-tadelis-2015-ecta-paid-search.md }
  - { id: gordon, resource: /sources/gordon-et-al-2019-mksc-ad-measurement.md }
  - { id: nielsen, resource: /sources/nielsen-annual-marketing-report-2024.md }
  - { id: sacksm, resource: /sources/sacks-saas-metrics-2021.md }
  - { id: b2bi, resource: /sources/linkedin-b2b-institute-95-5.md }
  - { id: iconiq26, resource: /sources/iconiq-gtm-2026.md }
  - { id: hubattr, resource: /sources/hubspot-attribution-reports.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "attribution and spend data; finance signs off the margin used" }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
---

# Marketing ROI

## Definition

The profit contribution attributable to marketing, net of marketing spend, divided by that spend, as defined in the Marketing Accountability Standards Board's dictionary after Farris and colleagues.[^masb] It answers whether a marketing dollar returned more than a dollar of margin. It is not return on ad spend (ROAS), which divides attributed sales (revenue) by ad cost and ignores margin.[^roas] A positive ROI is the usual test for whether spend was justified.[^masb]

## Formula

- **Standard form:** 100 × (incremental revenue attributable to marketing × contribution margin − marketing spend) ÷ marketing spend.[^masb] This wiki uses [gross margin](../metrics/gross-margin.md) where contribution margin is not available, and says which.[^unsourced]
- **Numerator:** incremental margin from customers marketing acquired or expanded, minus the spend. Incremental means revenue that would not have happened without the spend.[^masb][^unsourced]
- **Denominator:** marketing spend in the period, usually expensed when incurred.[^masb] Say whether people and tools are included.
- **Window:** the reporting period for spend; the revenue window must run longer than the sales cycle so that spend has time to produce deals, in the same way that CAC is lagged for the cycle.[^sacksm] See [sales cycle length](../metrics/sales-cycle-length.md).
- **Excluded:** customers not acquired by the spend being measured, such as organic or partner-sourced deals when measuring paid ROI.[^unsourced]
- **ROAS for contrast:** sales attributable to ads ÷ cost of ads.[^roas] A ROAS of 300% at a 40% margin is an ROI of 20%: (3 × 0.4 − 1) ÷ 1 (worked example).[^unsourced]

## When and how it is measured

Quarterly by channel, and yearly for the whole budget. Attributed revenue comes from CRM attribution reports, which offer first-touch, last-touch, linear, time-decay and data-driven models; each gives a different ROI.[^hubattr] Attribution only assigns credit; it does not show what would have happened without the spend. Randomised holdout tests do, and observational methods often fail to match them.[^gordon][^lewisrao]

## Benchmarks

There is no reliable cross-company benchmark for marketing ROI: it depends on margin, attribution model and window. What the evidence gives is how wide and how biased ROI estimates are.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| US retailers and brokerages, randomised ad tests | Median ROI confidence interval more than 100 percentage points wide | 2015; 25 field experiments, $2.8M digital spend | Lewis and Rao[^lewisrao] | research |
| eBay paid search, randomised | Brand-keyword ads: no measurable short-term benefit; non-brand: average returns negative because frequent buyers take most of the spend | 2015; large field experiments | Blake, Nosko and Tadelis[^bnt] | research |
| Facebook ad campaigns | Observational models often fail to reproduce experimental lift, even with rich controls | 2019; 15 experiments, 1.6 billion impressions | Gordon et al.[^gordon] | research |
| Marketers with budgets of $1M+ | 84% extremely or very confident in their ROI measurement (69% a year before); only 38% measure traditional and digital together | Dec 2023 fieldwork; nearly 2,000 marketers | Nielsen[^nielsen] | vendor |
| B2B marketers' expectations | 96% expected the main effect of a campaign within two weeks | Undated; platform-published research | LinkedIn B2B Institute[^b2bi] | research |

**Where sources disagree.** Marketers report high confidence in their ROI measurement,[^nielsen] while randomised studies find ROI is very hard to measure precisely and observational methods often overstate it.[^lewisrao][^gordon][^bnt]

### Named companies and their definitions

A full-text search of recent annual reports found no public software company disclosing a marketing ROI figure; [customer acquisition cost](../metrics/customer-acquisition-cost.md) is the usual disclosed efficiency measure.[^unsourced]

## What good looks like

- ROI is computed on margin, not revenue, and the margin used is stated; ROAS is labelled as ROAS.[^masb][^roas]
- The attribution window is longer than the sales cycle: ICONIQ's 2026 survey puts the average B2B software cycle at 19 weeks and up to 24 for deals of $100K or more, against marketers who expect results within two weeks.[^iconiq26][^b2bi]
- At least one channel a year is checked with a randomised holdout test, since observational attribution often misses the true effect.[^gordon][^bnt]
- Confidence intervals or ranges are reported with ROI; single-experiment intervals can exceed 100 points.[^lewisrao]
- **By company type:** brands with strong organic demand should test brand search first, because eBay's brand-keyword ads showed no short-term benefit;[^bnt] B2B companies with long cycles can track pipeline per dollar (benchmarks on [cost per opportunity](../metrics/cost-per-opportunity.md)) as a leading signal, but it is not ROI until [win rate](../metrics/opportunity-win-rate.md) and [gross margin](../metrics/gross-margin.md) are applied.[^unsourced]

## Pitfalls

- **Revenue instead of margin.** ROAS is computed on sales and reads far higher than ROI; a business with thin margins can have a high ROAS and a negative ROI.[^roas][^masb]
- **Attributed is not incremental.** Customers who would have bought anyway still get attributed credit; non-brand paid search at eBay looked profitable until tested, then showed negative average returns.[^bnt]
- **Window shorter than the sales cycle.** A two-week window on a 19-week cycle credits almost nothing to the spend that started the deals.[^b2bi][^iconiq26]
- **Model choice decides the answer.** First touch, last touch and time decay move credit between channels.[^hubattr]
- **Precision.** Even randomised tests give wide intervals; one quarter's ROI from a small test should not move budget on its own.[^lewisrao]

[^masb]: Marketing Accountability Standards Board, "Marketing return on investment", Universal Marketing Dictionary, undated (cites Farris et al., 2010).
[^roas]: Marketing Accountability Standards Board, "Return on ad spend (ROAS)", Universal Marketing Dictionary, undated.
[^lewisrao]: Lewis and Rao, "The unfavorable economics of measuring the returns to advertising", Quarterly Journal of Economics, 2015.
[^bnt]: Blake, Nosko and Tadelis, "Consumer heterogeneity and paid search effectiveness", Econometrica, 2015-01.
[^gordon]: Gordon, Zettelmeyer, Bhargava and Chapsky, "A comparison of approaches to advertising measurement", Marketing Science, 2019.
[^nielsen]: Nielsen, "Nielsen releases its 2024 Annual Marketing Report", 2024-04-25 (vendor survey).
[^sacksm]: Sacks and Ruby, "The SaaS metrics that matter", Craft Ventures, 2021-10-18.
[^b2bi]: Heath, "The 95-5 rule", LinkedIn B2B Institute, undated.
[^iconiq26]: ICONIQ Growth, "State of Go-to-Market 2026", undated.
[^hubattr]: HubSpot, "Create attribution reports", 2026-12-04.
[^unsourced]: The agent's reasoning; needs a source.
