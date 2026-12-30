---
type: Funnel Area
title: "Billing and collections"
description: "Invoicing what was sold, on time, and collecting cash."
status: stable
tags: [funnel-area, billing, collections, usage-based]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
stale_after: "2027-12-11"
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: stripesr, resource: /sources/stripe-smart-retries.md }
  - { id: salesforce, resource: /sources/salesforce-10k-fy2026.md }
  - { id: sfflex, resource: /sources/salesforce-agentforce-flex-credits-2025.md }
  - { id: sfprice, resource: /sources/salesforce-pricing-update-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: snowcall, resource: /sources/snowflake-q1-fy2026-call.md }
  - { id: mongodb, resource: /sources/mongodb-10k-fy2026.md }
  - { id: mongoq, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: datadog, resource: /sources/datadog-10k-2025.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: elastic, resource: /sources/elastic-10k-fy2026.md }
  - { id: elasticq, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: twilio, resource: /sources/twilio-10k-2025.md }
  - { id: okta, resource: /sources/okta-10k-fy2026.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: atlnotice, resource: /sources/atlassian-fy26-cloud-pricing-notice.md }
  - { id: atl10k, resource: /sources/atlassian-10k-fy2026.md }
  - { id: cursor, resource: /sources/cursor-pricing-clarification-2025.md }
  - { id: clay, resource: /sources/clay-pricing-memo-2026.md }
  - { id: intercom, resource: /sources/intercom-pricing-fin.md }
  - { id: zendesk, resource: /sources/zendesk-outcome-pricing-2024.md }
  - { id: bain, resource: /sources/bain-ai-pricing-reality-check-2026.md }
  - { id: bvp, resource: /sources/bvp-ai-pricing-playbook-2026.md }
  - { id: metronome, resource: /sources/metronome-state-ubp-2025.md }
  - { id: cpaper, resource: /sources/common-paper-benchmark.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: phmanage, resource: /sources/posthog-managing-contracts.md }
  - { id: upflow, resource: /sources/upflow-b2b-payments-2024.md }
  - { id: stripe, resource: /sources/stripe-billing-analytics.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: gitproc, resource: /sources/gitlab-procurement.md }
  - { id: macc, resource: /sources/microsoft-macc-marketplace.md }
  - { id: awspo, resource: /sources/aws-marketplace-private-offers-docs.md }
  - { id: tackle, resource: /sources/tackle-state-cloud-gtm-2025.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: forrester, resource: /sources/forrester-salesforce-revops-maturity-2021.md }
  - { id: gljobs, resource: /sources/gitlab-sales-job-families.md }
