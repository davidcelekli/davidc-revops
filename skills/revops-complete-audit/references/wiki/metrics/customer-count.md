---
type: Metric
title: "Customer count"
description: "Number of paying customers on a date, counted once per customer company, with free users, trials and test accounts left out."
status: draft
tags: [reporting, board, data-quality]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
x-revops-id: revops.revops-operating-system.customer_count
x-revops-synonyms: ["paying customers", "logo count", "number of customers"]
x-revops-hint: "Paying accounts on the as-of date, rolled up to the parent company; leave out free tiers, unconverted trials and test accounts, and write down the parent rule, because filers count subsidiaries differently."
x-revops-spec: { kind: count, unit: count, aggregation: count, window: point_in_time, cohort: active_at_date, grain: account, excludes: [free_or_promotional, test_accounts, unconverted_trials, hierarchy_children], splits: [segment, deal_size_band], direction: higher_better }
sources:
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: datadogq, resource: /sources/datadog-10q-q3-2026.md }
  - { id: datadogs1, resource: /sources/datadog-s1-2019.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: atlassian, resource: /sources/atlassian-10k-fy2026.md }
  - { id: confluent, resource: /sources/cflt-10k-2025.md }
  - { id: mongodb, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: elastic, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: zooms1, resource: /sources/zoom-s1-2019.md }
  - { id: janz, resource: /sources/janz-five-ways-100m-2014.md }
  - { id: kboard, resource: /sources/kellblog-board-deck-2020.md }
  - { id: cmarpa, resource: /sources/chartmogul-arpa-help.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /connective/reporting-dashboards.md }
  - { rel: owned_by, to: /roles/revops-analyst.md, note: "keeps the customer definition and the parent-child rules in the CRM and billing data" }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: input_to, to: /metrics/average-revenue-per-account.md, note: "the denominator of ARPA" }
---

# Customer count

## Definition

The number of customers paying for at least one subscription on a given date. HubSpot, for example, counts business entities with one or more paid subscriptions, whether bought directly or through a partner, and merges subscriptions that belong to the same business.[^hubspot] It sits on the board's key-metrics slide.[^kboard]

## Formula

- **Customer count** = number of distinct customer companies with an active paid recurring subscription on the as-of date.[^hubspot]
- **Grain:** one customer per company. Several subscriptions held by one customer count once.[^cmarpa][^hubspot] Child accounts in a hierarchy roll up to the parent unless the written rule says otherwise; Datadog counts an organisation with several divisions as one customer.[^datadog]
- **Window:** a snapshot at the end of the month or quarter.[^unsourced]
- **Excluded:** free-tier and free-trial users,[^datadog] customers with only free subscriptions,[^cmarpa] and internal or test accounts.[^unsourced]
- **Splits:** by segment and by revenue band, for example customers above $100,000 of ARR and the share of ARR they hold.[^datadog]

## When and how it is measured

At each month or quarter end, from the billing system's active paid subscriptions, mapped to the CRM's parent accounts. Report it with a revenue-band split and with [Logo churn rate](logo-churn-rate.md), and use the same count as the denominator of [ARPA](average-revenue-per-account.md).[^unsourced] Filers restate prior periods when acquisitions or spin-offs change who counts as one customer.[^servicenow][^snowflake]

## Benchmarks

There is no open survey benchmark for a customer count; the number follows from ARR and price point. The published figures show how many customers a given ARR needs and how concentrated revenue becomes.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Customers needed for $100M ARR, by price point | about 1,000 at $100K+ a year (field sales); 10,000 at $10K+ (inside sales); 100,000 at $1K+ (no-touch); 1 million at $100+ | 2014, one investor's model | Janz[^janz] | practitioner |
| Usage-priced monitoring company | 4,310 of about 32,700 customers above $100K ARR held 90% of ARR | 2025-12-31 | Datadog 10-K[^datadog] | filing |
| Same company, later | about 4,860 of about 33,500 above $100K ARR held 91% of ARR (4,060 and 89% a year earlier) | 2026-09-30 | Datadog 10-Q[^datadogq] | filing |
| Same company, before listing | about 590 customers above $100K run-rate held about 72% of run-rate revenue, up from 48% at the end of 2016 | 2019-06-30 | Datadog S-1[^datadogs1] | filing |
| Consumption-priced data platform | 733 of 13,328 customers above $1M trailing product revenue held about 68% of product revenue | 2026-01-31 | Snowflake 10-K[^snowflake] | filing |
| Product-led collaboration software | more than 350,000 customers; 57,334 above $10K Cloud ARR held the majority of Cloud revenue | 2026-06-30 | Atlassian 10-K[^atlassian] | filing |
| Video software with a free tier | 344 customers paying over $100K; 55% of them started with at least one free host | fiscal 2019 | Zoom S-1[^zooms1] | filing |

### Named companies and their definitions

