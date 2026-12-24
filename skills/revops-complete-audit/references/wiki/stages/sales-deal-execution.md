---
type: Stage
title: Sales and deal execution
description: "Layer 1 hub for sales and deal execution: running opportunities to signature, quoting, the deal desk, procurement and security review, pipeline rules and forecasting."
status: stable
x-revops-order: 2
tags: [stage, sales, pipeline, forecasting, deal-desk, cpq]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: ebsta25, resource: /sources/ebsta-pavilion-2025.md }
  - { id: gitkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: larkin, resource: /sources/larkin-hbs-wp-2013.md }
  - { id: kcov, resource: /sources/kellblog-coverage-not-inverse-win-rate.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: kazanjy, resource: /sources/lenny-kazanjy-founder-led-2022.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: consensus, resource: /sources/consensus-se-report-2026.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: forr24, resource: /sources/forrester-state-business-buying-2024.md }
  - { id: forr26, resource: /sources/forrester-state-business-buying-2026.md }
  - { id: gitproc, resource: /sources/gitlab-procurement.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: atl, resource: /sources/atlassian-10k-fy2026.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: mdbcall, resource: /sources/fool-mongodb-q4-fy24-call.md }
  - { id: gill, resource: /sources/gill-mongodb-usage-comp-2026.md }
  - { id: poyarusage, resource: /sources/poyar-usage-comp-2021.md }
  - { id: gabrisko, resource: /sources/saastr-databricks-gabrisko-top10-2026.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: rippling, resource: /sources/saastr-rippling-matt-plank.md }
  - { id: tnw, resource: /sources/tnw-openai-jarvis-fde-2026.md }
  - { id: a16zfde, resource: /sources/a16z-services-led-growth.md }
  - { id: anthropicjobs, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: a16zcio, resource: /sources/a16z-enterprise-ai-cio-2025.md }
  - { id: toast, resource: /sources/toast-10k-fy25.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: pricelever, resource: /sources/baker-marn-zawada-pricing-2010.md }
  - { id: kupside, resource: /sources/kellblog-upside-unlikely-2018.md }
  - { id: clozd, resource: /sources/clozd-crm-loss-reasons.md }
---

# Sales and deal execution

## Summary

This stage runs an opportunity from the moment an account executive (AE) accepts it to signature or loss: the selling itself, quotes, non-standard deal review, the buyer's procurement and security steps, the pipeline rules that keep deals honest, and the forecast built on them. It follows [Marketing and demand](marketing-demand.md) and hands signed deals to [Contract to cash](contract-to-cash.md).

What good looks like across the stage:

- **Stages are buyer-verified** and enforced by the CRM; close dates are honest. In one vendor's data, 31% of open opportunities were past their close date.[^ebsta24]
- **The buying group is reached early.** New-business deals involve about 8 stakeholders in one vendor's data, and engaging decision-makers in the first two stages went with win rates about 55% higher, a correlation.[^ebsta25]
- **Price is defended and exceptions are reviewed fast.** One public company's deal desk targets a reply within 6 business hours and averaged 8 h 16 min in one quarter.[^gitkpi] Quarter-end deals pulled in for commission reasons carried 6.2 points more discount at one software vendor.[^larkin]
- **Coverage comes from history, not the 3x rule:** one company hit plan on about 2.5 times coverage.[^kcov]
- **The forecast is kept apart from quota,** with written category rules, and accuracy is measured from a fixed snapshot; one practitioner wants the middle call within about ±3–5%.[^workato]

The main failures are stages that describe seller activity, stale pipeline, single-threaded deals, unclear discount authority, security review found late and a forecast built on gut feel. Sales operations, the deal desk, the CRM administrator and the RevOps leader share ownership.

## Areas and topics in this stage

- [Sales](../areas/sales.md): deal execution, the technical sale, seller roles by segment, usage-priced deals and founder-led selling.
- [CPQ and quoting](../areas/cpq-quoting.md): how a qualified opportunity becomes a priced, approved quote whose data reaches order, invoice and revenue.
- [Deal desk](../areas/deal-desk.md): who reviews non-standard deals, the approval matrix, service levels and custom-product requests.
- [Procurement, security and compliance review](../areas/procurement-security-review.md): the buyer's purchasing steps, security questionnaires, contract paper, DPAs and redlines.
- [Pipeline management](../connective/pipeline-management.md): the home of stage definitions, exit criteria, hygiene, coverage, win rate and loss reasons.
- [Revenue forecasting](../connective/revenue-forecasting.md): the home of forecast categories, methods and accuracy measurement.

