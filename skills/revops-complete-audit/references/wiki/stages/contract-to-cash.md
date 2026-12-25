---
type: Stage
title: Contract to cash and revenue recognition
description: "Layer 1 hub for contract to cash: the closed-won handoff, billing and collections, and how signed deals become recognised revenue and reported numbers."
status: stable
x-revops-order: 3
tags: [stage, closed-won, billing, finance, revenue-recognition]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: glkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: upflow, resource: /sources/upflow-b2b-payments-2024.md }
  - { id: a16z16, resource: /sources/a16z-16-metrics-2015.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: ifrs15, resource: /sources/ifrs15-standard-page.md }
  - { id: trg57, resource: /sources/fasb-trg-57-commissions-2016.md }
  - { id: fortune, resource: /sources/fortune-arr-creative-accounting-2025.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: worldcc, resource: /sources/worldcc-negotiated-terms-2024.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: salesforce, resource: /sources/salesforce-10k-fy2026.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: snowq, resource: /sources/snowflake-10q-q3-fy27.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: mongoq, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: twilio, resource: /sources/twilio-10k-2025.md }
  - { id: atlnotice, resource: /sources/atlassian-fy26-cloud-pricing-notice.md }
  - { id: zendesk, resource: /sources/zendesk-outcome-pricing-2024.md }
  - { id: cursor, resource: /sources/cursor-pricing-clarification-2025.md }
  - { id: glean, resource: /sources/techcrunch-glean-300m-2026.md }
  - { id: deloittevc, resource: /sources/deloitte-saas-variable-consideration-2019.md }
  - { id: veeva, resource: /sources/veeva-10k-fy26.md }
  - { id: awspo, resource: /sources/aws-marketplace-private-offers-docs.md }
  - { id: macc, resource: /sources/microsoft-macc-marketplace.md }
  - { id: gljobs, resource: /sources/gitlab-sales-job-families.md }
  - { id: forrester, resource: /sources/forrester-salesforce-revops-maturity-2021.md }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: okta, resource: /sources/okta-10k-fy2022.md }
---

# Contract to cash and revenue recognition

## Summary

This stage turns a signature into a customer who is provisioned, billed, paying and correctly accounted for. It covers the won-stage rules and booking check, provisioning, billing schedules and usage billing, collections, and how deal data feeds revenue recognition and the numbers finance reports (bookings, billings, ARR, revenue and remaining performance obligations, or RPO). It follows [Sales and deal execution](sales-deal-execution.md) and runs alongside the start of [Delivery and customer success](delivery-customer-success.md).

What good looks like across the stage:

- **Won means signed, approved and complete,** and every won deal is checked against the signed paper. One public company targets 95% of deals approved by finance without rejection.[^glkpi]
- **Nothing is retyped.** The CRM passes billing and provisioning parameters on; manual quote-to-contract transfer and spreadsheet usage billing are named causes of revenue leakage, framed at 3–5% or more of revenue by one research firm.[^mgi][^operator]
- **Finance sees every financially significant term before signature;** one company's material weakness came from terms outside its sales agreements.[^evolv]
- **Collections have an owner and a target.** In one vendor's data, SaaS median days sales outstanding (DSO) is about 59 days.[^upflow]
- **Bookings, billings, ARR and revenue are kept apart,** and RPO is read as a floor, not a forecast.[^a16z16][^snowflake]

The main failures are booked deals that differ from the contract, manual provisioning, usage delivered but never billed, and RPO or commitments read as a revenue forecast. Finance runs billing and revenue accounting; sales operations, the deal desk and the business systems analyst own the data and integrations that feed it.

## Areas and topics in this stage

- [Closed-won handoff](../areas/closed-won-handoff.md): what must happen between signature and a customer who is live, billed and accounted for, and who checks each link.
- [Billing and collections](../areas/billing-collections.md): billing schedules, usage and credit billing, price changes, marketplace billing and collections.
- [Finance and revenue recognition](../areas/finance-revenue-recognition.md): how deals, invoices and usage become recognised revenue, and how bookings, billings, ARR and RPO differ.

