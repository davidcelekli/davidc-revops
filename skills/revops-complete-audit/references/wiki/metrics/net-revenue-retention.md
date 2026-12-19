---
type: Metric
title: "Net revenue retention (NRR)"
description: "Recurring revenue from an existing customer group at the end of a period, including expansion, as a share of what the same group paid at the start."
status: stable
tags: [renewals, expansion, retention, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
x-revops-id: revops.renewal-expansion.net_revenue_retention
x-revops-synonyms: ["NRR", "net dollar retention", "NDR", "dollar-based net expansion rate"]
x-revops-hint: "Cohort method over the trailing 12 months: only customers paying at the start; leave out customers who joined in the window and one-off amounts. Report next to GRR."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_sums, window: trailing_12m, cohort: start_of_window, grain: account, excludes: [new_customers_in_period, one_off_revenue, bookings_amounts], splits: [segment, pricing_model], direction: higher_better }
sources:
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: benchmarkit, resource: /sources/benchmarkit-2025.md }
  - { id: czforecast, resource: /sources/churnzero-renewal-forecast.md }
  - { id: czrev, resource: /sources/churnzero-revenue-leadership-2025.md }
  - { id: poyarannual, resource: /sources/poyar-annual-plans-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snows1, resource: /sources/snowflake-s1-2020.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: highalpha, resource: /sources/high-alpha-2025.md }
  - { id: alephbm, resource: /sources/aleph-benchmarkit-2026.md }
  - { id: mehta, resource: /sources/saastr-mehta-cs-2025.md }
  - { id: iconiqsw, resource: /sources/iconiq-state-of-software-2025.md }
  - { id: saascapgood, resource: /sources/saas-capital-good-retention-2025.md }
  - { id: chartmogul, resource: /sources/chartmogul-ai-churn-wave.md }
  - { id: a16zret, resource: /sources/a16z-ai-retention-2025.md }
  - { id: snow10q, resource: /sources/snowflake-10q-q3-fy27.md }
  - { id: ddog10k, resource: /sources/datadog-10k-2025.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: elastic, resource: /sources/elastic-10k-fy2026.md }
  - { id: gitlab10k, resource: /sources/gtlb-10k-fy2026.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: twilio10k, resource: /sources/twilio-10k-2025.md }
  - { id: frsh, resource: /sources/frsh-10k-2025.md }
  - { id: zoom10k, resource: /sources/zm-10k-fy2026.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: databricks, resource: /sources/databricks-5-4b-runrate-2026.md }
  - { id: atlassian, resource: /sources/atlassian-10k-fy2026.md }
  - { id: lovable, resource: /sources/techcrunch-lovable-2025-11.md }
  - { id: replit, resource: /sources/techcrunch-replit-2026-05.md }
  - { id: lenny, resource: /sources/lenny-good-retention-2020.md }
  - { id: ball, resource: /sources/clouded-judgement-q1-2025.md }
  - { id: cjdec25, resource: /sources/clouded-judgement-2025-12-26.md }
  - { id: kellogg2, resource: /sources/saastr-kellogg-churn-is-dead.md }
  - { id: kellogg, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: lemkin13, resource: /sources/saastr-csm-hire-early-2013.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "definition and reporting; finance co-owns it in many companies" }
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: input_to, to: /metrics/customer-lifetime-value.md, note: "LTV built on dollar retention" }
---

# Net revenue retention (NRR)

## Definition

Of the recurring revenue a group of customers paid at the start of a period, how much they pay at the end, counting churn, downgrades and expansion. It can be above 100% when expansion outweighs losses.[^saascap] Also called net dollar retention, the name Figma and Freshworks use.[^figma][^frsh] One filing calls its version dollar-based net expansion.[^twilio]

## Formula

- **Cohort method (used here):** recurring revenue at the end of 12 months from customers paying at the start ÷ recurring revenue from those same customers at the start.[^saascap]
- **Numerator:** starting revenue − churn − downgrades + upsell, cross-sell and price rises from the same customers.[^saascap][^czforecast]
- **Denominator:** recurring revenue from the cohort at the start.[^saascap]
- **Window:** trailing 12 months, reported monthly or quarterly, as Datadog does.[^ddog10k]
- **Excluded:** revenue from customers who joined during the period (Confluent states this exclusion);[^cflt] one-off and bookings-based amounts such as total contract value.[^kellogg]

