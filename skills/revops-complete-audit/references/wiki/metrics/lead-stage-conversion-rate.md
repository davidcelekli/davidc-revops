---
type: Metric
title: "Lead stage conversion rate"
description: "Share of leads in one lifecycle stage that reach the next, measured by cohort."
status: stable
tags: [lead-lifecycle]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.marketing-demand.lead_stage_conversion_rate
x-revops-synonyms: []
x-revops-hint: "Cohort by the date leads entered the earlier stage, counting those reaching the later stage within a stated window (e.g. 90 days); never divide this month's stage changes by this month's entries."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: stated, cohort: entered_in_period, grain: lead, splits: [stage, source, segment, motion], direction: higher_better }
sources:
  - { id: vis, resource: /sources/visionary-funnel-benchmarks-2026.md }
  - { id: fw2018, resource: /sources/forrester-demand-waterfall-2018.md }
  - { id: lenny, resource: /sources/lenny-poyar-free-to-paid-2023.md }
  - { id: ebsta, resource: /sources/ebsta-pavilion-2025.md }
  - { id: iconiq, resource: /sources/iconiq-gtm-2026.md }
  - { id: mql13, resource: /sources/marketscale-13pct-mql-sql-2026.md }
  - { id: tunguz, resource: /sources/tunguz-vercel-lead-agent-2025.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/marketing-operations.md }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: measures, to: /areas/marketing.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
---

# Lead stage conversion rate

## Definition

For a pair of stages (MAL→MQL, MQL→SAL, SAL→SQL, SQL→SQO), the share of the leads that entered the
first stage in a period and later reached the second. Stage definitions are on
[Lead lifecycle](../connective/lead-lifecycle.md); marketing and sales must agree them for the rate
to mean anything.[^fw2018]

## Formula

- Numerator: leads in the cohort that reached the later stage within a stated window (for example
  90 days).
- Denominator: leads that entered the earlier stage in the cohort period.
- Count by cohort (when the lead entered the earlier stage), not by period (stage changes that
  happened this month), or the rates mix different leads.

## When and how it is measured

Monthly, by source, segment and motion, with n beside every rate.

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Agency client base, mostly mid-market and growth B2B | MQL→SQL median 13.7% (bottom quartile 5.2%, top 28.4%); SQL→opportunity 38.4%; opportunity→won 23.8% | Feb 2025–Feb 2026; 28,400 leads, 47 accounts | [^vis] | vendor |
| Same, by practice | MQL→SQL 21.4% with formal ICP scoring vs 9.8% without; 18.7% with written BDR-to-AE handoff criteria vs 11.2% without (correlations) | same | [^vis] | vendor |
| Vendor's customer base | MQL→SQL 68% (+32% on the prior report); no stage definitions given | 2025 report | [^ebsta] | vendor |
| High-growth B2B software, deeper AI adopters | Lead→MQL up 11% and MQL→SQL up 8% on AI-influenced pipeline; SQL and demo paths convert to paid at 30–40% | 2026; 150+ GTM leaders | [^iconiq] | practitioner (investor survey) |
| 2014 CRM dataset (provenance check) | The quoted "13% MQL→SQL" was lead→opportunity (about 84 days); opportunity→close 6% | traced 2026 | [^mql13] | practitioner |
| Vercel inbound agent | Lead→opportunity held flat against the human baseline | 2025; one company, self-reported | [^tunguz] | practitioner |
| Free-to-paid, product-led (adjacent funnel) | "Good" freemium self-serve 3–5%, with sales assist 5–7%; free trial 8–12%; accounts paying within six months | 2023 survey | [^lenny] | survey |

The figures differ five-fold mainly because the stage definitions differ. The agency excluded
companies with non-standard definitions and its data isn't public. Two figures sometimes quoted
alongside it, a 16.1% average and a 36% rate for intent-based MQLs, weren't on that page.

## What good looks like

- Stage definitions are written down and agreed by marketing and sales.[^fw2018]
- Any benchmark quoted names its stage definitions; the common 13% figure measured something
  else.[^mql13]
- BDR-to-AE handoff criteria are written down; in one agency's data, teams with them converted
  better (a correlation only).[^vis]
- **By company type:** product-led companies track free-to-paid on cohorts of new accounts, apart
  from the MQL funnel.[^lenny]

## Pitfalls

- Skipped stages (a hand-raiser jumping straight to SAL) inflate later rates unless counted as
  passing through.
- A changed MQL definition breaks the trend; date the change on the chart.
- Comparing with a benchmark that doesn't state its definitions.[^mql13]

[^vis]: Visionary Marketing, "Demand gen funnel benchmarks 2026", April 2026 (agency client data).
[^fw2018]: Forrester blog, "The Demand Waterfall: What Sales Operations Needs to Know", 2018-05-17.
[^lenny]: Poyar and Rachitsky, "What is a good free-to-paid conversion rate?", Lenny's Newsletter, 2023-08-01.
[^ebsta]: Ebsta and Pavilion, "2025 GTM benchmarks" (vendor).
[^iconiq]: ICONIQ, "State of Go-to-Market 2026" (150+ GTM leaders).
[^mql13]: MarketScale, "The oldest source for the 13% MQL to SQL benchmark never mentions MQLs", 2026-11-24.
[^tunguz]: Tunguz, "Vercel's AI sales agents", 2025-11-30 (self-reported).
