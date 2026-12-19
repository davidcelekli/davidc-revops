---
type: Metric
title: "Pipeline coverage"
description: "Open pipeline for a period divided by the target still to be closed in it."
status: stable
tags: [pipeline, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.pipeline_coverage
x-revops-synonyms: ["coverage ratio", "to-go coverage"]
x-revops-hint: "Accepted open pipeline closing in the period / (target - closed won to date), not / full target; remove stale deals, count deal types separately, and judge it against required coverage from past conversion."
x-revops-spec: { kind: multiple, unit: multiple, aggregation: ratio_of_sums, window: period, cohort: active_at_date, grain: opportunity, excludes: [unqualified_opportunities, stale_opportunities], splits: [deal_type], direction: context }
sources:
  - { id: kcov, resource: /sources/kellblog-coverage-not-inverse-win-rate.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: sloft, resource: /sources/salesloft-pipeline-coverage.md }
  - { id: k30, resource: /sources/kellblog-coverage-short-cycles.md }
  - { id: k3x, resource: /sources/kellblog-coverage-over-3x.md }
  - { id: ktogo, resource: /sources/kellblog-to-go-coverage-2021.md }
  - { id: kprog, resource: /sources/kellblog-pipeline-progression-2022.md }
  - { id: kthisnext, resource: /sources/kellblog-this-next-all-quarter-2021.md }
  - { id: ktri17, resource: /sources/kellblog-conversion-triangulation-2017.md }
  - { id: kenough, resource: /sources/kellblog-enough-pipeline.md }
  - { id: iconiq25, resource: /sources/saastr-iconiq-2025-top10.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: reviewed_in, to: /connective/revenue-forecasting.md, note: "weekly forecast call" }
  - { rel: leading_indicator_of, to: /metrics/quota-attainment.md, note: "coverage at the start of a period precedes bookings" }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "calculates required coverage from history" }
---

# Pipeline coverage

## Definition

Open, qualified pipeline due to close in a period, divided by what is still left to sell in it. Kellogg calls the in-quarter version "to-go coverage" and tracks it weekly.[^ktogo]

## Formula

- **Basic:** open pipeline with a close date in the period ÷ (target − already closed won).[^ktogo]
- **Required coverage** comes from history, not a rule: 1 ÷ the share of pipeline open at a fixed point in past periods (for example week 3) that closed won in them. 34% conversion means about 2.9 times.[^kcov]
- Count only accepted pipeline (for example SQO onward), with stale deals removed, and count new business, expansion and renewal separately.[^k3x][^sloft]

## When and how it is measured

- **Weekly in the quarter.** Rising to-go coverage means closing faster than losing; falling means slips, losses or no decisions outrun closes.[^ktogo]
- **On fixed days.** Snapshot on day 1 of each quarter, or after a scrub in week 2 so week 3 is clean, and keep at least a year of snapshots.[^kprog][^ktogo]
- **Over three horizons.** Read this-quarter, next-quarter and all-quarters pipeline together. A slip shows as this quarter down and next quarter up with the total flat.[^kthisnext]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Common rule | 3x, with no independent evidence behind it | rule of thumb | [^kcov][^sloft] | practitioner, vendor |
| Starting point, next quarter | 3.0x next-quarter coverage at the start of each quarter | 2021, one practitioner | [^kthisnext] | practitioner |
| Enterprise teams winning 15–25% | 4–7x | 2026, no dataset | [^sloft] | vendor |
| One enterprise software company | about 2.5x was enough to hit plan; week-3 conversion of 34% over 9 quarters implies about 2.86x | 2024, one company | [^kcov] | practitioner |
| Another example | week-3 conversion of about 25% implies about 4.0x | 2017, one company | [^ktri17] | practitioner |
| Inverse-win-rate rule, illustration | win rate 23% to 19% moves implied coverage from 4.3x to 5.3x | 2024 | [^kcov] | practitioner |
| One operator, 30% win rate | about 4.5x on clean pipeline; 6–7x in volume businesses or with many stale deals | 2026 interview | [^operator] | operator |
| B2B software, high AI adopters / others | 3.8x / 3.7x | ICONIQ 2025 via SaaStr (secondary) | [^iconiq25] | practitioner (investor survey) |
| Mixed B2B | pipeline generation +23% while revenue fell | 2024; 4.2 million opportunities | [^ebsta24] | vendor |
| Open deals per rep | enterprise 6–8 this quarter, 12–15 in total; corporate 10–12 and 15–20 | 2019, rough ranges | [^kenough] | practitioner |

The figures disagree on the multiple, not the method: survey averages near 3.7–3.8x, one company hitting plan on 2.5x, and an operator running 4.5x. The last Ebsta row is a warning that more pipeline did not bring more revenue in that dataset.[^ebsta24]

## What good looks like

- The target multiple comes from the team's own fixed-point conversion, and the calculation is written down.[^kcov]
- New business, expansion and renewal have separate figures, because expansion pipeline can convert close to or above 100%.[^k3x]
- Deals older than twice the average sales cycle are discounted or removed before coverage is reported.[^sloft]
- A target above 3x triggers a check for uncleaned pipeline, low-quality deals and accounts reps hold but don't work, before anyone asks for more pipeline.[^k3x]
- Each rep's coverage for next quarter is reviewed against target with a gap plan, as GitLab's monthly out-quarter reviews do.[^gitcmr]
- **By company type:** with cycles of about 30 days, measure monthly, not quarterly.[^k30][^kprog] Long enterprise cycles need a two-quarter view.[^sloft] Usage-priced businesses apply coverage to committed new business only.[^revengine]

## Pitfalls

- Stale deals and pushed close dates inflate coverage.[^sloft]
- One divided by win rate leaves out slipped deals and uses a win rate measured at the wrong moment.[^kcov]
- Hidden stage filters, placeholder values, rolling four-quarter views and forcing 3x as a target are common mistakes; 3x to-go is likely too high late in the quarter.[^ktogo][^kthisnext]

[^kcov]: Kellogg, "Target pipeline coverage is not the inverse of win rate", Kellblog, 2024-06-09.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^sloft]: Salesloft, "Pipeline coverage ratio", 2026-06-19 (vendor).
[^k30]: Kellogg, "What do pipeline coverage and forecast mean when your sales cycle is 30 days?", Kellblog, 2023-07-26.
[^k3x]: Kellogg, "What a pipeline coverage target of >3x says to me", Kellblog, 2021-03-13.
[^ktogo]: Kellogg, "Using to-go coverage to understand pipeline", Kellblog, 2021-04-30.
[^kprog]: Kellogg, "The pipeline progression chart", Kellblog, 2022-05-14.
[^kthisnext]: Kellogg, "Using this/next/all-quarter analysis to understand your pipeline", Kellblog, 2021-04-30.
[^ktri17]: Kellogg, "Using pipeline conversion rates as triangulation forecasts", Kellblog, 2017-11-14.
[^kenough]: Kellogg, "Do we have enough pipeline?", Kellblog, 2019-11-01.
[^iconiq25]: SaaStr, "Top 10 learnings from ICONIQ's 2025 B2B SaaS report", undated (secondary summary of an investor survey).
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^gitcmr]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas summarised, no text reused).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