## When and how it is measured

Monthly or quarterly, from billing data, next to [gross revenue retention](gross-revenue-retention.md) and [logo churn rate](logo-churn-rate.md).[^operator] A vendor's forecast version works on the amount up for renewal: (renewal forecast + upsell − downsell) ÷ amount up for renewal.[^czforecast] Report by contract size and pricing model.[^saascap][^benchmarkit]

## Benchmarks

The single home for NRR figures. Surveys are self-reported; public-company figures are each company's own definition and are not a norm (see the next table).[^saascap][^benchmarkit]

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Private B2B software, all sizes | median 101% | 2025; over 1,000 firms, none under $1M ARR | SaaS Capital[^saascap] | survey |
| By contract size | 106% above $250,000 ACV; 98% under $12,000 | same | SaaS Capital[^saascap] | survey |
| Contract value $25,000–50,000 | median 102%, top quartile 111%, bottom 97% | same | SaaS Capital[^saascapgood] | survey |
| By contract term | 103% multi-year, 101% annual, 100% month-to-month | same | SaaS Capital[^saascap] | survey |
| By funding | 104% bootstrapped, 101% equity-backed | same | SaaS Capital[^saascap] | survey |
| Private B2B SaaS | median 101% (105% in 2021) | 2025 report on 2024 data; 583 participants | Benchmarkit[^benchmarkit] | survey |
| By pricing model | median 110% for hybrid subscription plus usage, higher than either alone | 2025 | Benchmarkit[^benchmarkit] | survey |
| By pricing model | median 108% usage-based, 98% seat-based | 2026 report on 2025 data; vendor summary | Aleph[^alephbm] | vendor |
| Private SaaS by ARR band | median 100%, 104%, 103%, 103%, 101%; upper quartile 116%, 110%, 115%, 110%, 108% (under $1M, $1–5M, $5–20M, $20–50M, over $50M) | 2025; VC-published, self-reported | High Alpha[^highalpha] | survey |
| Private SaaS by contract value | median 94% ($5,000–10,000) to 107% ($10,000–15,000); 98% under $1,000, 104% at $50,000–100,000 | same | High Alpha[^highalpha] | survey |
| With and without a dedicated renewals function | 93% with, 97% without; authors think renewals get formalised where risk is already high | 2025; CS and revenue leaders | ChurnZero[^czrev] | vendor |
| Annual against monthly plans | 10–20 points higher for annual | 2025; self-serve plans, citing ChartMogul | Poyar[^poyarannual] | practitioner |
| Growth-stage portfolio | settling around 110–120% | 2025 | ICONIQ[^iconiqsw] | survey |
| Good and great, 12 months | about 110% / 130% enterprise; 90% / 110% SMB and mid-market land-and-expand; 100% / 120% bottom-up; 80% / 100% very small business | 2020; views of about 20 practitioners | Lenny's Newsletter[^lenny] | practitioner |
| Public cloud software | above 130% best, 115–130% good, below 115% subpar (above 120% best for SMB-focused) | 2025; one investor's rule of thumb | Clouded Judgement[^ball] | practitioner |
| Public cloud software | median 108% | week of 2025-12-26; public-company index, composition not stated | Clouded Judgement[^cjdec25] | practitioner |
| Rules of thumb | good NDR around 115%[^kellogg2]; top quartile 120% or more, down about 3 points[^mehta]; target 110–120% from the base[^lemkin13] | 2013–2025; individual views | SaaStr | practitioner |
| AI-native and B2B SaaS | median 48% AI-native, 82% B2B SaaS (upper quartile 97%), 49% B2C; AI-native 85% above $250 a month, 61% at $50–249, 32% under $50 | 2025; billing data skewed to small self-serve firms | ChartMogul[^chartmogul] | vendor |
| Early public filings | 158% (Snowflake, 2020); 167% dollar-based net expansion over six months (Twilio, 2016) | each company's own definition | S-1 filings[^snows1][^twilio] | filing |

**Where sources disagree.** "Top quartile" is 120% or more to one vendor CEO but 108–116% by band to High Alpha; investor rules of thumb (115–130% good) sit far above survey medians (about 101%), because they describe public or venture-backed winners.[^mehta][^highalpha][^ball][^saascap]

### Named companies and their definitions

Each company names and defines the metric differently. Compare a company only with itself over time, or with a cohort you rebuild on the same definition.

