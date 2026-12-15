---
type: Funnel Area
title: "Finance and revenue recognition"
description: "Booking, recognising and reporting revenue correctly (ASC 606 / IFRS 15)."
status: stable
tags: [funnel-area, finance, revenue-recognition, asc-606]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
stale_after: "2027-12-11"
sources:
  - { id: coso-internal-control-framework, resource: /sources/coso-internal-control-framework.md }
  - { id: accenture-filing, resource: /sources/accenture-10k-fy25.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: ifrs15, resource: /sources/ifrs15-standard-page.md }
  - { id: deloitte, resource: /sources/deloitte-asc606-2025.md }
  - { id: deloittevc, resource: /sources/deloitte-saas-variable-consideration-2019.md }
  - { id: trg57, resource: /sources/fasb-trg-57-commissions-2016.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: kellblog, resource: /sources/kellblog-bookings-billings-2018.md }
  - { id: okta22, resource: /sources/okta-10k-fy2022.md }
  - { id: a16z16, resource: /sources/a16z-16-metrics-2015.md }
  - { id: fortune, resource: /sources/fortune-arr-creative-accounting-2025.md }
  - { id: glean, resource: /sources/techcrunch-glean-300m-2026.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: salesforce, resource: /sources/salesforce-10k-fy2026.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snowq, resource: /sources/snowflake-10q-q3-fy27.md }
  - { id: snowcall, resource: /sources/snowflake-q1-fy2026-call.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: mongoq, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: twilio, resource: /sources/twilio-10k-2025.md }
  - { id: veeva, resource: /sources/veeva-10k-fy26.md }
  - { id: iconiq, resource: /sources/iconiq-state-of-ai-2026.md }
  - { id: bvp, resource: /sources/bvp-ai-pricing-playbook-2026.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: iconiqorg, resource: /sources/iconiq-modern-gtm-org-2026.md }
  - { id: anthropicjobs, resource: /sources/anthropic-gtm-postings-2026.md }
x-revops-relations:
  - { rel: part_of, to: /stages/contract-to-cash.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "finance and revenue accounting own the treatment; the deal desk applies it to deal structures before signature" }
  - { rel: owned_by, to: /roles/revops-leader.md, note: "RevOps supplies deal, usage and commission data; at consumption-priced companies RevOps more often reports into finance" }
  - { rel: hands_off_to, to: /areas/billing-collections.md, note: "FIN-H03: billing corrections, credit notes and holds from revenue review" }
  - { rel: hands_off_to, to: /areas/deal-desk.md, note: "FIN-H04: accounting review of new deal structures and standard terms" }
  - { rel: reviewed_in, to: /connective/revenue-forecasting.md }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
---

# Finance and revenue recognition

## Summary

This area covers how signed deals, invoices and usage become recognised revenue, and the numbers finance reports from them: bookings, billings, ARR, revenue and remaining performance obligations (RPO). Finance decides the accounting; RevOps owns much of the data it needs.

What good looks like:

- **Four numbers kept apart.** Bookings are not revenue, and ARR leaves out one-off and services fees.[^a16z16] ARR counts only live recurring contracts; in the SaaS era 80–90% of signed-but-not-live ARR typically went live, per VCs quoted by Fortune.[^fortune]
- **The five steps fed by deal data.** IFRS 15 and its US twin ASC 606 recognise revenue as each promise is delivered, through five steps: contract, performance obligations, price, allocation, recognition.[^ifrs15] Every financially significant term reaches finance before signature; a public company's material weakness came from terms outside its sales agreements.[^evolv]
- **Usage revenue forecast in streams.** Committed, expected and variable consumption are forecast separately, as ranges.[^revengine]
- **RPO read as a floor.** RPO is shown with what it excludes; ServiceNow leaves out contracts billed in arrears.[^servicenow] Snowflake's share of RPO expected within 12 months moved from about 46% to about 55% in nine months, so it is not a forecast.[^snowflake][^snowq]
- **Commissions capitalised correctly.** Whether renewal commissions are in line with first-year ones sets how long the first commission is spread.[^trg57]