## What good looks like

**Early-stage companies.** Founders sell until it repeats: first meetings turn into customers at a steady 15–25%, and the founder owns implementation.[^kazanjy][^koomen] Price comes from what the problem costs the buyer, and each pricing conversation is treated as an experiment.[^koomen]

**SMB, mid-market and enterprise.** Below about $25,000 average deal size, AEs also own renewal and expansion.[^bridgeae] Mid-market teams pool sales engineers in the common 3:1–5:1 AE-to-SE band and keep them off unqualified demos.[^consensus] Enterprise deals record a technical win before the commercial offer,[^gitwin] and each deal has a dated close plan covering procurement, security, legal and signature. Buying groups average about 13 people and procurement is a decision-maker 53% of the time (blog summaries of analyst surveys).[^forr24][^forr26] At one public company's own buying process, security, compliance and privacy reviews take 4–14 days each.[^gitproc]

**Product-led and hybrid companies.** Sales enters from product and billing thresholds; reps work only accounts with a realistic path to one, such as $20,000 a year at one company.[^posthog] Below a spend floor there is no negotiation: one product-led company allows no changes to standard terms under $20,000 a year and publishes its discount ladder.[^phrules] At Atlassian, sales expands large existing customers and does little prospecting.[^atl]

**Usage-based and data infrastructure.** Commitments, credits and overage replace seats.[^snowflake] Pay rewards new workloads and committed capacity rather than oversized commits; MongoDB changed its sales pay to reward new workloads.[^mdbcall][^gill] Commitments are sized to expected use.[^poyarusage] Databricks builds demos on data like the buyer's, not slide decks.[^gabrisko] Usage revenue is forecast as committed, expected and variable consumption, each as a range.[^revengine]

**Complex, services-heavy and AI companies.** Rippling adds product specialists only where buyer, economics and timing differ.[^rippling] Where deployment work is part of winning, deployment staff are measured on reaching production and a business metric, as at OpenAI,[^tnw] and services given away are tracked against gross margin.[^a16zfde] One AI lab's deal desk handles multi-year, consumption, commit and ramp structures.[^anthropicjobs] Enterprise AI buying now runs like traditional software buying, with security and cost weighted more (investor survey of CIOs).[^a16zcio]

**Vertical companies.** Toast organises sellers by customer size, type and geography.[^toast]

**Across all types.** Every financially significant term reaches finance before signature; one hardware company's material weakness came from terms outside its sales agreements.[^evolv] The price lever is large: a 1% price rise was worth about 8.7% of operating profit across large public companies.[^pricelever]

## Key metrics

| Metric | What it tells you | Headline benchmark |
|---|---|---|
| [Opportunity win rate](../metrics/opportunity-win-rate.md) | How often qualified deals close, by type | New business 19% against expansion 45% (vendor dataset)[^ebsta25] |
| [Pipeline coverage](../metrics/pipeline-coverage.md) | Whether there is enough pipeline to hit the number | One company hit plan on about 2.5 times[^kcov] |
| [Close-date push rate](../metrics/close-date-push-rate.md) | Whether close dates are honest | 31% of open opportunities past their close date (vendor data)[^ebsta24] |
| [Stakeholders per opportunity](../metrics/stakeholders-per-opportunity.md) | Whether deals are multi-threaded | About 8 on new-business deals (vendor data)[^ebsta25] |
| [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md) | Whether exception review slows deals | 8 h 16 min average against a 6-hour target, one company[^gitkpi] |
| [Average discount by band](../metrics/average-discount-by-band.md) | Whether discounting is controlled | 6.2 points more discount on pulled-in deals, one vendor[^larkin] |
| [Security review cycle time](../metrics/security-review-cycle-time.md) | Whether security review delays signature | 4–14 days per review at one company's buying process[^gitproc] |
| [Forecast category conversion](../metrics/forecast-category-conversion.md) | Whether commit and best case mean what they say | Commit about 90%, forecast 70%, upside 33% (one practitioner)[^kupside] |
| [Forecast accuracy](../metrics/forecast-accuracy.md) | How close the call was to the result | Middle call within about ±3–5% (one practitioner)[^workato] |
| [Loss reason quality](../metrics/loss-reason-quality.md) | Whether loss reasons can be learned from | CRM reasons matched buyers' accounts 15% of the time (vendor data)[^clozd] |

