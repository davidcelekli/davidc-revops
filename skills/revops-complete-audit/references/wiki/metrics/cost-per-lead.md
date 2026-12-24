---
type: Metric
title: "Cost per lead (CPL)"
description: "Marketing spend in a period divided by the new, de-duplicated leads it produced, reported by channel and source."
status: draft
tags: [marketing, lead-lifecycle, efficiency]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.marketing-demand.cost_per_lead
x-revops-synonyms: ["CPL"]
x-revops-hint: "Lead-generation spend in the period ÷ new leads created in the same period, after removing duplicates and test records; say whether people costs are in, and never rank channels on CPL without their conversion to opportunities."
x-revops-spec: { kind: amount, unit: currency, aggregation: ratio_of_sums, window: period, cohort: created_in_period, grain: lead, excludes: [duplicates, test_accounts], splits: [channel, source], direction: lower_better }
sources:
  - { id: metadata, resource: /sources/metadata-b2b-benchmark-2026.md }
  - { id: fps, resource: /sources/firstpagesage-cost-per-lead-2026.md }
  - { id: intempt, resource: /sources/intempt-iconiq-gtm-2026-costs.md }
  - { id: sopro, resource: /sources/sopro-b2b-cpl-benchmarks-2026.md }
  - { id: onlycfo, resource: /sources/onlycfo-state-of-gtm-2026.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: hubattr, resource: /sources/hubspot-attribution-reports.md }
  - { id: skok, resource: /sources/skok-saas-metrics-2.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "spend and lead data; finance owns the cost ledger" }
  - { rel: input_to, to: /metrics/cost-per-opportunity.md, note: "CPL ÷ lead-to-opportunity rate gives cost per opportunity" }
---

# Cost per lead (CPL)

## Definition

What marketing pays for each new lead: lead-generation spend in a period divided by the leads that spend produced.[^metadata] It is a top-of-funnel cost. A cheap lead that never becomes an opportunity is not cheap, so CPL is read with conversion and with [cost per opportunity](../metrics/cost-per-opportunity.md).[^metadata] Sources do not agree on what a lead is: one agency counts a direct connection with an interested prospect by email, phone or introduction;[^fps] one ad vendor counts every lead its campaigns generate without defining it.[^metadata]

## Formula

- **Numerator:** lead-generation spend in the period.[^metadata] Say whether people and tool costs are included; counting only programme spend and not headcount is a known way to flatter acquisition costs.[^skok] This wiki's default is programme spend, with a fully loaded variant alongside.[^unsourced]
- **Denominator:** new lead records created in the same period, after removing duplicates and internal or test records.[^unsourced]
- **Window:** the reporting month or quarter; spend and leads from the same window.[^unsourced]
- **Blended vs channel:** blended CPL weights each channel by its share of leads; channel CPL uses that channel's spend and leads only.[^fps] One vendor weights channel figures by advertiser spend, so the biggest spenders count most.[^metadata]
- **Excluded:** duplicates and test accounts. Leads that existed before the period and were re-engaged are not new leads; report them separately.[^unsourced]

## When and how it is measured

Monthly by channel and source, from ad platform and finance spend joined to CRM lead records, through the [lead lifecycle](../connective/lead-lifecycle.md) stages. The CRM's attribution reports assign each lead to a source and campaign, and can be cut by UTM and asset.[^hubattr] Report CPL next to [lead stage conversion](../metrics/lead-stage-conversion-rate.md) and [cost per opportunity](../metrics/cost-per-opportunity.md) for the same channels.[^metadata]

## Benchmarks