## What good looks like

**The chain, for every company.** Give each link after signature an owner and a check: order management checks the booking against the signed paper (GitLab targets 95% approved by finance without rejection),[^glkpi] the CRM passes provisioning and billing parameters downstream without manual retyping (operator practice; MGI Research names manual quote-to-contract and system handoffs as causes of revenue leakage),[^operator][^mgi] and finance gets what the five steps of IFRS 15 and ASC 606 need: the contract, each distinct promise, the price with its variable parts, and delivery dates.[^ifrs15] Under US GAAP, whether renewal commissions are commensurate with first-year ones helps set how long the first commission is spread.[^trg57]

**Early-stage companies.** ARR counts only recurring, live contracts; pilots, contracts with opt-outs and one-off fees are reported apart.[^fortune][^a16z16] In the SaaS era, 80–90% of signed-but-not-live ARR typically went live, per investors quoted by Fortune.[^fortune]

**Mid-market and enterprise.** In mid-market, reps could add special terms to the order form only by hand, and only enterprise deals could redline (operator practice).[^operator] In enterprise, one product-led company accepts a customer's own paper only above about $200,000 a year,[^phrules] and order management compares the signed paper with the booking. Price is the most disputed contract term in one survey of negotiators.[^worldcc] Enterprise subscriptions are often multi-year and invoiced in advance; ServiceNow's typically run three years, and it reports RPO with what it leaves out.[^servicenow]

**Seat, usage and hybrid pricing.** Seat subscriptions are mostly invoiced annually in advance, so current RPO is reported with growth and currency effects.[^salesforce] Usage commitments are billed upfront and overage monthly in arrears at the contract rate, as at Datadog.[^datadog] Revenue follows consumption, so Snowflake's share of RPO expected within 12 months moved from about 46% to about 55% in nine months.[^snowflake][^snowq] Usage revenue is forecast as committed, expected and variable streams.[^revengine] MongoDB bills self-serve monthly in arrears and sales-led customers on annual contracts, so one account view must hold both.[^mongoq] API companies earn most revenue from usage, which reacts to the economy faster than subscriptions.[^twilio]

**Price and meter changes.** Changes are dated and announced: Atlassian gave about eight weeks' notice and phased increases in at renewal,[^atlnotice] and Zendesk gives customers an in-product usage dashboard.[^zendesk]

**AI-native companies.** Cursor's unclear change to its usage meter ended in refunds.[^cursor] Hybrid seat-plus-usage companies report fixed and variable parts apart and label run-rate as run-rate, as Glean did.[^glean][^deloittevc]

**Services-heavy companies.** Services can be separate performance obligations and are reported apart; Veeva's services and other were 16% of revenue.[^veeva]

**Partner and marketplace.** A cloud marketplace bills and collects, and AWS private offers set price, terms and instalments;[^awspo] eligible Azure marketplace purchases count against the buyer's cloud commitment.[^macc]

**Ownership.** Quote-to-cash is a sub-family of sales operations at GitLab.[^gljobs] A vendor-commissioned study found billing operations and finance are often left out of RevOps changes.[^forrester] RevOps reports into finance relatively often at consumption- or outcome-priced companies, in one survey.[^iconiqorg]

## Key metrics

| Metric | What it tells you | Headline benchmark |
|---|---|---|
| [Booking accuracy](../metrics/booking-accuracy.md) | Whether closed-won data matches the signed paper first time | 95% target; 95.64% in one quarter, one company[^glkpi] |
| [Unbilled usage rate](../metrics/unbilled-usage-rate.md) | How much delivered usage was never invoiced | Revenue leakage of all kinds framed at 3–5% or more of revenue[^mgi] |
| [Days sales outstanding (DSO)](../metrics/days-sales-outstanding.md) | How fast invoices turn into cash | SaaS median about 59 days, top quartile 38 (vendor data)[^upflow] |
| [Bookings, billings and revenue](../metrics/bookings-billings-revenue.md) | Whether the three numbers are kept apart | Billings grew 76%, or 60% without a billing-timing change, at one company[^okta] |
| [Remaining performance obligations](../metrics/remaining-performance-obligations.md) | Contracted revenue not yet recognised | About 46% of Snowflake's RPO expected within 12 months, January 2026[^snowflake] |

