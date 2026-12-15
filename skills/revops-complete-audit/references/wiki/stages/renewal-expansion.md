---
type: Stage
title: Renewal and expansion
description: "Layer 1 hub for renewal and expansion: keeping and growing revenue from existing customers, renewal ownership and timing, churn classification, usage renewals and retention metrics."
status: stable
x-revops-order: 5
tags: [stage, renewals, expansion, retention, churn]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: glrenew, resource: /sources/gitlab-csm-renewals.md }
  - { id: lemkin, resource: /sources/saastr-sales-renewals.md }
  - { id: coop, resource: /sources/revopscoop-who-owns-renewals-2025.md }
  - { id: saascap, resource: /sources/saas-capital-retention-2025.md }
  - { id: cz23, resource: /sources/churnzero-cs-leadership-2023.md }
  - { id: tunguzcs, resource: /sources/tunguz-cs-guide-2025.md }
  - { id: bridgeae, resource: /sources/bridge-group-ae-2026.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: meddiccnrr, resource: /sources/meddicc-nrr-use-case.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: workday, resource: /sources/wday-10k-fy2026.md }
  - { id: glcomm, resource: /sources/gitlab-commercial-enablement.md }
  - { id: zoom10k, resource: /sources/zm-10k-fy2026.md }
  - { id: phsales, resource: /sources/posthog-sales-handbook.md }
  - { id: dietrich, resource: /sources/lenny-dietrich-atlassian-2023.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: frsh, resource: /sources/frsh-10k-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: degnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: databricks, resource: /sources/databricks-5-4b-runrate-2026.md }
  - { id: snow10q, resource: /sources/snowflake-10q-q3-fy27.md }
  - { id: ddog10k, resource: /sources/datadog-10k-2025.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: ddog10q, resource: /sources/datadog-10q-q3-2026.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: chartmogul, resource: /sources/chartmogul-ai-churn-wave.md }
  - { id: a16zret, resource: /sources/a16z-ai-retention-2025.md }
  - { id: lovable, resource: /sources/techcrunch-lovable-2025-11.md }
  - { id: tsia, resource: /sources/tsia-renewal-ownership-2020.md }
  - { id: czforecast, resource: /sources/churnzero-renewal-forecast.md }
  - { id: ascarza, resource: /sources/ascarza-retention-futility-2018.md }
  - { id: gljobs, resource: /sources/gitlab-sales-job-families.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
---

# Renewal and expansion

## Summary

This stage covers how a company keeps and grows revenue from customers it already has: when renewal work starts, who owns renewals, upsell and cross-sell, how the renewal record is created and closed, how churn is classified, how usage contracts renew early, and how retention is reported. It follows [Delivery and customer success](delivery-customer-success.md) and loops back into [Sales and deal execution](sales-deal-execution.md) for expansion quotes and for new buyers found in existing accounts, and into [Contract to cash](contract-to-cash.md) for renewed terms.

What good looks like across the stage:

- **A renewal record exists from day one.** Closing a new-business deal creates the renewal opportunity at once, by automation (operator practice).[^operator][^sfben]
- **Work starts at a written point.** In the operator's teams that was 120 days before renewal, earlier for at-risk accounts;[^operator] one public company prompts planning four months out and contacts the customer ten weeks out.[^glrenew]
- **Owners are written down by segment.** Practitioners agree sales should not own simple renewals, but disagree on whether finance, operations or customer success should.[^lemkin][^coop]
- **Every loss is classified** as avoidable or unavoidable, with a reason and an explanation (operator practice).[^operator]
- **Retention is read as a set.** Gross revenue retention (GRR), net revenue retention (NRR) and logo churn are reported together by contract size; 2025 survey medians were 91% GRR and 101% NRR.[^saascap]

The main failures are renewals not created at close, renewals worked late, unclassified churn, unclear expansion ownership and contact only at renewal. CSMs, renewal teams or account managers run the work; customer success operations or the RevOps leader own the process, fields and codes. This stage is the home of the **renewal ownership** rule.

## Areas and topics in this stage

- [Renewals and expansion](../areas/renewals-expansion.md): the stage's one area, and the home of the renewal ownership rule, renewal timing, churn codes and usage renewals.
- Topics owned elsewhere that this stage depends on: renewal and expansion stages and coverage on [Pipeline management](../connective/pipeline-management.md); the renewal, expansion and consumption forecast on [Revenue forecasting](../connective/revenue-forecasting.md); health and contact cadence on [Customer success](../areas/customer-success.md); renewal credit in pay on [Go-to-market planning, quotas and compensation](../connective/gtm-planning-quotas.md).

## What good looks like

**Early-stage companies.** CS owns renewals at 75% of companies under $5M revenue in one vendor survey.[^cz23] A named renewal owner is enough; under about 50 customers, one account manager can hold them all.[^coop]

**SMB and transactional.** For many small, sticky renewals, finance or operations sends and automates renewals; one founder did this past $20M ARR.[^lemkin] Only at-risk or expanding accounts get a worked opportunity.[^tunguzcs] Below about $25,000 average deal size, AEs often own renewal and expansion as well.[^bridgeae]

**Mid-market.** Work starts about 120 days out, after check-ins every few weeks (operator practice).[^operator] The warning sign is a first renewal conversation in the final month.[^gainsight]

**Enterprise and complex deals.** Dedicated renewal teams or account management are more common.[^cz23] Each renewal is a deal of its own, with champion and economic buyer re-confirmed.[^meddiccnrr] Enterprise systems of record hold 95–98% GRR, as at ServiceNow and Workday.[^servicenow][^workday]

**Seat subscription.** Renewal turns on seats and tier; one public company reviews licence use at day 270, before the quote.[^glcomm] Seat-based enterprise NRR can fall below 100%: Zoom's enterprise segment was 98%.[^zoom10k]

**Product-led and hybrid.** Self-serve accounts renew in billing, and usage thresholds route growing accounts to a person.[^phsales] Atlassian's first sales team focused on renewals.[^dietrich] SMB-heavy subscription software reports NRR around 103–108%, as at HubSpot and Freshworks.[^hubspot][^frsh]

**Usage-based and data infrastructure.** Customers control when they consume, so commitment burn is tracked and fast burn opens an early renewal (operator practice).[^operator][^snowflake] Rollover terms can make renewal quotas unreachable, as at early Snowflake.[^degnan] Consumption leaders report NRR of 120–140%: Databricks above 140% (company statement), with Snowflake, Datadog and MongoDB in that range.[^databricks][^snow10q][^ddog10k][^mongodb] The usage window moves the number: Confluent annualises three months of cloud use and excludes new customers.[^cflt] Datadog reports 41% of customers on six or more products.[^ddog10q] Usage renewals are forecast as committed, expected and variable consumption.[^revengine]

**AI-native companies.** Retention is far lower at the bottom of the market: in one vendor's billing data, median GRR for AI-native tools under $50 a month was 23%, against 70% above $250.[^chartmogul] For fast-churning cohorts, read NRR from month 3 and track month 12 ÷ month 3 as an early signal.[^a16zret] Lovable's CEO stated net dollar retention above 100% (unaudited).[^lovable]

**Across all types.** In one 2020 quick poll, 52% of companies had renewal specialists own renewals, 28% CSMs and 18% sales.[^tsia] NRR can hide churn behind expansion, while GRR keeps it visible.[^czforecast] Judge save plays by whether they change outcomes: the riskiest customers are not always the best targets.[^ascarza] One public company has a separate renewals operations analyst job family.[^gljobs]

## Key metrics

| Metric | What it tells you | Headline benchmark |
|---|---|---|
| [Gross revenue retention (GRR)](../metrics/gross-revenue-retention.md) | Revenue kept, before expansion | Median 91%, private B2B software, 2025[^saascap] |
| [Net revenue retention (NRR)](../metrics/net-revenue-retention.md) | Revenue kept plus expansion | Median 101%, private B2B software, 2025[^saascap] |
| [Logo churn rate](../metrics/logo-churn-rate.md) | Share of customers lost | 7 points of a 10% median revenue loss came from customers leaving (secondary summary)[^keybanc] |
| [Renewal opportunity lead time](../metrics/renewal-opportunity-lead-time.md) | How early renewal work starts | Work starts at day 270 of an annual term, one company[^glcomm] |
| [Commitment burn rate](../metrics/commitment-burn-rate.md) | How fast a usage commitment is consumed | Fast burn made early renewal with a bigger commitment more likely (operator practice)[^operator] |

## Top failure modes

- [Renewal not created when the deal closes](../failure-modes/renewal-not-created-at-close.md): renewals are found late, by someone reading a contract.
- [Renewals worked late, through new-business stages](../failure-modes/renewals-worked-late.md): the first conversation happens in the last month.
- [Churn not classified](../failure-modes/churn-not-classified.md): nobody can say which losses were avoidable.
- [Unclear ownership of expansion](../failure-modes/unclear-expansion-ownership.md): CS and sales fight over, or both ignore, upsell.
- [Customers contacted only at renewal](../failure-modes/contact-only-at-renewal.md): risk shows up too late to save.
- [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md): renewals paid like new business, or not at all.
- [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md): commitments forecast as if they were consumption.

## Handoffs in and out

Each handoff is defined on the area page it leaves; [Handoffs](../connective/handoffs.md#index-of-handoffs-defined-on-area-pages) indexes them and holds the service levels.

| Code | Direction | Crosses the stage boundary? | Defined on |
|---|---|---|---|
| CWH-H06 | Closed won → renewals (the renewal opportunity) | In, from Contract to cash | [Closed-won handoff](../areas/closed-won-handoff.md#handoffs) |
| BIL-H03 | Billing → renewals (invoices, usage and payment history) | In, from Contract to cash | [Billing](../areas/billing-collections.md#handoffs) |
| CSM-H01, CSM-H02, CSM-H03 | Renewal readiness, expansion signals and churn records | In, from Delivery and customer success | [Customer success](../areas/customer-success.md#handoffs) |
| REN-H01 | Renewal or expansion quote → CPQ | Out, back to Sales and deal execution | [Renewals and expansion](../areas/renewals-expansion.md#handoffs) |
| REN-H02 | Renewed terms → billing | Out, back to Contract to cash | [Renewals and expansion](../areas/renewals-expansion.md#handoffs) |
| REN-H03 | Renewal, expansion and churn forecast → forecasting | Out, to the RevOps operating system | [Renewals and expansion](../areas/renewals-expansion.md#handoffs) |
| REN-H04 | Net-new leads found in existing accounts → sales | Out, to Sales and deal execution | [Renewals and expansion](../areas/renewals-expansion.md#handoffs) |

These outbound handoffs are the loop that closes the revenue engine: renewals and expansion become new quotes, new invoices and new pipeline.

## Go deeper

- **Additional cases.** [Gainsight: Retrospective renewal signal analysis](../cases/public-gainsight-renewal-signals.md), [Output: Subscription pause and failed-payment dunning](../cases/public-output-pause-and-dunning.md).
- **Templates:** [Renewal playbook and churn reason codes](../templates/renewal-playbook-and-churn-codes.md), [Customer health score spec](../templates/customer-health-score-spec.md), [Opportunity stage definitions](../templates/opportunity-stage-definitions.md) (renewal and expansion tables), [Revenue metrics in SQL](../templates/revenue-metrics-sql.md) (GRR, NRR, logo churn).
- **Cases:** [Renewals created at close, with churn coded](../cases/operator-renewal-at-close-and-churn-coding.md), [Prepaid credits, burn-down and early renewal](../cases/operator-usage-credits-and-early-renewal.md), [Snowflake's consumption model](../cases/public-snowflake-consumption-model.md), [Datadog's land-and-expand model](../cases/public-datadog-land-and-expand.md), [MongoDB's usage comp](../cases/public-mongodb-usage-comp.md).
- **Roles:** [Customer success operations](../roles/customer-success-operations.md), [RevOps leader](../roles/revops-leader.md), [Compensation analyst](../roles/compensation-analyst.md), [Data scientist](../roles/data-scientist.md).
- **Segments:** [Usage-based](../segments/usage-based.md), [Seat subscription](../segments/seat-subscription.md), [Enterprise](../segments/enterprise.md), [SMB](../segments/smb.md), [PLG](../segments/plg.md).
- **Further reading:** [Customer success and retention](../further-reading.md#customer-success-and-retention); [SaaS metrics, finance and boards](../further-reading.md#saas-metrics-finance-and-boards).

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^sfben]: Cook, "Launch renewal opportunities with Salesforce Flow", Salesforce Ben, 2023-02-13.
[^glrenew]: GitLab Handbook, "CSM renewals", undated.
[^lemkin]: SaaStr, "Should I have my sales team handle renewals?", undated.
[^coop]: RevOps Co-op, "Who should own renewals?", 2025-05-13.
[^saascap]: SaaS Capital, "2025 B2B SaaS retention benchmarks", 2025-09.
[^cz23]: ChurnZero, "2023 customer success leadership study", 2023-10 (vendor survey).
[^tunguzcs]: Tunguz, "A founder's guide to customer success", 2025-10-09.
[^bridgeae]: The Bridge Group, "2026 AE models, motions and metrics report", 2026-06-22 (survey).
[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30.
[^meddiccnrr]: MEDDICC, "Increase net revenue retention", undated.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^workday]: Workday, 10-K for fiscal 2026, filed 2026-03-06.
[^glcomm]: GitLab Handbook, "Commercial sales enablement", modified 2026-10-30.
[^zoom10k]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^phsales]: PostHog Handbook, sales pages, undated.
[^dietrich]: Lenny's Podcast, Carilu Dietrich on Atlassian, 2023-04-30.
[^hubspot]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^frsh]: Freshworks, 10-K for 2025, filed 2026-02-26.
[^snowflake]: Snowflake, Form 10-K for fiscal 2026, 2026-03-20.
[^degnan]: First Round Review, Chris Degnan on scaling Snowflake's sales, 2026-02-26.
[^databricks]: Databricks, "Databricks grows >65% YoY, surpasses $5.4 billion revenue run-rate", 2026-02-09 (company statement).
[^snow10q]: Snowflake, 10-Q for the quarter ended 2026-10-31, filed 2026-12-04.
[^ddog10k]: Datadog, 10-K for 2025.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^cflt]: Confluent, 10-K for 2025.
[^ddog10q]: Datadog, 10-Q for the quarter ended 2026-09-30, filed 2026-11-04.
[^revengine]: RevOps Impact, "Forecasting in a usage based world", 2026-01-31.
[^chartmogul]: ChartMogul, "SaaS retention: the AI churn wave", 2025-12-10 (vendor).
[^a16zret]: Andreessen Horowitz, "AI retention benchmarks", 2025-09-10.
[^lovable]: TechCrunch, "Lovable says it's nearing 8 million users", 2025-11-10.
[^tsia]: Johnson, "Who should own renewals inside your org?", TSIA, updated 2020-09-15.
[^czforecast]: Lu, "Customer renewal forecast", ChurnZero, 2023-05-25, updated 2025-12-17.
[^ascarza]: Ascarza, "Retention futility: targeting high-risk customers might be ineffective", Journal of Marketing Research, 2018-02.
[^gljobs]: GitLab Handbook, sales job families, read 2026-12.
[^keybanc]: SaaStr, "KeyBanc's 2026 AI x Software Survey", 2026-11-19 (secondary summary).