| Company | Type/lens | Metric as named | Their definition | Value | As of |
|---|---|---|---|---|---|
| Databricks | Data infrastructure, consumption, private | Net retention rate | Not stated in the release (company statement) | above 140% | February 2026[^databricks] |
| Figma | PLG to enterprise, seats plus AI credits | Net Dollar Retention | Current ARR of paid customers that had more than $10,000 ARR twelve months earlier ÷ their ARR then | 136% (134%, 122% earlier) | December 2025[^figma] |
| Snowflake | Consumption, capacity contracts | Net revenue retention rate | Product revenue, not ARR, over a trailing two years: year-two ÷ year-one product revenue for capacity customers active in year one's first month; non-users count as zero | 125%; 129% in October 2026 | January 2026[^snowflake][^snow10q] |
| MongoDB | Cloud consumption | Net ARR expansion rate | ARR at period end from customers of a year earlier ÷ all base-period ARR, churned customers included; usage ARR annualises 90 days (direct) or 30 days (self-serve) | about 121% | January 2026[^mongodb] |
| Datadog | Observability, usage plus subscription | Trailing 12-month dollar-based net retention | Trailing 12 months; ARR from the same set of customers compared with the year-ago period; rise attributed to usage growth | about 120%; low 120s in September 2026 | December 2025[^ddog10k][^ddog10q] |
| GitLab | Developer tools, seats plus usage | Dollar-Based Net Retention Rate | Reported only up to a 130% threshold; the actual figure is given when below 130% | 118% (123% a year earlier) | fiscal 2026[^gitlab10k] |
| Confluent | Hybrid subscription plus cloud consumption | Dollar-based NRR | Excludes new customers; cloud use counted as the last three months, annualised | 114% | December 2025[^cflt] |
| Elastic | Open-source plus cloud | Net Expansion Rate | Weighted average of the trailing twelve monthly expansion rates, including expansion, renewal, contraction and attrition | about 112% | April 2026[^elastic] |
| Twilio | API, mostly usage | Dollar-Based Net Expansion Rate | Revenue (not ARR) from active accounts in a quarter ÷ the same quarter a year earlier | 108% (104%, 103%) | 2025[^twilio10k] |
| Freshworks | SMB and mid-market service software | Net dollar retention rate | Not detailed on the source page; 104% in constant currency | 108% (103% a year earlier) | December 2025[^frsh] |
| HubSpot | SMB and mid-market, freemium | Net Revenue Retention | Method changed: 2024 is 101.8% on the new method, 102.2% on the old | 103.5% | 2025[^hubspot] |
| Zoom | Seat-based; Enterprise segment only | Net dollar expansion rate, Enterprise customers | Trailing 12 months, Enterprise customers only | 98% (98%, 101%) | January 2026[^zoom10k] |
| Atlassian | PLG-first hybrid | none | A text search of the filing found no NRR | — | fiscal 2026[^atlassian] |
| Lovable | AI-native app | Net dollar retention (CEO statement, unaudited) | Not given | above 100% | November 2025[^lovable] |
| Replit | AI-native app | NRR (CEO statement, unaudited) | Not given | as high as 300% in some cases | May 2026[^replit] |

## What good looks like

- NRR is always shown next to GRR, because expansion can hide churn.[^czforecast]
- It is reported by contract-size band and pricing model, against the benchmark for that band.[^saascap][^benchmarkit]
- Expansion, downgrade and churn are each forecast and reported separately, and they add up to the NRR movement.[^czforecast]
- The definition (cohort or renewal base, window, exclusions) is written down and shared by finance, customer success and sales.[^saascap][^gainsight][^kellogg2]
- For AI-native and other fast-churning cohorts, NRR is read from month 3, and month 12 ÷ month 3 is tracked as an early signal of NRR above 100%.[^a16zret]
- NRR at or above about 110% goes with faster growth in survey data, and is upper quartile in most ARR bands.[^saascapgood][^highalpha]
- **By company type:** larger contracts run higher NRR (106% above $250,000 against 98% under $12,000 at the median).[^saascap] Consumption leaders report 120–140% (Databricks, Snowflake, Datadog, MongoDB); SMB-heavy subscription software 103–108% (HubSpot, Freshworks); seat-based enterprise can fall below 100% (Zoom Enterprise 98%).[^databricks][^snow10q][^ddog10k][^mongodb][^hubspot][^frsh][^zoom10k] Hybrid pricing showed the highest median in one survey.[^benchmarkit] Usage-priced public companies report NRR well above survey medians, on their own definitions.[^snowflake][^twilio]

