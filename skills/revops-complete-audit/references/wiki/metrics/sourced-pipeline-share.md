---
type: Metric
title: "Sourced pipeline share"
description: "Share of new pipeline created by each source (marketing, business development, account executives, partners, the product, existing customers), with the channel recorded separately."
status: stable
tags: [marketing, sdr, lead-lifecycle, reporting]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
stale_after: "2027-12-11"
x-revops-id: revops.marketing-demand.sourced_pipeline_share
x-revops-synonyms: ["pipeline source mix", "sourced pipeline"]
x-revops-hint: "Credit each opportunity to the source recorded when it was created; leave out renewals and report value and count."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: period, cohort: created_in_period, grain: opportunity, excludes: [renewals, duplicates], splits: [source, segment], direction: context }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: iconiq, resource: /sources/iconiq-gtm-2026.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: gitmops, resource: /sources/gitlab-marketing-ops-change.md }
  - { id: hsattr, resource: /sources/hubspot-attribution-reports.md }
  - { id: sixsense, resource: /sources/6sense-buyer-experience-2025.md }
  - { id: gu, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
x-revops-relations:
  - { rel: measures, to: /areas/marketing.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "the definition is agreed across marketing, sales and finance" }
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "maintains the source fields and import rules" }
---

# Sourced pipeline share

## Definition

The share of new pipeline value, in a period, created by each source: marketing, business development (SDR/BDR) outbound, account executives' own prospecting, partners, the product (self-serve signals) and existing customers. The channel the demand came through (form, event, paid, partner referral and so on) is a separate field and a separate cut. Software attribution reports measure influence, not sourcing, and are labelled as such.[^hsattr]

## Formula

- Numerator: value of opportunities created in the period whose sourced-by field equals the source.
- Denominator: value of all opportunities created in the period.
- Window: by the month or quarter the opportunity was created.
- Excluded: renewals, unless the team reports them as a source; duplicate opportunities.
- Report value and count, because one large deal can swing a small source.[^unsourced]

## When and how it is measured

Monthly and quarterly, by segment and by channel, in the pipeline review. The sourced-by value is set when the record is created, and a lead source is required on import, as one public company enforces with a validation rule.[^gitmops] Attribution reports (first touch, last touch, linear, time decay, data-driven) are a different measure.[^hsattr]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| High-growth B2B software companies | Sales- and channel-generated pipeline together 60–80% of total; marketing-generated 15–20% (no separate channel figure) | 2026, 150+ GTM leaders | [^iconiq] | practitioner (investor survey) |
| Vendor's customer base | BDRs generate 27% of pipeline, AEs 19% | 2025, vendor dataset | [^ebstagtm] | vendor |
| Vendor's customer base | 52% of new revenue from existing accounts | 2024 data, published 2025 | [^ebsta] | vendor |
| Vendor's customer base, by channel | Channel efficiency, (win rate × ACV) ÷ cycle: partner referral 1.3x, organic inbound 1.2x, outbound 1.05x, events 0.78x, paid 0.68x | 2025, 655K opportunities | [^ebsta] | vendor |
| B2B companies by deal size (primary motion) | Under $5K: product-led 35%, inbound 17%. $5–50K: inbound 31%, outbound 25%. Over $50K: outbound 31%, inbound 24%, ABM 19% | Sept 2026, 300 GTM leaders, 25% AI-native | [^gu] | survey |
| Companies under $1M ARR | Founder-led sales is the primary motion for 44% (26% at $1–10M) | same | [^gu] | survey |
| B2B companies, channel use | Core channels: network and intros 62%, SEO 51%, founder or employee LinkedIn 50%; AI search core for 39%, up 11 points | same | [^gu] | survey |
| Rippling | Outbound drives over 50% of revenue, with a goal of 60% | undated talk, one company | [^rippling] | practitioner |
| HubSpot | Solutions Partners and referred customers about 49% of revenue, from about 25% of customers (revenue, not pipeline) | FY2025 filing | [^hubspot] | filing |

The sources disagree in method more than direction: ICONIQ and Ebsta measure pipeline, Growth Unhinged asks for each company's primary motion, and HubSpot reports revenue. No open benchmark splits inbound, outbound and partner pipeline by stage and motion.

## What good looks like

- Sourced-by and channel are two fixed-list fields on every opportunity (inference; no source states it).[^unsourced]
- A lead source is required on import, and automation that sets it goes through change management.[^gitmops]
- Pipeline from existing customers is reported as its own source, because it can be half of new revenue.[^ebsta]
- Channels are judged on pipeline quality as well as share.[^ebsta]
- **By company type:** high-growth companies see most pipeline from sales and partner channels;[^iconiq] partner-led platforms such as HubSpot must split partner-sourced from partner-influenced;[^hubspot] outbound-led companies such as Rippling track outbound share against a goal;[^rippling] small deals lean on product-led and inbound, large ones on outbound and ABM.[^gu]

## Pitfalls

- Counting influence as sourcing: touch-based attribution credits every team that touched a deal, so the shares add up to more than 100%.[^hsattr]
- Most buying happens before first contact, so "sourced" understates reach; read it with self-reported attribution.[^sixsense]
- A share can rise because other sources fell; read the absolute value too.[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^iconiq]: ICONIQ, "State of Go-to-Market 2026" (150+ GTM leaders).
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks" (vendor; 655K opportunities).
[^ebstagtm]: Ebsta and Pavilion, "GTM Benchmarks 2025", org-model pages (vendor).
[^gu]: Growth Unhinged, "2026 State of B2B GTM", 2026-10-14 (survey of 300 GTM leaders).
[^hubspot]: HubSpot, Form 10-K for fiscal 2025, filed 2026-02-11.
[^rippling]: SaaStr, "The revenue playbook: Rippling's top 3 growth tactics at scale", undated.
[^gitmops]: GitLab Handbook, "Marketing operations", modified 2026-11-04.
[^hsattr]: HubSpot Knowledge Base, "Create attribution reports", 2026-12-04 (vendor documentation).
[^sixsense]: 6sense, "2025 B2B Buyer Experience Report" (vendor; nearly 4,000 buyers).