| Company | Metric as named | Their definition | Value | As of |
|---|---|---|---|---|
| HubSpot | Customers | Business entities with one or more paid subscriptions, direct or through a Solutions Partner; subscriptions merged when name, URL or email show one business; free users not counted | 288,706 (247,939 a year earlier) | 2025-12-31[^hubspot] |
| Datadog | Customers | Accounts with a unique account identifier and an active subscription; free trial and free tier excluded; one organisation generally one customer, unless units have separate billing terms | about 32,700 (about 30,000) | 2025-12-31[^datadog] |
| Snowflake | Total customers | Each account with at least one capacity contract, including end customers through resellers; one organisation may count as several; on-demand-only users excluded | 13,328 (10,996) | 2026-01-31[^snowflake] |
| ServiceNow | Customers (for the ACV band count) | Entities with a unique Dun & Bradstreet global ultimate number and an active subscription; each government agency counted separately; restated for acquisitions and spin-offs. Its renewal rate uses a different unit, a separate production instance | 603 above $5M ACV (502) | 2025-12-31[^servicenow] |

### Customers above a revenue threshold

The threshold's basis differs by filer, so the counts don't compare directly.

| Company | Threshold and basis | Count | Year earlier | As of |
|---|---|---|---|---|
| Confluent | $100K+ ARR | 1,521 | 1,381 | 2025-12-31[^confluent] |
| MongoDB | $100K+ ARR | 3,080 | 2,694 | 2026-10-31[^mongodb] |
| Elastic | more than $100K ACV | over 1,830 | over 1,600 | 2026-10-31[^elastic] |
| Snowflake | more than $1M trailing 12-month product revenue | 733 | 576 | 2026-01-31[^snowflake] |
| ServiceNow | more than $5M ACV, at the exchange rate when signed | 603 | 502 | 2025-12-31[^servicenow] |

**Where sources disagree.** Datadog counts a multi-division organisation once, Snowflake may count it several times, and ServiceNow rolls up to the global parent but splits government agencies.[^datadog][^snowflake][^servicenow]

## What good looks like

- A written definition names what counts as paying, how subscriptions are merged into one customer, and whether partner-sold customers are included, as HubSpot's does.[^hubspot]
- The count is shown with a revenue-band split and the share of ARR above the threshold, as Datadog reports.[^datadog][^datadogq]
- Prior periods are restated when acquisitions, spin-offs or a definition change move the count.[^servicenow][^snowflake]
- Free users are tracked separately as a source of paying customers, not mixed into the count; Zoom traced 55% of its customers contributing over $100,000 in revenue (fiscal 2019) to at least one free host.[^zooms1][^datadog]
- **By company type:** freemium and product-led companies count customers in the hundreds of thousands (HubSpot, Atlassian);[^hubspot][^atlassian] enterprise and consumption companies watch a short list above a high threshold ($1M at Snowflake, $5M ACV at ServiceNow).[^snowflake][^servicenow] At $100K a year, $100M ARR needs about 1,000 customers; at $1K, about 100,000.[^janz]

## Pitfalls

- **Parent and child accounts.** The same customer base gives different counts under Datadog's one-organisation rule, Snowflake's account rule and ServiceNow's global-parent rule. Pick one and write it down.[^datadog][^snowflake][^servicenow]
- **Free tiers, trials and on-demand users.** Datadog leaves out free trial and free tier users, and Snowflake leaves out on-demand-only users; counting them inflates the figure.[^datadog][^snowflake]
- **Two definitions in one company.** ServiceNow counts customers by global parent for its ACV bands and by production instance for its renewal rate.[^servicenow] Label each.
- **Threshold counts on different bases.** ARR, ACV and trailing revenue thresholds aren't interchangeable; ServiceNow's ACV count also moves with exchange rates.[^servicenow][^confluent][^snowflake]
- **Duplicate subscriptions.** A customer holding several subscriptions counts once.[^cmarpa][^hubspot]
- **Test and internal accounts** in billing data add customers who pay nothing or pay internally.[^unsourced]

[^hubspot]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^datadog]: Datadog, 10-K for 2025, 2026.
[^datadogq]: Datadog, 10-Q for the quarter ended 2026-09-30, filed 2026-11-04.
[^datadogs1]: Datadog, S-1 registration statement, 2019-08.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^atlassian]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^confluent]: Confluent, 10-K for 2025, filed 2026-02-11.
[^mongodb]: MongoDB, 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^elastic]: Elastic, 10-Q for the quarter ended 2026-10-31, filed 2026-11-20.
[^zooms1]: Zoom Video Communications, S-1 registration statement, 2019-03-22.
[^janz]: Janz, "Five ways to build a $100 million business", The Angel VC, 2014-10-05.
[^kboard]: Kellogg, "The first three slides of a SaaS board deck", Kellblog, 2020-05-10.
[^cmarpa]: ChartMogul, "Chart: average revenue per account", help centre, 2026-11-20 (vendor).
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