x-revops-relations:
  - { rel: part_of, to: /stages/contract-to-cash.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "finance usually runs billing and collections; quote-to-cash data and rules sit in sales or revenue operations (a sub-family of sales operations at GitLab)" }
  - { rel: owned_by, to: /roles/business-systems-analyst.md, note: "the CRM-to-billing and metering-to-invoice integrations" }
  - { rel: hands_off_to, to: /areas/finance-revenue-recognition.md, note: "BIL-H01: invoices, cash, credits issued and metered usage for revenue and reconciliation" }
  - { rel: hands_off_to, to: /areas/customer-success.md, note: "BIL-H02: overdue accounts, failed payments and billing disputes" }
  - { rel: hands_off_to, to: /areas/renewals-expansion.md, note: "BIL-H03: commitment burn, overage and credits running out" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
---

# Billing and collections

## Summary

This area turns signed and self-serve commercial terms into invoices or card charges, and invoices into cash: billing schedules, usage and credit billing, price changes, cloud-marketplace billing and collections.

What good looks like:

- **Schedules come from the booked deal.** The CRM passes billing parameters to the billing system, so nothing is retyped from the PDF.[^operator] Manual quote-to-contract transfer and usage billed through spreadsheets are named causes of revenue leakage, which one research firm frames at 3–5% or more of revenue.[^mgi]
- **Usage is billed at contract rates and customers can see it first.** Commitments are billed in advance and overage monthly in arrears, as at Datadog;[^datadog] Zendesk gives customers an in-product usage dashboard.[^zendesk]
- **Price and meter changes are dated and announced.** Atlassian gave about eight weeks' notice and phased increases in at renewal.[^atlnotice] Cursor's unclear change to its meter ended in refunds.[^cursor]
- **Collections have an owner and a target.** In one vendor's data the SaaS median days sales outstanding (DSO) is about 59 days and the top quartile 38;[^upflow] long payment terms are priced, as at PostHog.[^phrules]

Top failure modes: [Usage delivered but not billed](../failure-modes/unbilled-usage.md), [Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md), [Overdue invoices not chased](../failure-modes/overdue-invoices-not-chased.md), [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md) and [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md).

Who owns it: finance usually runs billing operations and collections. A vendor-commissioned study found billing operations and finance are often left out of RevOps changes.[^forrester] The data and rules that feed billing belong with [sales operations](../roles/sales-operations.md); quote-to-cash is a sub-family of sales operations at GitLab.[^gljobs] The integrations belong with the [business systems analyst](../roles/business-systems-analyst.md).

Stage: [Contract to cash and revenue recognition](../stages/contract-to-cash.md).

## Scope

Billing and collections turns commercial terms into invoices or card charges, and invoices into cash:

- **Billing models and invoice schedules:** in advance or in arrears, frequency, ramps, the first invoice.
- **Usage, credits and overage billing:** metering, prepaid credits, dollar commitments and overage invoices.
- **Price and meter changes:** list-price increases, renewal uplifts and changes to what is metered.
- **Cloud marketplace billing:** orders and payment that run through a cloud provider's marketplace.
- **Collections:** payment terms, payment methods, overdue invoices and DSO.

Setting up the invoice schedule at close is on [Closed-won handoff](closed-won-handoff.md) (CWH-H03); renewed terms arrive from [Renewals and expansion](renewals-expansion.md) (REN-H02). Revenue recognition is on [Finance and revenue recognition](finance-revenue-recognition.md); pricing and discount approval on [Deal desk](deal-desk.md) and [CPQ and quoting](cpq-quoting.md).

## Operator view

This area has not had its own operator interview. What the maintainer said in other interviews that bears on billing, generalised:[^operator]

- **Commercial and usage terms that set up billing:** net 30, 60 or 90 days; annual, quarterly or monthly billing; ramps; auto-renewal with an uplift; prepaid credits with overage priced roughly 40–50% above the committed credit price; yearly dollar commitments drawn down across products. The full list is on [Closed-won handoff](closed-won-handoff.md#operator-view).[^operator]
- **A good set-up:** the CRM passes billing, delivery and provisioning parameters to the billing system and the product automatically, so closed won creates billing records without retyping.[^operator]
- **The chain to audit:** closed won → booking checked → provisioned → billed → revenue recognised → onboarded, with an owner and a check at each link. The operator's answers cover the provisioning and billing links;[^operator] the full chain is the wiki's framing.[^unsourced]

Nothing from the interviews covers collections, dunning (automated reminders for unpaid invoices) or disputes.

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Pilot throughput and monthly partner settlement

**Situation.** A partner-led benefits platform wanted to connect customer plans to external providers and earn fees based on eligible participation. Available premium volume was larger than near-term integration and implementation capacity.[^operator]

**Operating change.** The team ranked partners on eligible opportunity and negotiated rates, planned against staffing capacity, and increased pilot volume in agreed steps. It tracked throughput, time per connection, rejects and partner confirmation. After launch, Customer Success obtained activation and Implementation handled the connection under an SLA. RevOps reconciled period-end connected records and contracted rates with partner statements. Unclear line disputes went to the relevant broker and implementation owner. Billing waited for agreement in this case.[^operator]

**Check to apply.** Use a period-end eligible cohort and effective-dated rates. Confirm partner receipt before counting a connection as successful. Test eligibility, activation, a cancellation and a disputed line independently and identify who can release a held invoice.

#### Parallel billing during an acquisition integration

**Situation.** Two businesses had separate CRM and billing instances and different commercial rules.[^operator]

**Operating change.** Leadership decided the combined rules. The team built and tested a common CRM data model with exports from both systems, ran both billing systems in parallel and moved records gradually to the consolidated platform. It reviewed sample invoices before release and reconciled invoices for duplicate charges.[^operator]

**Observed result.** The operator recalled that all billing records were eventually moved. Exact retirement sign-off and reconciliation criteria were not recovered.[^operator]

**Check to apply.** Reconcile migrated and remaining populations by customer, contract line and billing period. Check duplicate and omitted charges, credits and effective rates. Before retiring the legacy system, have the decision owner confirm there are no billable records or unresolved exceptions left in scope.

## What good looks like by segment

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [SMB](../segments/smb.md) | Many small accounts paying by card.[^upflow] | Card on file, with failed payments retried; Stripe retries by default on new accounts, but hard declines need a new payment method.[^stripesr] | Small invoices chased by hand.[^unsourced] |
| [Mid-market](../segments/mid-market.md) | Net terms, sometimes added by hand to order forms.[^operator] | Payment and billing terms reach billing as fields, not from the PDF.[^operator] | Terms on the order form that billing never saw.[^unsourced] |
| [Enterprise](../segments/enterprise.md) | Annual invoices in advance on typical 30-day terms, as at Salesforce;[^salesforce] buyers need banking and tax details before paying a new supplier.[^gitproc] | Supplier set-up done before the first invoice.[^gitproc] | First invoice stuck in the buyer's supplier set-up.[^gitproc] |
| [Hybrid motion](../segments/hybrid-motion.md) and [Product-led](../segments/plg.md) | The same product billed by card and by invoice; MongoDB bills self-serve monthly in arrears and sales-led customers on annual contracts.[^mongoq] | One account view of both; at Elastic, monthly cloud is 10% of revenue against 41% annual.[^elasticq] | A customer billed twice after moving to a contract.[^unsourced] |
| [Usage-based](../segments/usage-based.md) | Commitments billed upfront, usage in arrears.[^snowflake][^datadog] | Overage invoiced monthly from metered usage at the contract rate.[^datadog] | Usage delivered and never invoiced.[^mgi] |
| [Hybrid pricing](../segments/hybrid-pricing.md) | Seats or a platform fee plus credits or consumption.[^servicenow][^figma] | Consumption above included credits billed as its own component, as at ServiceNow.[^servicenow] | Credits granted with seats but never enforced; Figma planned to enforce limits only from March 2026.[^figma] |
| [Seat subscription](../segments/seat-subscription.md) | Most customers pay annually in advance.[^okta] | Contractual uplifts applied at renewal.[^cpaper] | Uplift agreed in the contract but never invoiced.[^unsourced] |
| [API product](../segments/api-product.md) | Most revenue is usage-based and reacts to the economy faster than subscription.[^twilio] | Usage billed straight from metering.[^unsourced] | Usage billing planned as if it were steady subscription revenue.[^twilio] |
| [Partner channel](../segments/partner-channel.md) | A cloud marketplace bills and collects; AWS private offers set price, terms and instalments.[^awspo] | Eligible Azure marketplace purchases count against the buyer's cloud commitment.[^macc] | Marketplace fees eroding margin unseen.[^datadog] |

## Practices

### Billing models and invoice schedules

A billing model says when the customer is invoiced, how often, and for what: in advance (common for subscriptions and commitments),[^salesforce][^okta] in arrears (common for pay-as-you-go and overage),[^phmanage][^snowflake] or both, with a commitment in advance and usage above it in arrears.[^datadog] The schedule comes from the booked deal.[^operator][^mgi]

| Company or cohort | Type | What they do | Source |
|---|---|---|---|
| Salesforce | seat, enterprise | Annually in advance, typical 30-day terms; over 90% of billing value is subscription and support (fiscal 2026) | 10-K[^salesforce] |
| Snowflake | usage | Capacity contracts of one to four years, or on-demand billed monthly in arrears; capacity about 97% of revenue (fiscal 2026) | 10-K[^snowflake] |
| MongoDB | usage, hybrid | Self-serve monthly in arrears; sales-led annual contracts paid in advance or monthly in arrears; expects more contracts in arrears with no upfront commitment (fiscal 2026) | 10-K[^mongodb] |
| Confluent | usage, hybrid | Pay-as-you-go, or annual or multi-year committed drawdown (2025) | 10-K[^cflt] |
| Smaller tech companies | vendor contract benchmark | Monthly billing in 48% of agreements, annual 46%, quarterly 5% (2024) | Common Paper[^cpaper] |

Large customers who buy capacity as they consume can shift the timing of both bookings and cash, as Snowflake's finance chief noted in 2025.[^snowcall]

**What good looks like**

- Every customer's schedule is generated from the booked deal; ramps, uplifts and frequency are fields billing reads.[^operator]
- Advance and arrears billing can run on the same account, because contracts mix them.[^datadog][^mongodb]

**Common issues, root causes and fixes**

- **Schedule retyped from the contract:** no link from the CRM to billing. Fix: sync the booked deal. See [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md).[^mgi]
- **Late first invoice:** nobody is told the deal closed. Fix: closed won triggers billing set-up (CWH-H03).[^unsourced]

**Metrics teams usually watch**

- Days from closed won to first invoice.
- [Bookings, billings and revenue](../metrics/bookings-billings-revenue.md), with billings tracked apart.

### Usage metering, credits and overage billing

Usage billing needs three things to match: the meter (what the product counts), the contract rate and the invoice. Usage billed through spreadsheets is a named cause of revenue leakage.[^mgi] Structures include prepaid credits,[^operator][^sfflex] dollar commitments drawn down across products,[^operator][^cflt] overage billed in arrears at a set rate,[^datadog][^operator] and outcome pricing per resolved conversation or task.[^intercom][^zendesk]

**Rollover** is a billing rule as well as a deal term. Snowflake lets customers roll over unused capacity, generally when they buy more at renewal;[^snowflake] Bain finds about four in five vendors adding AI pricing choose capacity models with no rollover or refund.[^bain] The contract must say which applies.[^unsourced]

| Company or cohort | Type | What they do | Source |
|---|---|---|---|
| Datadog | usage plus subscription | Committed usage apportioned monthly or delivered as used, plus monthly usage; overage monthly in arrears (2025) | 10-K[^datadog] |
| Salesforce Agentforce | seat incumbent adding AI | Flex Credits at $500 per 100,000; an action uses 20 credits ($0.10) (May 2025) | announcement[^sfflex] |
| Figma | seat plus credits, PLG | AI credits on all seats in 2025; limits to be enforced from March 2026 | 10-K[^figma] |
| Intercom Fin | outcome-priced AI | $0.99 per outcome, at most once per conversation, nothing if the customer asks for a human | price page[^intercom] |
| Clay | AI-native, credits | Split credits into data credits and actions; expects 90% of customers never to hit entry action limits (Mar 2026) | memo[^clay] |
| 100 SaaS companies | vendor survey | 85% use usage-based pricing in some form, undefined in the survey (2025) | Metronome[^metronome] |

Usage invoices can clash with the buyer's budget: Bessemer reports CIOs asking to move overage invoices into next year's budget.[^bvp]

**What good looks like**

- Every usage contract has its rate, commitment, overage rate and rollover rule loaded before the start date.[^operator][^unsourced]
- Metered usage is reconciled to invoice lines monthly and the gap reported as the [Unbilled usage rate](../metrics/unbilled-usage-rate.md).[^mgi][^unsourced]
- Customers see usage and credit balance before the invoice, as with Zendesk's dashboard.[^zendesk]
- **By company type:** outcome-priced AI agents bill per resolution, so the definition of a resolution is part of the invoice.[^intercom][^zendesk]

**Common issues, root causes and fixes**

- **Usage delivered but never billed:** metering not mapped to the contract. Fix: load contract rates at provisioning and reconcile monthly. See [Usage delivered but not billed](../failure-modes/unbilled-usage.md).[^mgi]
- **Credits granted but never enforced.** Fix: enforce limits in the product before billing overage, as Figma planned from March 2026.[^figma]
- **Rollover disputes at renewal:** the contract is silent. Fix: state rollover or expiry on the order form.[^snowflake][^bain]
- **Overage the buyer can't pay this year.** Fix: agree how overage is billed and budgeted at signature.[^bvp][^unsourced]

**Metrics teams usually watch**

- [Unbilled usage rate](../metrics/unbilled-usage-rate.md) and [Commitment burn rate](../metrics/commitment-burn-rate.md).

### Price increases and meter changes

A price increase or a meter change shows up first on the invoice. Billing applies it on the right date for each customer, and customers are told before it arrives.[^atlnotice][^cursor]

| Company | Type | What they did | Source |
|---|---|---|---|
| Atlassian | seat, PLG-first | Notice on 19 Aug 2025 of increases from 15 Oct 2025 (Standard +5%, Premium +7.5%, Enterprise +7.5–10%), phased in at renewal and built into guidance | notice[^atlnotice] |
| Atlassian | same | Subscription revenue +27% in fiscal 2026, mainly from seat expansion and price increases | 10-K[^atl10k] |
| Salesforce | seat, enterprise | Average 6% list increase on Enterprise and Unlimited from 1 Aug 2025; lower editions unchanged | statement[^sfprice] |
| Cursor | AI-native, PLG | Moved Pro from 500 requests to $20 of usage at API rates; unclear communication led to refunds for 16 June–4 July 2025 | post[^cursor] |
| Clay | AI-native, credits | Cut data prices 50–90%; 30 days for existing customers to keep a legacy plan; enterprise moves at renewal | memo[^clay] |

Automatic uplifts are common: 29% of signed agreements in one vendor's benchmark have one, most often 5–8%.[^cpaper]

**What good looks like**

- Each change has a dated notice, an effective date and a rule for when each customer moves.[^atlnotice][^clay]
- Contractual uplifts are applied automatically at renewal.[^cpaper][^unsourced]
- Finance reflects the change in its plan, as Atlassian did in guidance.[^atlnotice]
- **By company type:** seat companies raise prices by edition and phase them in at renewal;[^atlnotice][^sfprice] AI-native companies change the meter itself and need opt-outs and refunds ready.[^cursor][^clay]

**Common issues, root causes and fixes**

- **Surprise charges after a meter change.** Fix: early notice, in-product usage and a refund rule. See [Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md).[^cursor]
- **Uplift missed at renewal:** it lives in contract text only. Fix: an uplift field billing reads.[^operator][^unsourced]
- **Legacy plans billed at old prices forever.** Fix: a dated choice window, as Clay gave.[^clay]

**Metrics teams usually watch**

- [Gross revenue retention](../metrics/gross-revenue-retention.md) in the two quarters after a change; refunds and credit notes by reason.

### Cloud marketplace billing

When a customer buys through a cloud marketplace, the provider bills and collects, and the purchase can count against the customer's committed cloud spend.[^macc][^awspo]

| Company or cohort | Type | What they do | Source |
|---|---|---|---|
| Microsoft Azure | platform rules | Eligible purchases count 100% of the pre-tax amount toward the Azure commitment, only via the Azure portal on a linked subscription | Microsoft Learn[^macc] |
| AWS Marketplace | platform rules | Private offers: custom price and terms, instalments, future-dated deals, auto-renewal with uplift; usage reverts to public rates when the offer ends | AWS docs[^awspo] |
| Confluent, Elastic | data infrastructure | Sold directly or through AWS, Google Cloud and Azure marketplaces, drawing down customers' cloud commitments | 10-Ks[^cflt][^elastic] |
| Datadog | usage plus subscription | Warns marketplace sales could reduce direct relationships and margins (2025) | 10-K[^datadog] |
| Cloud sellers | vendor survey, sample not stated | Marketplace share of revenue expected to rise from 20% to 32%; multi-cloud sellers 29% through marketplaces against 3% single-cloud | Tackle[^tackle] |

**What good looks like**

- Private offers carry the price, term and uplift the deal desk approved, and their end dates are tracked.[^awspo][^unsourced]
- Marketplace fees are tracked, so margin on marketplace deals is visible.[^datadog][^unsourced]

**Common issues, root causes and fixes**

- **Customer charged public rates after the offer ended.** Fix: renewal tasks keyed to offer end dates.[^awspo]
- **Purchase didn't count toward the customer's cloud commitment:** bought by the wrong route. Fix: guide the buyer to the eligible route.[^macc]
- **Marketplace deals missing from billing reports.** Fix: reconcile marketplace disbursements to the CRM monthly.[^unsourced]

**Metrics teams usually watch**

- Marketplace share of billings, and fees as a share of marketplace billings.[^tackle]

### Collections and days sales outstanding

[Days sales outstanding](../metrics/days-sales-outstanding.md) is how many days of sales sit unpaid in receivables; its benchmarks are on that page. The headline: in one vendor's data the SaaS median is about 59 days and the top quartile 38.[^upflow]

What shortens it:

- **Payment terms priced when they stretch.** PostHog lowers the discount by 2.5 points for every 15 days beyond net 30, and gives no discount to monthly payers.[^phrules]
- **Card or direct debit where possible.** In the same vendor's data, card-heavy payment mixes were paid far sooner; the figures are on the DSO page.[^upflow]
- **Supplier set-up done early.** A buyer can't pay a new supplier until it has its banking and tax details.[^gitproc]
- **An ageing report reviewed weekly.** Billing tools group unpaid balances by how long they have been outstanding.[^stripe]

**What good looks like**

- DSO is reported monthly against a target, with the method stated.[^upflow][^unsourced]
- Every invoice in the oldest ageing bands has an owner.[^stripe][^unsourced]
- Payment terms beyond the standard are approved and priced at the deal desk.[^phrules]
- **By company type:** card-heavy SMB and product-led sellers chase failed payments more than late ones;[^upflow] enterprise sellers chase supplier set-up and purchase orders.[^gitproc]

**Common issues, root causes and fixes**

- **Overdue invoices nobody chases:** no owner, no ageing review. Fix: a weekly review with owners. See [Overdue invoices not chased](../failure-modes/overdue-invoices-not-chased.md).[^stripe][^unsourced]
- **Long payment terms given free.** Fix: price them in the discount ladder.[^phrules]
- **First invoice stuck at the buyer.** Fix: send supplier forms with the contract.[^gitproc]
- **Disputes from invoices that don't match the contract.** Fix: generate invoices from the booked deal. See [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md).[^mgi]

**Metrics teams usually watch**

- [Days sales outstanding](../metrics/days-sales-outstanding.md); share of receivables over 60 days, from the ageing report;[^stripe] share collected by card or direct debit.[^upflow]

## Metrics

- [Days sales outstanding](../metrics/days-sales-outstanding.md): how long invoices take to turn into cash.
- [Unbilled usage rate](../metrics/unbilled-usage-rate.md): usage the product delivered that no invoice charged for.
- [Commitment burn rate](../metrics/commitment-burn-rate.md): how fast prepaid credits or commitments are used, which drives overage and early renewal.
- [Bookings, billings and revenue](../metrics/bookings-billings-revenue.md): billings kept apart from bookings and revenue.
- [Booking accuracy](../metrics/booking-accuracy.md): bookings that don't match the paper become invoices that don't either.
- [Gross revenue retention](../metrics/gross-revenue-retention.md): watched after price or meter changes.
- [Collection effectiveness index](../metrics/collection-effectiveness-index.md): how much of what was collectable in the month was collected, beside DSO.
- [Bad debt rate](../metrics/bad-debt-rate.md): what is written off or provided for, against revenue.

## Failure modes

- [Usage delivered but not billed](../failure-modes/unbilled-usage.md): metered usage that never reaches an invoice at the contract rate.
- [Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md): a change in price or meter shows up on invoices before customers understand it.
- [Overdue invoices not chased](../failure-modes/overdue-invoices-not-chased.md): late first invoices and overdue balances with no owner.
- [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md): numbers drift between the quote and the invoice.
- [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md): billing set up from a booking that doesn't match the signed paper.
- [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md): payment or billing terms billing never saw.

## Auditor questions

- **BIL-Q01** How is a new customer's invoice schedule created: from the booked deal, or typed from the contract?
  - Listen for: [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md), [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md)
  - Follow-up: pick three recent deals and compare the contract, the booking and the first invoice.
- **BIL-Q02** How many days does it usually take from closed won to the first invoice? Has an invoice ever been forgotten?
  - Listen for: [Overdue invoices not chased](../failure-modes/overdue-invoices-not-chased.md)
- **BIL-Q03** How does metered usage become an invoice line, and how do you check every unit of usage above a commitment was billed at the contract rate?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [API product](../segments/api-product.md), [Data product](../segments/data-product.md)
  - Listen for: [Usage delivered but not billed](../failure-modes/unbilled-usage.md)
- **BIL-Q04** What happens to unused credits or commitment at the end of a term, and where is that written?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md)
  - Listen for: [Usage delivered but not billed](../failure-modes/unbilled-usage.md), [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [Commitments and notice dates untracked after signing](../failure-modes/commitments-and-notice-dates-untracked.md)
- **BIL-Q05** Can customers see their usage or credit balance before the invoice arrives?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [Product-led](../segments/plg.md)
  - Listen for: [Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md)
- **BIL-Q06** Take your last price increase or pricing change. How were customers told, when did billing apply it, and how many refunds or disputes followed?
  - Listen for: [Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md)
- **BIL-Q07** How are renewal uplifts applied? Show me a renewal where the uplift was billed.
  - Ask if: [Seat subscription](../segments/seat-subscription.md), [Enterprise](../segments/enterprise.md), [Mid-market](../segments/mid-market.md)
  - Listen for: [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
- **BIL-Q08** What is your DSO, and who reviews the ageing report? Who owns an invoice that is 30 days overdue?
  - Listen for: [Overdue invoices not chased](../failure-modes/overdue-invoices-not-chased.md)
- **BIL-Q09** Do marketplace orders show up in the CRM and billing reports, and who tracks when private offers end?
  - Ask if: [Partner channel](../segments/partner-channel.md)
  - Listen for: [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md)
- **BIL-Q10** How does a self-serve customer move onto a sales contract without being billed twice?
  - Ask if: [Product-led](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md)

## Maturity rubric

| Level | What an auditor can observe |
|---|---|
| 0 | Invoices are created by hand from contracts or memory. Nobody can list customers who weren't invoiced last month. DSO isn't known.[^unsourced] |
| 1 | A billing tool holds every customer, but schedules are typed from the contract. Usage is billed from spreadsheets. Overdue invoices are chased when someone notices.[^mgi][^unsourced] |
| 2 | Billing schedules are generated from the booked deal. Payment terms beyond the standard are approved. An ageing report and DSO are reviewed monthly.[^operator][^phrules][^stripe] |
| 3 | Usage flows from metering to invoices at contract rates, reconciled monthly. Customers see usage before invoices. Price changes have dated notices and migration rules. Marketplace orders are reconciled to the CRM.[^datadog][^zendesk][^atlnotice][^unsourced] |
| 4 | Unbilled usage and DSO are measured against targets and trending down. Commitment burn alerts reach renewal owners. Billing exceptions are fixed at the source.[^upflow][^unsourced] |

## Handoffs

Inbound: CWH-H03 on [Closed-won handoff](closed-won-handoff.md) (invoice schedule at close), REN-H02 on [Renewals and expansion](renewals-expansion.md) (renewed terms) and CPQ-H05 on [CPQ and quoting](cpq-quoting.md). Service levels are set on [Handoffs](../connective/handoffs.md); triggers, owners and levels below are this wiki's suggested defaults unless footnoted.[^unsourced]

- **BIL-H01** Billing → [Finance and revenue recognition](finance-revenue-recognition.md).
  - Trigger: each billing run, and month end.
  - Owner: billing operations sends; revenue accounting receives.
  - Data that must travel: invoices, credit notes and refunds, cash received, metered usage by contract, credit balances and rollover.[^snowflake]
  - Service level: before the month's books close.
  - Failure signal: revenue and billings that can't be reconciled; usage revenue estimated without metered data.[^mongodb]
- **BIL-H02** Billing → [Customer success](customer-success.md).
  - Trigger: an invoice passes a set number of days overdue, a card payment fails, or a customer disputes an invoice.
  - Owner: billing raises it; the account's CS owner acts.
  - Data that must travel: account, invoice, amount, days overdue, dispute reason.[^stripe]
  - Service level: same week.
  - Failure signal: accounts churn with unpaid balances nobody in CS knew about.
- **BIL-H03** Billing → [Renewals and expansion](renewals-expansion.md).
  - Trigger: a commitment or credit balance is projected to run out before the term ends, or overage passes a threshold.
  - Owner: billing or RevOps flags it; the renewal or expansion owner acts.
  - Data that must travel: commitment, consumption to date, projected run-out date, overage billed.[^revengine]
  - Service level: weekly.
  - Failure signal: customers buying more capacity or renewing early with no opportunity created; Snowflake notes consumption often exceeds the initial commitment and leads to early renewals.[^snowflake]

## Evidence gaps

- **No operator interview** for this area; operator facts come from the deal desk, CPQ and closed-won interviews.[^operator]
- **Collections practice:** dunning, retries for failed card payments, dispute handling and write-offs have no source.
- **DSO benchmark** rests on one vendor's platform data, data period not stated.[^upflow]
- **Unbilled usage:** no measured rate; the revenue-leakage framing is an analyst summary.[^mgi]
- **Rollover and expiry:** Snowflake's rollover and Bain's no-rollover capacity models disagree, and no source counts how common each is.[^snowflake][^bain]
- **Marketplace billing** shares come from a vendor survey with no stated sample size.[^tackle]
- **Tax, currency and invoicing rules by country,** partner billing and services billing have no source.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^salesforce]: Salesforce, 10-K for fiscal 2026, filed 2026-03-02.
[^sfflex]: Salesforce, "Agentforce flexible pricing (Flex Credits)", announcement, 2025-05-15.
[^sfprice]: Salesforce, pricing update, 2025-06-17.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^snowcall]: Snowflake, first-quarter fiscal 2026 earnings call, corrected transcript, 2025-05-21.
[^mongodb]: MongoDB, 10-K for fiscal 2026, filed 2026-03-11.
[^mongoq]: MongoDB, 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^datadog]: Datadog, 10-K for the year ended 2025-12-31.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^elastic]: Elastic, 10-K for the fiscal year ended 2026-04-30.
[^elasticq]: Elastic, 10-Q for the quarter ended 2026-10-31, filed 2026-11-20.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^twilio]: Twilio, 10-K for the year ended 2025-12-31.
[^okta]: Okta, 10-K for fiscal 2026, filed 2026-03.
[^figma]: Figma, 10-K for the year ended 2025-12-31, filed 2026-02-18.
[^atlnotice]: Atlassian, "Notice of FY26 cloud pricing changes", 2025-09.
[^atl10k]: Atlassian, 10-K for fiscal 2026, filed 2026-08-14.
[^cursor]: Cursor, "Clarifying our pricing", 2025-07-04.
[^clay]: Clay, pricing memo (published), 2026-03-11.
[^intercom]: Intercom, pricing page for Fin AI Agent, undated (read 2026-12).
[^zendesk]: Zendesk, outcome-based pricing announcement, 2024-08-28.
[^bain]: Bain & Company, "AI pricing: a reality check on effort, usage and outcomes", 2026-08-10.
[^bvp]: Bessemer Venture Partners, "The AI pricing and monetization playbook", 2026-02-10.
[^metronome]: Metronome, "State of usage-based pricing 2025" (vendor survey).
[^cpaper]: Common Paper, contract benchmark, second edition, 2024 (vendor).
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^phmanage]: PostHog Handbook, "Managing contracts", undated.
[^upflow]: Upflow, "State of B2B payments 2024", 2024-07-12 (vendor).
[^stripe]: Stripe, "Billing analytics" documentation, undated (vendor).
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^gitproc]: GitLab Handbook, "Procurement", modified 2026-11-04.
[^macc]: Microsoft Learn, "Azure consumption commitment benefit", 2025-10-24.
[^awspo]: AWS, "Preparing a private offer for your AWS Marketplace product", undated.
[^tackle]: Tackle, "2025 State of cloud GTM report", 2025-10 (vendor survey).
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^forrester]: Forrester for Salesforce, "The Revenue Operations Maturity Index", 2021 (vendor-commissioned survey).
[^gljobs]: GitLab Handbook, "Sales job families", 2026-03-04.
[^stripesr]: Stripe, "Automate payment retries" documentation, undated, read 2026-12-29 (vendor).