Top failure modes: [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md), [RPO read as a revenue forecast](../failure-modes/rpo-read-as-forecast.md), [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md) and [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md).

Who owns it: finance and revenue accounting. The [deal desk](../roles/deal-desk.md) applies the treatment to new deal structures; one AI company's deal desk handles multi-year, consumption, commit and ramp structures.[^anthropicjobs] The [RevOps leader](../roles/revops-leader.md) supplies the data; RevOps reports into finance relatively often at consumption- or outcome-priced companies, in one survey.[^iconiqorg]

Stage: [Contract to cash and revenue recognition](../stages/contract-to-cash.md).

## Scope

This area covers how signed deals and invoices become revenue in the accounts, and the numbers finance reports from them:

- **Bookings, billings, ARR and revenue:** keeping four different numbers apart.
- **The five steps of IFRS 15 / ASC 606** applied to deal data.[^ifrs15][^deloitte]
- **Usage, commitments and variable consideration:** how consumption, credits and overage affect revenue timing.
- **RPO and cRPO:** contracted revenue not yet recognised, and how to read it.
- **Contract costs:** commissions capitalised and spread over the customer's life.

Deal data arrives from [Closed-won handoff](closed-won-handoff.md) (CWH-H04); invoices and usage from [Billing and collections](billing-collections.md) (BIL-H01). The revenue forecast is on [Revenue forecasting](../connective/revenue-forecasting.md), board metrics on [Reporting and dashboards](../connective/reporting-dashboards.md). This page is not accounting advice; the company's accountants and auditors decide its treatments.

## Operator view

This area has not had its own operator interview. What the maintainer said in other interviews that bears on it, generalised:[^operator]

