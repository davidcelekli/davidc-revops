---
type: Segment
title: "Usage-based"
description: "Fees that rise and fall with measured consumption."
status: stable
tags: [segment, model]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
sources:
  - { id: metering, resource: /sources/stripe-meter-event-recording.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: a16z, resource: /sources/a16z-usage-based-comp-2024.md }
  - { id: a16zpod, resource: /sources/a16z-usage-predictable-revenue.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: snowcall, resource: /sources/snowflake-q1-fy2026-call.md }
  - { id: snow10k, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snow10q, resource: /sources/snowflake-10q-q3-fy27.md }
  - { id: dbx, resource: /sources/databricks-5-4b-runrate-2026.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: mdb10q, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: cfltcall, resource: /sources/cflt-q3-2025-call.md }
  - { id: estc, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: twlo, resource: /sources/twilio-10k-2025.md }
  - { id: anthropic, resource: /sources/anthropic-series-g-2026.md }
  - { id: openai, resource: /sources/openai-next-phase-enterprise-2026.md }
  - { id: degnan, resource: /sources/captivateiq-degnan-snowflake-comp-2026.md }
  - { id: gill, resource: /sources/gill-mongodb-usage-comp-2026.md }
  - { id: mdbcall, resource: /sources/fool-mongodb-q4-fy24-call.md }
  - { id: bmkit, resource: /sources/benchmarkit-2025.md }
  - { id: aleph, resource: /sources/aleph-benchmarkit-2026.md }
  - { id: metronome, resource: /sources/metronome-state-ubp-2025.md }
  - { id: glassslipper, resource: /sources/a16z-glass-slipper.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
---

# Usage-based

## Definition

Working definition: Fees that rise and fall with measured consumption.[^unsourced]

## How practice differs

- **Contracts:** most large usage sellers still sign commitments.[^snow10k][^cflt] Snowflake sells capacity contracts of one to four years or on-demand use billed monthly in arrears, and consumption often runs ahead of the commitment.[^snow10k] Confluent sells pay-as-you-go with no commitment, or annual and multi-year contracts that draw down a committed dollar amount.[^cflt]
- **What counts as ARR:** there is no single definition.[^mdb10q][^snow10k] MongoDB annualises the last 90 days of usage for directly sold customers and the last 30 days for self-serve ones.[^mdb10q] Snowflake measures net retention on product revenue over a two-year window, not on ARR.[^snow10k] So compare companies only on the metric each one names.
- **Pay:** the plan has to say whether sellers are paid on commitments or on consumption.[^snow10k] Snowflake's 10-K says pay plans must push both more consumption and new capacity contracts.[^snow10k] MongoDB moved through three crediting schemes after its cloud product launched.[^gill] Each fixed one problem and caused another: oversized commits, renewals pulled forward, then higher quotas.[^gill] MongoDB's CFO said in 2024 it had made upfront commitments matter less in sales pay.[^mdbcall] Snowflake's former CRO would not pay on on-demand use, and warns that dropping new-logo targets let reps drift to the installed base.[^degnan]
- **Volatility:** Twilio says its mostly usage-based revenue is more exposed to macro conditions than subscription revenue.[^twlo] Confluent says its shift to a consumption-oriented sales model will temper net retention in the near term.[^cflt] Datadog reported lower usage by its largest customer in Q3 2026.[^ddog10q]
- **Customer tiers by spend:** usage companies track customers above a spend line rather than logos. That is how they show land-and-expand working (see the table).[^snow10k][^ddog10q][^dbx]
- **How AI labs, data infrastructure and AI-native apps fit:**
  - **Data infrastructure** is the reference case for this segment: Snowflake, Databricks, Datadog, MongoDB, Confluent and Elastic all report usage-driven expansion.[^snow10k][^dbx][^ddog10q][^mdb10q][^cflt][^estc]
  - **AI labs** sell API usage at very large volume.[^openai] OpenAI's APIs processed over 15 billion tokens a minute in April 2026.[^openai] Anthropic's customers spending over $1 million a year grew from about a dozen to over 500 in two years.[^anthropic] Both also sell seats, so see [Hybrid pricing](hybrid-pricing.md) and [API product](api-product.md).[^anthropic]
  - **AI-native apps:** for those that mix seats and usage, see [Hybrid pricing](hybrid-pricing.md). Model APIs show cohort retention that varies by model.[^glassslipper] In one practitioner analysis, about 40% of one model's May 2025 cohort was retained at month 4.[^glassslipper]

For how the RevOps team is staffed in this segment, see [RevOps team design](../connective/revops-team-design.md).

### Named examples

| Company | What they do | Number | Source |
|---|---|---|---|
| Snowflake (data infra) | Capacity contracts plus on-demand; self-service trials for engineers, direct sales for executives | Net revenue retention 125% at Jan 2026 (two-year product-revenue method); 733 customers above $1M trailing product revenue, about 68% of product revenue | [^snow10k] |
| Snowflake, latest quarter | Same model | Net revenue retention 129% at Oct 2026; 906 customers above $1M (687 a year earlier) | [^snow10q] |
| Databricks (data infra, private) | Consumption at scale | $5.4B run-rate, net retention above 140%, over 800 customers above $1M and over 70 above $10M (Feb 2026, company figures) | [^dbx] |
| Datadog (observability) | Land-and-expand, customers expand self-service | About 4,860 customers above $100k ARR held 91% of ARR; trailing net retention in the low 120s (Sep 2026) | [^ddog10q] |
| MongoDB (data infra) | Self-serve cloud billed monthly in arrears; sales-led annual contracts | Cloud product 77% of Q3 FY27 revenue; 3,080 customers above $100k ARR | [^mdb10q] |
| Confluent (data infra) | Pay-as-you-go or committed drawdown; cloud commits drawn down via marketplaces | Net retention 114% at Dec 2025; gross retention close to 90% (CFO, Q3 2025) | [^cflt][^cfltcall] |
| Elastic (search, data infra) | Sign-up without sales, low-touch nurture, cloud marketplaces | Net Expansion Rate about 111% at Oct 2026 | [^estc] |
| Twilio (communications API) | Mostly usage-based revenue | Dollar-based net expansion 108% in 2025 (revenue-based method) | [^twlo] |
| Anthropic (AI lab) | API usage plus seats, sold on three clouds | $14B run-rate (Feb 2026, company figure); customers above $1M a year rose from about 12 to over 500 in two years | [^anthropic] |

## What good looks like

- **Meter to invoice is auditable:** for token, API or other metered pricing, retain event identity, usage time, ingestion time, meter unit and price version. Reconcile raw accepted units to the rated total and final invoice by customer, meter and service period. Break out retries, late arrivals, bundled allowances and credits before calling a difference [unbilled usage](../metrics/unbilled-usage-rate.md). Stripe's documentation illustrates how metered and invoiced usage can diverge after finalization.[^metering]

- **ICP and leads:** automated product and billing thresholds trigger sales outreach, so usage spikes do not go unseen.[^posthog] Customer counts above a spend line ($100k or $1M) are reported each quarter, as Snowflake, Datadog and MongoDB do.[^snow10k][^ddog10q][^mdb10q]
- **Pipeline:** qualification also estimates expected consumption, though no settled method exists.[^a16zpod] Coverage is measured on committed new business, and expansion is forecast from usage.[^revengine]
- **Pay:** sellers are paid for the stages they influence.[^a16z] Renewals pay on the increase only, with nothing for automatic renewals.[^operator] The plan states whether it credits commit, run rate or the greater of the two, and its known side effect.[^gill] A new-logo target stays in place so expansion does not crowd it out.[^degnan]
- **Forecasting:** a finance-led consumption forecast with committed, expected and variable consumption as ranges.[^revengine] One public company revises it each quarter.[^snowcall] Consumption error is reported apart from bookings, and visibility is accepted as limited.[^mongodb]
- **Benchmarks to check against:**
  - Median gross retention was 92% for usage-based pricing against 88% for subscription and hybrid, and median growth 44% against 25% (Benchmarkit 2025 survey of private B2B SaaS).[^bmkit]
  - Median net retention was 108% for usage-based against 98% for seat-based companies (vendor summary of the 2026 Benchmarkit report).[^aleph]
  - Scaled public data-infrastructure companies reported net retention from about 111% to 129% in late 2026 (Elastic, Datadog, Snowflake), each on its own method.[^estc][^ddog10q][^snow10q] Databricks reports above 140% (company figure).[^dbx]
  - Usage pricing is widespread: 85% of 100 SaaS companies used it in some form in one vendor survey.[^metronome]
- **By company type:** compared with [seat subscription](seat-subscription.md), coverage applies to committed new business only, and expansion is forecast from usage, not pipeline.[^revengine] Data infrastructure (Snowflake, Datadog) lands through self-service and expands through sales.[^snow10k][^ddog10q] API sellers such as Twilio carry more macro risk than subscription sellers.[^twlo]

### Evidence gaps

- No source compares commit-based with consumption-based quota crediting on outcomes.
- No primary Databricks, Datadog or Elastic sales-pay disclosure has been read.

[^unsourced]: Working definition, to be replaced by a sourced one in research.
[^a16z]: Andreessen Horowitz, "Usage-based sales compensation", 2024-02-08.
[^a16zpod]: Andreessen Horowitz podcast, "Predictable revenue and usage-based pricing", 2024-06-10.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^snowcall]: Snowflake, first-quarter fiscal 2026 earnings call, corrected transcript, 2025-05-21.
[^snow10k]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^snow10q]: Snowflake, 10-Q for the quarter to 31 October 2026, filed 2026-12-04.
[^dbx]: Databricks, "Databricks grows >65% YoY, surpasses $5.4 billion revenue run-rate", company announcement, 2026-02-09.
[^ddog10q]: Datadog, 10-Q for the quarter to 30 September 2026, filed 2026-11-04.
[^mdb10q]: MongoDB, 10-Q for the quarter to 31 October 2026, filed 2026-12-01.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^cfltcall]: Confluent, Q3 2025 earnings call transcript, 2025-10-27.
[^estc]: Elastic, 10-Q for the quarter to 31 October 2026, filed 2026-11-20.
[^twlo]: Twilio, 10-K for 2025.
[^anthropic]: Anthropic, "Anthropic raises $30 billion Series G", company announcement, 2026-02-12.
[^openai]: OpenAI, "The next phase of enterprise AI", 2026-04-08.
[^degnan]: CaptivateIQ, "Chris Degnan on the comp mistakes fast-growing companies make", 2026-07-23 (one former CRO's account).
[^gill]: Gill, "How to pay sales on usage", 2026-04-28 (one former sales-operations leader's account).
[^mdbcall]: MongoDB, Q4 fiscal 2024 earnings call transcript, 2024-03-07.
[^bmkit]: Benchmarkit, "2025 B2B SaaS performance metrics benchmarks", 2025.
[^aleph]: Aleph, "2026 SaaS benchmarks takeaways" (vendor summary of the Benchmarkit report), undated.
[^metronome]: Metronome, "State of usage-based pricing 2025", vendor survey, 2025.
[^glassslipper]: Andreessen Horowitz, "The Cinderella glass slipper effect: retention rules in the AI era", 2025-12-08.
[^posthog]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^metering]: Stripe Billing meter event recording.