## Top failure modes

- [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md): the CRM, the invoice and the revenue schedule disagree with the paper.
- [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md): someone retypes the order and the customer waits.
- [Usage delivered but not billed](../failure-modes/unbilled-usage.md): revenue leaks between metering and invoicing.
- [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md): three versions of the same deal.
- [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md): promises that change revenue timing nobody booked.
- [Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md): refunds and churn instead of new revenue.
- [Overdue invoices not chased](../failure-modes/overdue-invoices-not-chased.md): cash arrives late with no owner.
- [RPO read as a revenue forecast](../failure-modes/rpo-read-as-forecast.md) and [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md): contracted value mistaken for revenue timing.

## Handoffs in and out

Each handoff is defined on the area page it leaves; [Handoffs](../connective/handoffs.md#index-of-handoffs-defined-on-area-pages) indexes them and holds the service levels.

| Code | Direction | Crosses the stage boundary? | Defined on |
|---|---|---|---|
| SAL-H04, CPQ-H04, DDK-H05, PSC-H05 | Signed deal, approved terms and review results → closed-won handoff | In, from Sales and deal execution | [Sales](../areas/sales.md#handoffs), [CPQ](../areas/cpq-quoting.md#handoffs), [Deal desk](../areas/deal-desk.md#handoffs), [Procurement](../areas/procurement-security-review.md#handoffs) |
| CPQ-H05 | Quote data → billing and finance | In, from Sales and deal execution | [CPQ](../areas/cpq-quoting.md#handoffs) |
| REN-H02 | Renewed terms → billing | In, from Renewal and expansion | [Renewals and expansion](../areas/renewals-expansion.md#handoffs) |
| CWH-H01, CWH-H03, CWH-H04, FIN-H03, BIL-H01 | Booking check, invoice schedule, revenue inputs and billing data between order management, billing and finance | Inside the stage | [Closed-won handoff](../areas/closed-won-handoff.md#handoffs), [Finance](../areas/finance-revenue-recognition.md#handoffs), [Billing](../areas/billing-collections.md#handoffs) |
| CWH-H02, CWH-H05 | Provisioning and kickoff → delivery, onboarding and CS | Out, to Delivery and customer success | [Closed-won handoff](../areas/closed-won-handoff.md#handoffs) |
| SUP-H04 | Closed won → support (the entitlement and tier record) | Out, to Delivery and customer success | [Customer support](../areas/customer-support.md#handoffs) |
| BIL-H02 | Billing and payment signals → customer success | Out, to Delivery and customer success | [Billing](../areas/billing-collections.md#handoffs) |
| CWH-H06, BIL-H03 | Renewal opportunity created; billing data → renewals | Out, to Renewal and expansion | [Closed-won handoff](../areas/closed-won-handoff.md#handoffs), [Billing](../areas/billing-collections.md#handoffs) |
| FIN-H04 | Accounting treatment → deal desk | Out, to Sales and deal execution | [Finance](../areas/finance-revenue-recognition.md#handoffs) |
| FIN-H01, FIN-H02 | Actuals → forecasting, board reporting, planning and comp | Out, to the RevOps operating system | [Finance](../areas/finance-revenue-recognition.md#handoffs) |

## Go deeper

- **Additional cases.** [Retool: Failed payment recovery](../cases/public-retool-payment-recovery.md), [GitHub Sponsors: Dispute response and case expiry](../cases/public-github-sponsors-disputes.md), [YourSurprise: Currency flows and treasury consolidation](../cases/public-yoursurprise-currency.md), [Intercom: Staged subscription billing cutover](../cases/public-intercom-billing-cutover.md).
- **Templates:** [Closed-won handoff package](../templates/closed-won-handoff-package.md), [Revenue metrics in SQL](../templates/revenue-metrics-sql.md), [GTM data dictionary](../templates/gtm-data-dictionary.md), [Validation rule catalogue](../templates/validation-rule-catalogue.md), [Booking rules](../templates/booking-rules.md).
- **Cases:** [Prepaid credits, burn-down and early renewal](../cases/operator-usage-credits-and-early-renewal.md), [Snowflake's consumption model](../cases/public-snowflake-consumption-model.md), [GitLab's deal desk](../cases/public-gitlab-deal-desk.md), [CRM governance and automation release](../cases/operator-crm-governance-and-automation-release.md).
- **Roles:** [Deal desk](../roles/deal-desk.md), [Sales operations](../roles/sales-operations.md), [Business systems analyst](../roles/business-systems-analyst.md), [Analytics engineer](../roles/analytics-engineer.md), [RevOps leader](../roles/revops-leader.md).
- **Segments:** [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [Seat subscription](../segments/seat-subscription.md), [Marketplace](../segments/marketplace.md), [Services-heavy](../segments/services-heavy.md).
- **Further reading:** [SaaS metrics, finance and boards](../further-reading.md#saas-metrics-finance-and-boards); [PLG, pricing and packaging](../further-reading.md#plg-pricing-and-packaging).

[^glkpi]: GitLab Handbook, "Deal desk and order management KPIs", fiscal 2023 data.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed March 2026.
[^upflow]: Upflow, "State of B2B payments 2024", 2024-07-12 (vendor).
[^a16z16]: Andreessen Horowitz, "16 startup metrics", 2015-08-21.
[^snowflake]: Snowflake, Form 10-K for fiscal 2026, 2026-03-20.
[^ifrs15]: IFRS Foundation, "IFRS 15 Revenue from Contracts with Customers", issued 2014-05 (standard).
[^trg57]: FASB Transition Resource Group, memo 57 on incremental costs of obtaining a contract, 2016-11-07.
[^fortune]: Fortune, "Founders are using creative accounting to boost lofty ARR", 2025-09-28.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^worldcc]: World Commerce & Contracting, "Most negotiated terms", 2024.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^salesforce]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^datadog]: Datadog, 10-K for 2025.
[^snowq]: Snowflake, 10-Q for the quarter ended 2026-10-31, filed 2026-12-04.
[^revengine]: RevOps Impact, "Forecasting in a usage based world", 2026-01-31.
[^mongoq]: MongoDB, 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^twilio]: Twilio, 10-K for the year ended 2025-12-31.
[^atlnotice]: Atlassian, FY26 cloud pricing notice, 2025-09.
[^zendesk]: Zendesk, outcome-based pricing, 2024-08-28.
[^cursor]: Cursor, "Clarifying our pricing", 2025-07-04.
[^glean]: TechCrunch, "Glean's top line crosses $300M as AI budget-cutting becomes its major selling point", 2026-05-28.
[^deloittevc]: Deloitte, "Accounting for cloud-based or hosted software arrangements with variable consideration", 2019-12-02.
[^veeva]: Veeva Systems, 10-K for the year ended 2026-01-31, filed 2026-03-20.
[^awspo]: AWS Marketplace, private offer docs, undated.
[^macc]: Microsoft Learn, "Azure consumption commitment benefit", 2025-10-24.
[^gljobs]: GitLab Handbook, sales job families, read 2026-12.
[^forrester]: Forrester for Salesforce, "The Revenue Operations Maturity Index", 2021 (vendor-commissioned survey).
[^iconiqorg]: ICONIQ, "The modern GTM organization", 2026 (survey of 150+ B2B software GTM leaders).
[^okta]: Okta, 10-K for fiscal 2022, filed 2022-03.