All the figures found are vendor or agency data; no independent survey with a stated method reported CPL. Definitions of a lead differ, so compare only within one source.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| B2B advertisers, by paid channel | Spend-weighted CPL: Instagram $138, Facebook $145, LinkedIn $202, Google Ads $524 | 2025 campaigns; 153 advertisers, $57.6M spend, 211,000 leads | Metadata[^metadata] | vendor |
| Same, middle LinkedIn advertiser | $376 (advertisers ranked by their own CPL) | same | Metadata[^metadata] | vendor |
| Same, by LinkedIn format | Lead forms $193; landing pages $346 | same | Metadata[^metadata] | vendor |
| B2B SaaS | Paid $311; organic $193; blended $249 (from $237) | Updated 2026-12; agency data 2022–2026, 30 industries; company count not stated | First Page Sage[^fps] | vendor |
| B2B software, ICONIQ survey as read by a vendor | About $600–670, similar with or without AI embedded in GTM | Survey of 150+ GTM executives, January 2026; not checked against the report | Intempt[^intempt] | vendor |
| Outsourced multi-channel prospecting | $177 (from £135) | June 2025–May 2026; the vendor's own clients | Sopro[^sopro] | vendor |
| Same ICONIQ data, direction | Cost per lead fell year on year except in SMB | 2026 | OnlyCFO[^onlycfo] | practitioner |

**Where sources disagree.** B2B CPL runs from about $140 on paid social to over $500 on paid search in one vendor's data,[^metadata] and from $177 for outsourced prospecting[^sopro] to about $600–670 in a survey read.[^intempt] The spread comes from what counts as a lead and from whether a figure is spend-weighted, a median or an average.

### Named companies and their definitions

A full-text search of recent annual reports found no public software company disclosing its own CPL.[^unsourced]

## What good looks like

- CPL is reported by channel next to that channel's pipeline per dollar; in one vendor's data, retargeting cost slightly more per lead than cold prospecting ($196 against $187) but sourced far more pipeline per dollar.[^metadata]
- The definition of a lead and whether CPL is spend-weighted, a median or an average are written down; one vendor's middle LinkedIn advertiser paid $376 against a $202 spend-weighted figure.[^metadata]
- Paid and organic CPL are shown separately; in one agency's B2B SaaS data a paid lead cost 61% more than an organic one.[^fps]
- Duplicates and test records are removed before dividing.[^unsourced]
- **By company type:** platforms differ by more than double in one dataset (social $138–202, search $524),[^metadata] so a company that leans on search will show a higher CPL than one that leans on social without being less efficient; compare on cost per opportunity.[^metadata]

## Pitfalls

- **Cheap leads that never convert.** Targeting marketing on lead volume pushes CPL down and quality down with it; see [marketing measured on lead volume](../failure-modes/marketing-measured-on-lead-volume.md). In one vendor's 2025 data, lead volume rose 20% while the share of sellers missing quota rose from 69% to 78%; that shows the two can move apart, not that one caused the other.[^ebsta]
- **Different definitions of a lead.** A form fill, a hand-raiser and a direct introduction are different things; a CPL for one is not comparable with another.[^fps][^metadata]
- **Weighting.** A spend-weighted CPL and the middle advertiser's CPL from the same data differed by nearly double ($202 against $376).[^metadata]
- **Programme spend only.** Leaving out headcount makes acquisition costs look low; say what is in the numerator.[^skok]
- **Re-engaged records counted as new.** Old leads that fill in a new form inflate the denominator unless the CRM de-duplicates them.[^unsourced]

[^metadata]: Metadata, "2026 B2B paid media benchmark", 2026 (vendor; 2025 data).
[^fps]: Bailyn, "Average cost per lead by industry", First Page Sage, 2026-12-11 (agency).
[^intempt]: Chaudhary, "Your GTM team has seven jobs and three people", Intempt, 2026-07-31 (vendor; cites ICONIQ 2026).
[^sopro]: Welmans, "B2B cost per lead benchmarks", Sopro, 2026-12-07 (vendor).
[^onlycfo]: OnlyCFO, "2026 State of GTM benchmarks", 2026-03-25.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks", 2025 (vendor).
[^hubattr]: HubSpot, "Create attribution reports", 2026-12-04.
[^skok]: Skok, "SaaS Metrics 2.0", For Entrepreneurs, 2013-01-16.
[^unsourced]: The agent's reasoning; needs a source.