- **The chain to audit** runs closed won → booking checked → provisioned → billed → revenue recognised → onboarded; each link needs an owner and a check. The operator's answers cover the provisioning and billing links;[^operator] the full chain is the wiki's framing.[^unsourced]
- **Deal terms that affect revenue:** ramped multi-year deals, auto-renewal with an uplift, prepaid credits, yearly dollar commitments drawn down across products, and overage priced well above the committed rate (see [Closed-won handoff](closed-won-handoff.md#operator-view) for the detail).[^operator]
- **Custom data products** went through a separate desk with an engineering feasibility check before close.[^operator]
- **New ARR** was a required field on the opportunity, enforced by a validation rule.[^operator]

Nothing from the interviews covers the accounting itself; the rest of this page rests on standards, filings and practitioner sources.

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Project progress evidence for Finance

**Situation.** A services team delivered fixed-scope projects against signed terms and a project plan. Sales leadership proposed changing the timing of revenue recognition.[^operator]

**Operating change.** The operator assembled engineering hours and milestone evidence against the plan. Accounting used the progress report and worked with auditors on the accounting treatment.[^operator]

**Observed result.** The operator recalled earlier recognition. The project categories, periods and attribution were not reconstructed.[^operator]

**Check to apply.** Trace milestone status and actual effort to the project and reconcile changes to the approved plan. Have Accounting confirm applicable policy and approvals. Keep progress, invoicing, cash receipt and recognized revenue distinct.

## What good looks like by segment

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | ARR used loosely.[^fortune] | ARR counts only recurring, live contracts; pilots and one-off fees reported apart.[^fortune][^a16z16] | Pilots or contracts with opt-outs counted as ARR.[^fortune] |
| [Enterprise](../segments/enterprise.md) | Multi-year contracts invoiced in advance; ServiceNow's subscriptions typically run three years.[^servicenow][^salesforce] | RPO and cRPO tracked with their exclusions.[^servicenow] | Redlined terms finance never saw changing revenue timing.[^evolv] |
| [Usage-based](../segments/usage-based.md) | Revenue follows consumption; customers control timing.[^snowflake][^mongodb] | Committed, expected and variable streams forecast apart; RPO read as a floor.[^revengine][^snowflake] | Commitments forecast as if they were revenue.[^revengine] |
| [Hybrid pricing](../segments/hybrid-pricing.md) | Fixed fees plus usage.[^servicenow][^glean] | Fixed and variable parts reported apart; run-rate labelled as such.[^glean][^deloittevc] | Seat fees and usage blended into one ARR figure.[^glean] |
| [Seat subscription](../segments/seat-subscription.md) | Annual invoices in advance.[^salesforce] | cRPO reported with growth and currency effects.[^salesforce] | Billings read as bookings; a three-year prepay inflates billings.[^kellblog] |
| [Services-heavy](../segments/services-heavy.md) | Services can be separate performance obligations.[^deloitte] | Services reported apart; Veeva's services and other were 16% of revenue.[^veeva] | Services priced inside the subscription with no line of their own.[^unsourced] |
| [Physical product](../segments/physical-product.md) | Revenue at a point in time, often on delivery or acceptance.[^ifrs15] | Every financially significant term reaches finance before signing.[^evolv] | A material weakness from terms outside the sales agreement.[^evolv] |
| [API product](../segments/api-product.md) | Most revenue is usage-based.[^twilio] | Revenue forecast from usage trends, not pipeline.[^revengine] | Usage revenue planned like subscription revenue.[^twilio] |
| [Complex deal](../segments/complex-deal.md) | Bundles, ramps, credits, custom products.[^operator] | Each booked line maps to a performance obligation finance has defined.[^ifrs15] | Promises in emails that nobody booked.[^evolv] |

### Public comparison: Accenture’s consulting and managed services bookings

Accenture reports bookings and revenue separately and describes the longer conversion timing typical of its managed services bookings.[^accenture-filing]

**Check to apply.** Trace a signed cohort through delivery and applicable recognition events. Avoid dividing aggregate same-year revenue by aggregate bookings to infer conversion, and keep cash and invoicing on their own timelines.

### COSO Internal Control–Integrated Framework

The framework links control environment, risk assessment, control activities, information and communication, and monitoring.[^coso-internal-control-framework] Use the framework to design and inspect controls. Its adoption is not assurance that the controls operate effectively.[^coso-internal-control-framework]

**How to apply it.** For material quote-to-cash risks, name the approving role, system evidence, exception owner and monitoring window. Sample approvals, reconciliations and remediation separately. Use independent review or a compensating control when a small team cannot separate duties.

## Practices

### Bookings, billings, ARR and revenue kept apart

- **Bookings:** contract value signed in a period. Bookings are not revenue.[^a16z16]
- **Billings:** amounts invoiced. A common outside estimate is revenue plus the change in deferred revenue;[^kellblog] Okta's version also subtracts the change in unbilled receivables.[^okta22]
- **ARR:** the annualised value of recurring contracts, excluding one-off and services fees.[^a16z16]
- **Revenue:** what the accounts recognise as each promise is delivered.[^ifrs15]

Definitions live on [Bookings, billings and revenue](../metrics/bookings-billings-revenue.md); this section covers the controls. Billings can be moved by contract length and by delaying order processing, so they are a weak proxy for sales.[^kellblog]

#### Examples

| Company or cohort | Type | What they do | Source |
|---|---|---|---|
| MongoDB | usage, hybrid | ARR annualises the last 90 days of usage for direct Atlas customers, 30 days for self-serve (Oct 2026) | 10-Q[^mongoq] |
| Glean | AI-native, seat plus usage | $300M ARR, which TechCrunch notes is closer to a run-rate (May 2026) | TechCrunch[^glean] |
| Startups (Fortune) | early-stage, AI-native | Six VCs said founders count pilots, one-off deals or unactivated contracts as ARR (Sep 2025) | Fortune[^fortune] |
| Okta | enterprise subscription | Billings grew 76% in fiscal 2022, or 60% excluding a change that billed customers earlier | 10-K[^okta22] |
| HubSpot | seat, SMB | Changed its NRR method and showed both: 101.8% new, 102.2% old (2024) | 10-K[^hubspot] |

**What good looks like**

- One written definition each for bookings, billings, ARR and revenue, used in every report.[^a16z16][^unsourced]
- Contracted-but-not-live value is a separate line from ARR.[^fortune]
- Usage-heavy ARR states how it is annualised, as MongoDB's does.[^mongoq]
- A changed metric method is shown old and new side by side, as HubSpot did.[^hubspot]
- **By company type:** usage and hybrid companies annualise recent usage and should say so;[^mongoq][^glean] early-stage AI companies face the most pressure to stretch ARR.[^fortune]

**Common issues, root causes and fixes**

- **Pilots counted as ARR:** no written definition. Fix: define ARR and report signed, unactivated value apart. See [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md).[^fortune]
- **Billings read as sales:** prepay length and processing timing move billings. Fix: report bookings, billings and revenue side by side.[^kellblog]

**Metrics teams usually watch**

- [Bookings, billings and revenue](../metrics/bookings-billings-revenue.md), side by side each quarter.
- [ARR bridge](../metrics/arr-bridge.md): new, expansion, contraction and churn.

### The five steps applied to deal data

IFRS 15 and ASC 606 were issued together in May 2014 and apply to periods from 1 January 2018. Their core principle is that revenue is recognised as promised goods or services transfer to the customer, at the amount the company expects to receive.[^ifrs15] The five steps:[^ifrs15][^deloitte]

1. Identify the contract.
2. Identify the performance obligations (each distinct promise).
3. Determine the transaction price, including variable amounts.
4. Allocate the price to the obligations, by relative stand-alone selling price.
5. Recognise revenue as each obligation is satisfied, at a point in time or over time.

What each step needs from the deal is tabled on [Closed-won handoff](closed-won-handoff.md#revenue-recognition-inputs). The control that matters most is that finance sees every term. Evolv, a public hardware company, reported material weaknesses that included recognising revenue without considering terms outside its sales agreements, and poor information flow from sales to finance. Its fix added a deal desk policy, sales certifications and contract attestations.[^evolv]

#### Examples

| Company | Type | What they do | Source |
|---|---|---|---|
| Veeva | vertical, services-heavy | Subscription 84%, professional services and other 16% of fiscal 2026 revenue | 10-K[^veeva] |
| ServiceNow | enterprise subscription | Subscriptions typically run three years; a much higher share of agreements signed in the fourth quarter (2025) | 10-K[^servicenow] |

**What good looks like**

- Every financially significant term reaches finance before signature, and reps certify at close that nothing sits outside the paper.[^evolv]
- Each product in the catalogue maps to a performance obligation finance has defined. The standard requires the obligations to be identified; mapping the catalogue to them in advance is this wiki's suggested control.[^ifrs15]
- Each line carries a list price, because step 4 allocates by stand-alone selling price; whether list price is a fair proxy is for finance to decide.[^ifrs15]
- **By company type:** services-heavy companies report services apart, as Veeva does;[^veeva] enterprise companies that sign most deals in the fourth quarter need these checks staffed then.[^servicenow]

**Common issues, root causes and fixes**

- **Side terms change revenue timing:** promises outside the paper. Fix: deal desk review and rep certification. See [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).[^evolv]
- **Bundles with no line detail:** one price for several promises leaves finance nothing to allocate from. Fix: separate lines with list prices.[^ifrs15]
- **New product sold before finance has a treatment.** Fix: add the revenue treatment to launch readiness; see [CPQ and quoting](cpq-quoting.md) and FIN-H04.[^unsourced]

**Metrics teams usually watch**

- [Booking accuracy](../metrics/booking-accuracy.md): bookings that pass the check against the paper first time.
- Revenue adjustments traced to deal data, by cause (FIN-Q08).

### Usage, commitments and variable consideration

Usage-priced revenue is variable: it depends on what the customer consumes. Deloitte's 2019 interpretive guidance says cloud software that stands ready for the customer is generally a series of distinct periods. When pricing is purely a fixed rate per unit invoiced as used, a practical expedient lets revenue follow the invoice. Fixed fees, substantive minimums, changing rates or upfront fees can rule that out, and the treatment of overage depends on whether minimums reset monthly or annually.[^deloittevc] So the contract data has to carry minimums, their reset period and the rates.

#### Examples

| Company | Type | What they do | Source |
|---|---|---|---|
| Snowflake | usage, capacity | Revenue as customers consume; unused capacity can roll over, generally when more is bought at renewal; deferred revenue "not a meaningful indicator" (fiscal 2026) | 10-K[^snowflake] |
| MongoDB | usage, hybrid | Atlas 73% of fiscal 2026 revenue (66% two years earlier), recognised mainly on usage | 10-K[^mongodb] |
| Datadog | usage plus subscription | Three contract forms: committed usage apportioned monthly, committed usage delivered as used, monthly usage (2025) | 10-K[^datadog] |
| Confluent | usage, hybrid | Cloud 54% of 2025 revenue, on usage; pay-as-you-go or committed drawdown | 10-K[^cflt] |
| Twilio | API | Messaging, voice and authentication mainly on usage; email and Segment mainly subscription (2025) | 10-K[^twilio] |
| ServiceNow | enterprise adding AI | Consumption charge on some AI and data products above included credits (2025) | 10-K[^servicenow] |

Usage and AI products also run at lower gross margins than seats: about 45% for AI products in 2025 in one investor survey, against a SaaS norm of 80–90% in a VC's view, so margin is tracked by product line.[^iconiq][^bvp]

**What good looks like**

- Each usage contract form (pay-as-you-go, commitment with overage, drawdown) has a written revenue treatment.[^deloittevc][^datadog][^unsourced]
- Rollover and expiry rules are structured contract data, because they change when revenue is recognised.[^snowflake][^unsourced]
- Finance receives metered usage by contract each month from billing (BIL-H01).[^unsourced]
- **By company type:** data-infrastructure companies recognise most revenue on usage;[^snowflake][^mongodb][^cflt] seat incumbents adding AI add a consumption layer above included credits;[^servicenow] API companies mix usage and subscription lines.[^twilio]

**Common issues, root causes and fixes**

- **Commitments forecast as revenue:** bookings logic applied to usage. Fix: forecast committed, expected and variable streams. See [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md).[^revengine]
- **Rollover terms unknown to finance:** written in free text. Fix: a structured rollover field on the order.[^snowflake][^unsourced]
- **Overage treatment differs by deal:** minimums reset monthly on some contracts and annually on others. Fix: standard minimum terms, approved at the deal desk.[^deloittevc][^unsourced]

**Metrics teams usually watch**

- [Forecast accuracy](../metrics/forecast-accuracy.md) on the usage stream, apart from bookings.
- [Commitment burn rate](../metrics/commitment-burn-rate.md): consumption against commitments.

### RPO and cRPO

RPO is contracted revenue not yet recognised; cRPO is the part expected within 12 months. The definition and benchmarks are on [Remaining performance obligations](../metrics/remaining-performance-obligations.md). Companies leave different things out, so RPO is not comparable across companies, and for consumption businesses it is a floor rather than a forecast.[^servicenow][^snowflake][^cflt]

#### Examples

These disclosures are not yet on the metric page; they are kept here until its owner merges them.

| Company | RPO and what it excludes | Source |
|---|---|---|
| ServiceNow | $28.2B (+27%), 46% current; excludes contracts billed in arrears (Dec 2025) | 10-K[^servicenow] |
| Snowflake | about $9.6B, about 55% within 12 months; remaining capacity contract life 2.4 years on average (Oct 2026) | 10-Q[^snowq] |
| MongoDB | $1,472.7M: about 52% within 12 months, 46% in months 13–36 (Jan 2026) | 10-K[^mongodb] |
| Confluent | $1,459.7M, about 57% within 12 months; excludes pay-as-you-go (Dec 2025) | 10-K[^cflt] |
| Datadog | $3,461.2M against $2,273.1M a year earlier; substantially all within 24 months; no cRPO split | 10-K[^datadog] |

**What good looks like**

- RPO and cRPO are reported with what they exclude: arrears billing, on-demand or pay-as-you-go.[^servicenow][^snowflake][^cflt]
- Consumption businesses say how the 12-month share is estimated, as Snowflake does from past consumption.[^snowflake]
- RPO is read next to the usage forecast, never in place of it.[^snowflake][^revengine]
- **By company type:** seat subscriptions billed annually report cRPO as a growth measure;[^salesforce] for consumption companies it misses on-demand and pay-as-you-go use, so it is a floor.[^snowflake][^cflt][^mongodb]

**Common issues, root causes and fixes**

- **RPO used as the revenue forecast.** Fix: forecast from consumption and show RPO as the committed floor. See [RPO read as a revenue forecast](../failure-modes/rpo-read-as-forecast.md).[^snowflake][^revengine]
- **RPO compared across companies** with different exclusions. Fix: compare only with exclusions stated.[^servicenow][^cflt]

**Metrics teams usually watch**

- [Remaining performance obligations](../metrics/remaining-performance-obligations.md), with cRPO growth.
- [Forecast accuracy](../metrics/forecast-accuracy.md): whether consumption forecasts beat RPO-based estimates.

### Contract costs: commissions

Sales commissions are usually incremental costs of obtaining a contract. They are capitalised and spread over the period the customer is served; if that period is a year or less they can be expensed. If a renewal commission is in line with the first one, the first commission is spread over the first term only; if not, or if there is none, over a longer period that includes expected renewals. FASB staff's example: 5% on both is in line; 6% at first and 2% on renewal is not. Commissions paid to managers on the same contract count too.[^trg57]

Datadog, for scale, reported $202.7M of deferred contract costs at 31 Dec 2025 and $66.8M of amortisation in 2025.[^datadog]

**What good looks like**

- Commission per deal and per person, managers included, reaches finance from the compensation system.[^trg57]
- Finance knows whether renewal rates are in line with first-year rates, because that sets the amortisation period, and so reviews plan changes before launch (FIN-H02).[^trg57]
- **By company type:** companies that pay no renewal commission spread the first commission over expected renewals.[^trg57]

**Common issues, root causes and fixes**

- **Commissions expensed as paid** although the period is over a year: finance has no per-deal data. Fix: a monthly commission feed by deal and person.[^trg57][^unsourced]
- **Plan change with no accounting review:** a new renewal rate changes the amortisation period. Fix: finance signs off plan changes. See [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md).[^trg57]

**Metrics teams usually watch**

- Deferred contract costs and amortisation, from the accounts.[^datadog]

## Metrics

- [Bookings, billings and revenue](../metrics/bookings-billings-revenue.md): the three numbers finance keeps apart.
- [Remaining performance obligations](../metrics/remaining-performance-obligations.md): contracted revenue not yet recognised.
- [Forecast accuracy](../metrics/forecast-accuracy.md): finance turns the bookings and usage forecast into a revenue forecast.
- [ARR bridge](../metrics/arr-bridge.md): how recurring revenue moved, by cause.
- [Booking accuracy](../metrics/booking-accuracy.md): bookings that match the paper are the base for correct revenue.
- [Commitment burn rate](../metrics/commitment-burn-rate.md): consumption against commitments, the driver of usage revenue.

## Failure modes

- [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md): commitments forecast as revenue, so consumption surprises finance.
- [RPO read as a revenue forecast](../failure-modes/rpo-read-as-forecast.md): contracted revenue mistaken for expected revenue.
- [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md): terms finance never saw change revenue timing.
- [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md): revenue recognised from a booking that doesn't match the paper.
- [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md): ARR and bookings mean different things in sales and finance.

## Auditor questions

- **FIN-Q01** Write down your definitions of bookings, billings, ARR and revenue. Who owns them, and do sales and finance report the same ARR?
  - Listen for: [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md)
  - Follow-up: ask whether pilots or contracts with opt-outs count as ARR.
- **FIN-Q02** How does finance learn about every term in a contract, including hand-added lines, side letters and emails?
  - Ask if: [Enterprise](../segments/enterprise.md), [Mid-market](../segments/mid-market.md), [Complex deal](../segments/complex-deal.md), [Physical product](../segments/physical-product.md)
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
- **FIN-Q03** Does each product in the catalogue map to a defined performance obligation? Who decides the treatment for a new product?
  - Ask if: [Services-heavy](../segments/services-heavy.md), [Software platform](../segments/software-platform.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
- **FIN-Q04** How do you recognise revenue on commitments, prepaid credits and overage? What happens to unused commitment?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [API product](../segments/api-product.md)
  - Listen for: [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md), [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md)
- **FIN-Q05** How is the revenue forecast built for usage revenue, and how does it differ from the bookings forecast?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md)
  - Listen for: [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md), [RPO read as a revenue forecast](../failure-modes/rpo-read-as-forecast.md)
- **FIN-Q06** What do RPO and cRPO include and exclude for you, and who uses them for planning?
  - Ask if: [Enterprise](../segments/enterprise.md), [Usage-based](../segments/usage-based.md)
  - Listen for: [RPO read as a revenue forecast](../failure-modes/rpo-read-as-forecast.md)
- **FIN-Q07** Does finance receive commission per deal and per person, and does it review compensation plan changes for their accounting effect?
  - Listen for: [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md)
- **FIN-Q08** How many revenue adjustments last year traced back to deal data, and what were the causes?
  - Listen for: [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md), [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md)
- **FIN-Q09** When a metric method changes (NRR, ARR), how is the change shown?
  - Listen for: [Conflicting metric definitions](../failure-modes/conflicting-metric-definitions.md)

## Maturity rubric

| Level | What an auditor can observe |
|---|---|
| 0 | ARR, bookings and revenue are used interchangeably. Finance reads contracts after the fact to find terms.[^unsourced] |
| 1 | Written definitions exist, but sales and finance report different figures. Usage revenue is forecast like bookings.[^fortune][^revengine] |
| 2 | Finance sees every non-standard term before signature through the deal desk. Products map to performance obligations. Commission data reaches finance per deal.[^evolv][^ifrs15][^trg57] |
| 3 | Revenue forecast in committed, expected and variable streams. RPO reported with its exclusions. Metric method changes shown old and new.[^revengine][^servicenow][^hubspot] |
| 4 | Revenue adjustments from deal data are near zero and reviewed quarterly. New products have a revenue treatment before launch. Usage forecast error is reported apart and falling.[^snowcall][^unsourced] |

## Handoffs

Triggers, owners and service levels below are this wiki's suggested defaults unless footnoted.[^unsourced] Inbound: CWH-H04 on [Closed-won handoff](closed-won-handoff.md) (revenue-recognition inputs) and BIL-H01 on [Billing and collections](billing-collections.md) (invoices, cash and usage). The standard for handoff service levels is on [Handoffs](../connective/handoffs.md).

- **FIN-H01** Finance → [Revenue forecasting](../connective/revenue-forecasting.md) and board reporting.
  - Trigger: month and quarter close; each forecast cycle.
  - Owner: finance, with RevOps.
  - Data that must travel: recognised revenue by stream (subscription, committed usage, variable usage, services), RPO and cRPO with exclusions, billings.[^revengine][^servicenow][^kellblog]
  - Service level: within the close calendar.
  - Failure signal: sales and finance present different revenue or ARR for the same period.
- **FIN-H02** Finance → [Go-to-market planning, quotas and compensation](../connective/gtm-planning-quotas.md).
  - Trigger: a compensation plan is drafted or changed.
  - Owner: finance reviews; sales operations owns the plan.
  - Data that must travel: first-year and renewal commission rates, who is paid on each contract, how usage is credited.[^trg57]
  - Service level: before the plan is published.
  - Failure signal: amortisation periods changed after the fact.[^trg57]
- **FIN-H03** Finance → [Billing and collections](billing-collections.md).
  - Trigger: revenue review finds an invoice, credit or usage line that doesn't match the contract.
  - Owner: revenue accounting raises it; billing corrects it.
  - Data that must travel: contract, the line in question, the correct amount, reason code.
  - Service level: before the next billing run.
  - Failure signal: the same correction repeated each month.
- **FIN-H04** Finance → [Deal desk](deal-desk.md).
  - Trigger: a new deal structure (a new commitment form, credit rule or bundle) or a change to standard terms.
  - Owner: finance decides the accounting; the deal desk updates the standard.
  - Data that must travel: the structure, its revenue treatment, approval rules.[^deloittevc][^evolv]
  - Service level: before the first deal on that structure is signed.[^evolv]
  - Failure signal: revenue treatment decided after signature.[^evolv]

## Evidence gaps

- **No operator interview** for this area; operator facts come from the deal desk, CPQ and closed-won interviews.[^operator]
- **Standards text:** the IFRS 15 source page covers only the core principle, the five steps and the dates; the ASC 606 text itself has not been read. Constraint of variable consideration, material rights from credits, breakage (expired capacity) and future-feature promises need a current accounting guide. Deloitte's variable-consideration guidance dates from 2019 and is interpretive.[^ifrs15][^deloittevc]
- **IFRS 15 and ASC 606 differences** are not covered by a source.
- **RPO norms:** only single-company disclosures; no cross-company benchmark of cRPO share by pricing model. Several disclosures here still need moving to the RPO metric page.
- **Private-company practice** (how often ARR is stretched, how finance and RevOps reconcile) rests on one press article.[^fortune]
- **Commission capitalisation in practice:** only Datadog's figures and the FASB memo.[^datadog][^trg57]
- **The maturity rubric's level 0 and level 4** descriptions are the agent's reasoning.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^ifrs15]: IFRS Foundation, "IFRS 15 Revenue from Contracts with Customers", issued 2014-05 (standard).
[^deloitte]: Deloitte, "Revenue recognition: the five steps" (ASC 606 summary), 2025-11-24.
[^deloittevc]: Deloitte, "Accounting for cloud-based or hosted software arrangements with variable consideration", 2019-12-02.
[^trg57]: FASB Transition Resource Group, memo 57 on incremental costs of obtaining a contract, 2016-11-07.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed 2026-03.
[^kellblog]: Kellogg, "Bookings vs. billings in a SaaS company", Kellblog, 2018-05-10.
[^okta22]: Okta, 10-K for fiscal 2022, filed 2022-03.
[^a16z16]: Andreessen Horowitz, "16 startup metrics", 2015-08-21.
[^fortune]: Fortune, "Founders are using creative accounting to boost lofty ARR", 2025-09-28.
[^glean]: TechCrunch, "Glean's top line crosses $300M as AI budget-cutting becomes its major selling point", 2026-05-28.
[^hubspot]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^salesforce]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^snowq]: Snowflake, 10-Q for the quarter ended 2026-10-31, filed 2026-12-04.
[^snowcall]: Snowflake, first-quarter fiscal 2026 earnings call, corrected transcript, 2025-05-21.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^mongoq]: MongoDB, 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^datadog]: Datadog, 10-K for the year ended 2025-12-31.
[^twilio]: Twilio, 10-K for the year ended 2025-12-31.
[^veeva]: Veeva Systems, 10-K for the year ended 2026-01-31, filed 2026-03-20.
[^iconiq]: ICONIQ, "2026 State of AI report: the builder's economy", 2026-07 (investor survey).
[^bvp]: Bessemer Venture Partners, "The AI pricing and monetization playbook", 2026-02-10.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^iconiqorg]: ICONIQ, "The modern GTM organization", 2026 (survey of 150+ B2B software GTM leaders).
[^anthropicjobs]: Anthropic, GTM job postings, 2026 (company).

[^accenture-filing]: Accenture FY2025 Form 10-K.

[^coso-internal-control-framework]: COSO’s published internal control framework and guidance.