## Top failure modes

- [Stages describe seller activity, not buyer progress](../failure-modes/seller-activity-stages.md): the pipeline looks healthy until deals stall.
- [Stale pipeline left open](../failure-modes/stale-pipeline.md): dead deals inflate coverage and the forecast.
- [Single-threaded deals](../failure-modes/single-threaded-deals.md): one contact leaves and the deal dies.
- [Unclear discount authority](../failure-modes/unclear-discount-authority.md): discounts are approved by whoever is asked.
- [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md): promises finance and billing never see.
- [Security review found late](../failure-modes/security-review-found-late.md): a priced deal waits weeks on a questionnaire.
- [Forecast by gut, with no category rules](../failure-modes/forecast-without-category-rules.md): commit means whatever the rep hopes.
- [Quotes built outside the CRM](../failure-modes/quotes-outside-the-crm.md): the amount on the deal is not the amount on the paper.

## Handoffs in and out

Each handoff is defined on the area page it leaves; [Handoffs](../connective/handoffs.md#index-of-handoffs-defined-on-area-pages) indexes them and holds the service levels.

| Code | Direction | Crosses the stage boundary? | Defined on |
|---|---|---|---|
| SDR-H01, MKT-H02 | Business development or marketing → sales | In, from Marketing and demand | [SDR/BDR](../areas/sdr-bdr.md#handoffs), [Marketing](../areas/marketing.md#handoffs) |
| REN-H01 | Renewals and expansion → CPQ (renewal or expansion quote) | In, from Renewal and expansion | [Renewals and expansion](../areas/renewals-expansion.md#handoffs) |
| REN-H04 | Customer success → sales (net-new buyers found in existing accounts) | In, from Renewal and expansion | [Renewals and expansion](../areas/renewals-expansion.md#handoffs) |
| CPQ-H03 | Product → CPQ (a new product made quotable before launch) | In, from product (outside the funnel) | [CPQ](../areas/cpq-quoting.md#handoffs) |
| FIN-H04 | Finance → deal desk (accounting treatment of new structures) | In, from Contract to cash | [Finance](../areas/finance-revenue-recognition.md#handoffs) |
| SAL-H01 to SAL-H03, CPQ-H02, DDK-H03, DDK-H04 | Sales, CPQ and deal desk passing work among themselves | Inside the stage | [Sales](../areas/sales.md#handoffs), [CPQ](../areas/cpq-quoting.md#handoffs), [Deal desk](../areas/deal-desk.md#handoffs) |
| SAL-H04, CPQ-H04, DDK-H05, PSC-H05 | Signed deal, approved terms and review results → closed-won handoff | Out, to Contract to cash | the four area pages above and [Procurement](../areas/procurement-security-review.md#handoffs) |
| CPQ-H05 | Quote data → billing and finance | Out, to Contract to cash | [CPQ](../areas/cpq-quoting.md#handoffs) |
| DDK-H02, PSC-H06 | Deal desk → custom-product desk and engineering; product → legal, privacy and security | Out to, and in from, product and engineering | [Deal desk](../areas/deal-desk.md#handoffs), [Procurement](../areas/procurement-security-review.md#handoffs) |
| SAL-H05 | Rejected or lost opportunity → SDR or nurture | Out, back to Marketing and demand | [Sales](../areas/sales.md#handoffs) |

## Go deeper

- **Additional cases.** [CMS task order: Technical eligibility before price tradeoff](../cases/public-cms-technical-eligibility.md), [Allot: Product compatibility and margin at quote approval](../cases/public-allot-configurable-quotes.md), [M4 competition: Benchmarking time-series forecasts](../cases/public-m4-forecast-benchmarks.md), [Meritage Homes: Field coverage and seller incentives](../cases/public-meritage-field-coverage.md).
- **Templates:** [Opportunity stage definitions](../templates/opportunity-stage-definitions.md), [Pipeline hygiene checklist](../templates/pipeline-hygiene-checklist.md), [Forecast call agenda](../templates/forecast-call-agenda.md), [Discount approval matrix](../templates/discount-approval-matrix.md), [Deal desk intake form](../templates/deal-desk-intake-form.md), [Validation rule catalogue](../templates/validation-rule-catalogue.md), [MFN clause review](../templates/mfn-clause-review.md), [Who signs at the buyer](../templates/buyer-signing-authority-checklist.md), [Customer communication rule](../templates/customer-communication-rule.md).
- **Cases:** [GitLab's deal desk](../cases/public-gitlab-deal-desk.md), [a deal desk with a custom-product desk](../cases/operator-deal-desk-and-custom-product-desk.md), [MongoDB's usage comp](../cases/public-mongodb-usage-comp.md), [Snowflake's consumption model](../cases/public-snowflake-consumption-model.md).
- **Roles:** [Sales operations](../roles/sales-operations.md), [Deal desk](../roles/deal-desk.md), [CRM administrator](../roles/crm-administrator.md), [RevOps analyst](../roles/revops-analyst.md), [Enablement manager](../roles/enablement-manager.md), [RevOps leader](../roles/revops-leader.md).
- **Segments:** [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md), [Usage-based](../segments/usage-based.md), [Services-heavy](../segments/services-heavy.md), [Sensitive data](../segments/sensitive-data.md).
- **Further reading:** [Sales leadership, pipeline and forecasting](../further-reading.md#sales-leadership-pipeline-and-forecasting); [PLG, pricing and packaging](../further-reading.md#plg-pricing-and-packaging).

[^ebsta24]: Ebsta and Pavilion, B2B sales benchmarks 2024, 4.2 million opportunities from its customers' CRMs, 2024-02 (vendor).
[^ebsta25]: Ebsta and Pavilion, "2025 GTM benchmarks" (vendor; 655K opportunities).
[^gitkpi]: GitLab Handbook, "Deal desk and order management KPIs", fiscal 2023 data.
[^larkin]: Larkin, "The cost of high-powered incentives" (working paper), Harvard Business School, 2013-02-20.
[^kcov]: Kellogg, "Target pipeline coverage is not the inverse of win rate", Kellblog, 2024-06-09.
[^workato]: RevOps FM ep. 36, Workato's RevOps leader on scaling from $100M to $1B ARR, 2024 (self-reported).
[^kazanjy]: Lenny's Podcast, Pete Kazanjy, "Founder-led sales", 2022-12-15 (practitioner).
[^koomen]: Koomen, "Enterprise sales for founders", YC, 2024-07-08.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22 (survey).
[^consensus]: Consensus, 2026 Sales Engineering Compensation and Workload Report, 2026-04-29 (vendor survey).
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^forr24]: Forrester, "The State Of Business Buying, 2024", blog summary, 2024-12-04 (survey of more than 16,000 buyers).
[^forr26]: Forrester, "The State Of Business Buying" 2026, blog summary, 2026-01-21 (survey of nearly 18,000 buyers).
[^gitproc]: GitLab Handbook, "Procurement", modified 2026-11-04.
[^posthog]: PostHog Handbook, sales pages, undated.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^atl]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^snowflake]: Snowflake, Form 10-K for fiscal 2026, 2026-03-20.
[^mdbcall]: MongoDB, Q4 fiscal 2024 earnings call transcript, 2024-03-07.
[^gill]: Gill, "How to pay sales on usage", on MongoDB's compensation stages, 2026-04-28 (one former employee's account).
[^poyarusage]: Poyar, switching to usage-based pricing, TechCrunch, 2021-02-23.
[^gabrisko]: SaaStr, Databricks CRO Ron Gabrisko, top 10 learnings, 2026-11-28 (practitioner).
[^revengine]: RevOps Impact, "Forecasting in a usage based world", 2026-01-31.
[^rippling]: SaaStr, Rippling's growth tactics at scale, undated.
[^tnw]: TNW, "OpenAI's Colin Jarvis says enterprise AI is stuck on deployment, not models", 2026-09-23.
[^a16zfde]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^anthropicjobs]: Anthropic, GTM job postings, 2026 (company).
[^a16zcio]: Andreessen Horowitz, "How 100 enterprise CIOs are building and buying gen AI in 2025", 2025-06-10.
[^toast]: Toast, Form 10-K for the year ended 2025-12-31.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed March 2026.
[^pricelever]: Baker, Marn and Zawada (McKinsey), pricing article in IndustryWeek, 2010.
[^kupside]: Kellogg, "How to sales manage upside and unlikely deals", Kellblog, 2018-07.
[^clozd]: Clozd, "5 lies your CRM is telling you about your buyers", 2023-04-21 (vendor).
