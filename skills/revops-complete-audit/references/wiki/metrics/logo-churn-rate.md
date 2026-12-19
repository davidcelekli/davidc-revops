---
type: Metric
title: "Logo churn rate"
description: "Share of customers at the start of a period who stopped being customers by its end, counted by account rather than by revenue."
status: stable
tags: [renewals, retention, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T12:00:00Z" }
x-revops-id: revops.renewal-expansion.logo_churn_rate
x-revops-synonyms: ["customer churn rate", "logo churn"]
x-revops-hint: "Accounts active at period start that churned / accounts active at period start; count churn at contract end, not notice, and non-payment at write-off; leave out accounts that joined in the period."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: start_of_window, grain: account, excludes: [new_customers_in_period, account_merges], splits: [churn_type], direction: lower_better }
sources:
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: bvp, resource: /sources/bvp-scaling-to-100m.md }
  - { id: skok, resource: /sources/skok-churn-reasons.md }
  - { id: posthogcontracts, resource: /sources/posthog-managing-contracts.md }
  - { id: zoom10k, resource: /sources/zm-10k-fy2026.md }
  - { id: salesforce, resource: /sources/salesforce-10k-fy2026.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: keybanc, resource: /sources/saastr-keybanc-2026.md }
  - { id: twilio10k, resource: /sources/twilio-10k-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: glassslipper, resource: /sources/a16z-glass-slipper.md }
  - { id: revcat, resource: /sources/revenuecat-ai-retention.md }
  - { id: frsh, resource: /sources/frsh-10k-2025.md }
  - { id: kellogg, resource: /sources/kellblog-churn-rates-2016.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "churn outcomes and codes; RevOps where no CS operations role exists" }
  - { rel: measures, to: /areas/renewals-expansion.md }
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
---

# Logo churn rate

## Definition

Of the customer accounts active at the start of a period, the share that were no longer customers at the end. Each account counts once, whatever it paid. "Logo" means a customer account. This is the wiki's working definition; public companies count customers in their own ways (see Benchmarks).

## Formula

