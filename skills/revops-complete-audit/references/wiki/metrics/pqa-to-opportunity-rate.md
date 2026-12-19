---
type: Metric
title: "PQA conversion to opportunity"
description: "Share of product qualified accounts that a rep works and turns into an opportunity within an agreed time."
status: stable
tags: [lead-lifecycle, plg, hybrid-motion]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.pqa_to_opportunity_rate
x-revops-synonyms: ["PQA conversion rate"]
x-revops-hint: "Accounts that crossed the PQA threshold in the period with an opportunity opened within N days of crossing / all accounts that crossed; report the share contacted at all beside it."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, clock: calendar, window: period, cohort: entered_in_period, grain: account, splits: [segment], direction: higher_better }
sources:
  - { id: pocus, resource: /sources/pocus-pql-guide-2021.md }
  - { id: poyar, resource: /sources/pocus-poyar-pls-2023.md }
  - { id: ovpql, resource: /sources/openview-pql-guide.md }
  - { id: ovbench, resource: /sources/openview-product-benchmarks-2023.md }
  - { id: iconiq, resource: /sources/iconiq-gtm-2026.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: gu, resource: /sources/growth-unhinged-state-of-gtm-2026.md }
  - { id: f2p, resource: /sources/growth-unhinged-free-to-paid-2026.md }
x-revops-relations:
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: owned_by, to: /roles/marketing-operations.md, note: "owns the PQA threshold and its routing, as for MQLs" }
---

# PQA conversion to opportunity

## Definition

Of the accounts that crossed the product qualified account (PQA) threshold in a period, the share
that a rep contacted and turned into an opportunity, new or expansion, within an agreed number of
days. A PQA groups connected users to show an account's buying potential.[^poyar]

## Formula

- Numerator: PQAs with an opportunity opened within N days of crossing the threshold.
- Denominator: accounts that crossed the PQA threshold in the period.
- Report the share contacted at all beside it, so a low rate splits into "never worked" and "worked
  but not converted".

## When and how it is measured

Monthly, by lane and segment. Needs product usage joined to CRM accounts. A PQA can be measured as
the share of an account's users who are product-qualified; thresholds such as 50% or 80% need
testing.[^pocus]

## Benchmarks

No published benchmark for PQA-to-opportunity conversion was found. Nearby figures:

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| PQLs, practitioner guide | "Often" 15–30% conversion; no dataset given | undated; firm now closed | [^ovpql] | practitioner |
| PLG companies | Tracking PQLs or PQAs linked to 61% higher likelihood of fast growth (correlation) | 2023 survey | [^ovbench] | survey |
| High-growth B2B software | Free trial or proof of concept to paid about 50% (about 36% a year earlier) | 2026; 150+ GTM leaders | [^iconiq] | practitioner (investor survey) |
| AI-native against traditional SaaS | Trial-to-paid 56% against 32% at $100M+ ARR; 43% against 37% under $100M | 2025; ICONIQ survey of 205 executives, secondary summary | [^iconiq25] | practitioner (investor survey) |
| B2B products | Free-to-paid within six months median 8%; card-required trials about 30%; 80% of trial and 70% of freemium products add human touchpoints for enterprise users | Jan 2026; 200 products | [^f2p] | survey |
| GTM leaders | Product usage triggers outreach at 40% of respondents | 2026; 300 leaders | [^gu] | survey |

## What good looks like

- The PQA threshold is written down and tested against which accounts went on to buy.[^pocus]
- Reps work accounts (PQAs), not only single users, so they don't just chase the easiest
  prospects.[^poyar]
- PQA signals from existing customers go to customer success or expansion owners.[^pocus]
- **By company type:** small accounts can buy without a rep; larger ones usually need a person for
  procurement, legal and buy-in, so that is where a low rate costs most.[^poyar]

## Pitfalls

- If product data isn't joined to the account, PQAs can't be counted at all.
- A very strict threshold gives a high rate while good accounts never qualify.

[^pocus]: Pocus, "Definitive PQL guide, part 3", 2021-11-04.
[^poyar]: Pocus, "Product-led sales AMA with Kyle Poyar", 2023-02-20.
[^ovpql]: OpenView, "Your guide to product qualified leads", undated (read through an archive).
[^ovbench]: OpenView, "2023 Product Benchmarks Report", 2023 (read through an archive).
[^iconiq]: ICONIQ, "State of Go-to-Market 2026" (150+ GTM leaders).
[^iconiq25]: SaaStr (Lemkin), "Top 10 learnings from ICONIQ's 2025 B2B SaaS report", undated. Secondary summary of a 205-executive survey fielded April 2025.
[^f2p]: Growth Unhinged with ChartMogul and ProductLed, "A new look at free-to-paid conversion", 2026-02-04 (200 products).
[^gu]: Growth Unhinged, "2026 State of B2B GTM", 2026-10-14 (survey of 300 GTM leaders).