## Pitfalls

- **Expansion hides churn.** An NRR above 100% can sit on top of a falling GRR.[^czforecast]
- **Different bases.** Cohort NRR and renewal-base NRR are different numbers; one vendor's renewal tool uses the renewable amount as the base,[^gainsight] and one practitioner shows four ways to compute churn with very different results.[^kellogg2] Don't compare one with a benchmark built on the other.
- **Usage-priced numbers swing.** When customers control the timing of consumption, NRR moves with usage, not only with renewals.[^snowflake]
- **Correlation, not cause.** Survey comparisons such as dedicated renewals teams against none are correlations.[^czrev]
- **The usage window moves the number.** MongoDB annualises 90 days of usage for some customers and 30 for others; Confluent annualises three months. Shorter windows swing more.[^mongodb][^cflt]
- **Method changes.** HubSpot restated 2024 under a new method (101.8% against 102.2%); keep both for the overlap year.[^hubspot]
- **Thresholds hide the top.** GitLab reports only up to 130%; a figure at the threshold is a floor, not a value.[^gitlab10k]

[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09.
[^benchmarkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^czforecast]: Lu, "Customer renewal forecast", ChurnZero, 2023-05-25, updated 2025-12-17.
[^czrev]: ChurnZero, "2025 customer revenue leadership study", 2025-10.
[^poyarannual]: Poyar, "How to sell annual plans", 2025-06-18.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^snows1]: Snowflake, S-1, August 2020.
[^twilio]: Twilio, S-1, 2016-10-07.
[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^highalpha]: High Alpha, "2025 SaaS Benchmarks Report", 2025 (VC-published survey).
[^alephbm]: Aleph, "2026 SaaS benchmarks takeaways" (Benchmarkit 2025 data), undated (vendor summary).
[^mehta]: SaaStr, "The top 10 customer success metrics investors really care about in 2025", undated (Gainsight CEO).
[^iconiqsw]: ICONIQ, "State of Software 2025", 2025.
[^saascapgood]: SaaS Capital, "What is a good retention rate for a private SaaS company in 2025?", 2025-09-18.
[^chartmogul]: ChartMogul, "SaaS retention: the AI churn wave", 2025-12-10 (vendor).
[^a16zret]: Andreessen Horowitz, "AI retention benchmarks", 2025-09-10.
[^snow10q]: Snowflake, 10-Q for the quarter ended 2026-10-31, filed 2026-12-04.
[^ddog10k]: Datadog, 10-K for 2025, filed 2026.
[^ddog10q]: Datadog, 10-Q for the quarter ended 2026-09-30, filed 2026-11-04.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^elastic]: Elastic, 10-K for the fiscal year ended 2026-04-30, filed 2026.
[^gitlab10k]: GitLab, 10-K for fiscal 2026, filed 2026-03-17.
[^hubspot]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^twilio10k]: Twilio, 10-K for 2025, filed 2026.
[^frsh]: Freshworks, 10-K for 2025, filed 2026-02-26.
[^zoom10k]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^figma]: Figma, 10-K for 2025, filed 2026-02-18.
[^databricks]: Databricks, "Databricks grows >65% YoY, surpasses $5.4 billion revenue run-rate", 2026-02-09 (company statement).
[^atlassian]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^lovable]: TechCrunch, "Lovable says it's nearing 8 million users", 2025-11-10.
[^replit]: TechCrunch, interview with Replit's CEO, 2026-05-01.
[^lenny]: Rachitsky and Winters, "What is good retention?", Lenny's Newsletter, 2020-06-09.
[^ball]: Ball, "A look back at Q1 '25 public cloud software earnings", Clouded Judgement, 2025-06-17.
[^cjdec25]: Ball, "Clouded Judgement 12.26.25 - Exuberance returning", Clouded Judgement, 2025-12-26. Public-company medians.
[^kellogg2]: SaaStr, "Churn is dead, long live net dollar retention" (Kellogg), 2020.
[^kellogg]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
[^lemkin13]: SaaStr, "Customer success managers: hire early and no squishy goals", 2013.