- **Numerator:** accounts active at the start of the period that churned during it: a renewal closed lost with a churn outcome, a cancelled subscription, or (for pay-as-you-go) an account below the active threshold, such as Twilio's $5 a month.[^operator][^twilio] Count churn when the contract ends without renewal, not on notice; count non-payment churn when the receivable is written off.[^kellogg]
- **Denominator:** accounts active at the start of the period. A renewal-based variant uses accounts available to renew, plus off-cycle accounts that churned (one practitioner's "ATR+").[^kellogg]
- **Window:** monthly for self-serve, as Zoom reports for Online; annual for annual contracts, as Salesforce and ServiceNow report.[^zoom10k][^salesforce][^servicenow]
- **Excluded:** accounts that joined during the period.[^kellogg] By this wiki's choice, also mergers of two customer accounts and moves to a parent account.[^unsourced] Report avoidable and unavoidable churn separately.[^operator]

## When and how it is measured

From the CRM's renewal outcomes for contracted customers, and from billing for self-serve ones. The operator's teams tracked it with gross and net revenue retention.[^operator] Read it with [gross revenue retention](gross-revenue-retention.md): many small accounts lost and few large ones lost look very different.

## Benchmarks

No survey benchmark for logo churn was found. The closest figures are below; most are revenue-weighted or user-based, so read them as neighbours of logo churn. One venture portfolio shows SMB with the highest churn, without a figure.[^bvp]

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Private software, revenue lost to customers leaving | 7 points of a 10% median revenue loss (3 more from downsell) | 2025 data; small sample; secondary summary | KeyBanc via SaaStr[^keybanc] | practitioner |
| Consumer AI apps, 12-month paid retention | median 13.9% (high-retention group), 5.3% (mid), 1.4% (low); churn 30% higher than traditional subscription apps | 2026; consumer mobile AI subscriptions | RevenueCat[^revcat] | vendor |
| Model API users still active | about 35% of one model's June 2025 cohort after five months; about 40% of another's May 2025 cohort by month 4 | 2025; one router's usage data, users not revenue | a16z[^glassslipper] | practitioner |

### Named companies and their definitions

| Company | Type/lens | Metric as named | Their definition | Value | As of |
|---|---|---|---|---|---|
| Zoom Online | Self-serve, seat-based | Average monthly churn | Monthly churn in the self-serve Online segment; the basis is not detailed on the source page | 2.8% a month (2.9%, 3.1% earlier) | fiscal 2026[^zoom10k] |
| Salesforce | Enterprise, sales-led | Attrition rate | Excludes Slack self-service and acquisitions in the year | about 8% | January 2026[^salesforce] |
| ServiceNow | Enterprise system of record | Attrition (100% minus renewal rate) | Contract value from lost customers ÷ (renewed value excluding price and user changes + lost value); a logo-loss measure weighted by contract value | about 2% (98% renewal rate) | 2025[^servicenow] |
| Twilio | API, usage | Active Customer Accounts | Count of active accounts; over 402,000 at December 2025 (the 2016 S-1 used a $5 monthly revenue threshold) | — | 2025[^twilio10k][^twilio] |
| Snowflake | Consumption | Total customers | Count of customers; RPO leaves out on-demand arrangements, so on-demand users need their own active rule | 13,328 | January 2026[^snowflake] |

## What good looks like

- "Active customer" is defined in writing. For usage-priced accounts it needs a revenue threshold; one public company counted an account with at least $5 of revenue in the last month of a period.[^twilio] Under consumption contracts, on-demand use billed in arrears sits outside committed revenue, as at Snowflake, so it needs its own active rule.[^snowflake]
- Every churned account has a renewal closed lost, or a cancellation record, with a churn outcome, an avoidable or unavoidable flag, a reason and a written explanation.[^operator]
- Logo churn is reported next to GRR, by segment.[^operator]
- Churn reasons are reviewed each quarter. One practitioner puts failed onboarding and losing the champion as the two most common causes;[^skok] in multi-product companies each product leader owns that product's churn.[^kellogg]
- Full churn is reported apart from downsell; in one survey it was most of the revenue lost (7 of 10 points).[^keybanc]
- **By company type:** SMB and self-serve businesses expect more logo churn and measure it monthly, as Zoom does for Online at 2.8% a month;[^zoom10k] enterprise businesses lose few logos, so each one is reviewed; ServiceNow loses about 2% of renewing contract value a year.[^bvp][^servicenow] Consumer AI apps keep only a small share of payers for a year.[^revcat] Freshworks attributed its NRR gain mainly to lower churn, showing how much logo loss moves net retention in SMB.[^frsh] For pay-as-you-go products, charged after use, an account can go quiet without cancelling, so the active threshold matters more.[^posthogcontracts][^twilio]

## Pitfalls

- **Threshold games.** Changing the "active" threshold changes the churn rate without any customer changing.[^twilio]
- **Mixed windows.** Monthly churn (Zoom Online) and annual attrition (Salesforce) aren't comparable.[^zoom10k][^salesforce]
- **Booked on notice.** Removing a customer when they give notice, not when the contract ends, overstates churn.[^kellogg]
- **No outcome recorded.** When churned renewals aren't marked closed lost with a churn outcome, churn has to be rebuilt from billing.[^operator]
- **Revenue-weighted churn is not logo churn.** ServiceNow's attrition weights lost customers by contract value, and Zoom does not say on the page read whether its monthly churn counts customers or revenue; a count of logos can differ.[^servicenow][^zoom10k]

[^twilio]: Twilio, S-1, 2016-10-07.
[^bvp]: Bessemer Venture Partners, "Scaling to $100 million", 2021-09-21.
[^skok]: Skok, "Top two reasons for churn", For Entrepreneurs, undated.
[^posthogcontracts]: PostHog Handbook, "Managing contracts", undated.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^zoom10k]: Zoom, 10-K for fiscal 2026, filed 2026-02-27.
[^salesforce]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^keybanc]: SaaStr, "KeyBanc's 2026 AI x Software Survey", 2026-11-19 (secondary summary).
[^twilio10k]: Twilio, 10-K for 2025, filed 2026.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^glassslipper]: Andreessen Horowitz, "The Cinderella glass slipper effect: retention rules in the AI era", 2025-12-08.
[^revcat]: RevenueCat, "AI app retention study", 2026-08-18 (vendor).
[^frsh]: Freshworks, 10-K for 2025, filed 2026-02-26.
[^kellogg]: Kellogg, "A fresh look at how to measure SaaS churn rates", Kellblog, 2016-12-27.
