---
type: Funnel Area
title: "CPQ and quoting"
description: "Configuring products, pricing and producing accurate quotes and order forms."
status: stable
tags: [funnel-area]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: gitkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: gitlab, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitjobs, resource: /sources/gitlab-sales-job-families.md }
  - { id: gitnego, resource: /sources/gitlab-customer-negotiations.md }
  - { id: gitassure, resource: /sources/gitlab-customer-assurance.md }
  - { id: ramp, resource: /sources/ramp-postings-2026.md }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: sfapprove, resource: /sources/salesforce-advanced-approvals.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: phcontracts, resource: /sources/posthog-managing-contracts.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: posthog, resource: /sources/posthog-sales-handbook.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: poyarusage, resource: /sources/poyar-usage-comp-2021.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: cpaper, resource: /sources/common-paper-benchmark.md }
  - { id: deloitte, resource: /sources/deloitte-asc606-2025.md }
  - { id: informs, resource: /sources/informs-central-pricing-2015.md }
  - { id: pricelever, resource: /sources/baker-marn-zawada-pricing-2010.md }
  - { id: lemkin, resource: /sources/saastr-confounding-discounting.md }
  - { id: gdpr, resource: /sources/gdpr-art-28.md }
  - { id: sfflex, resource: /sources/salesforce-agentforce-flex-credits-2025.md }
  - { id: sfprice, resource: /sources/salesforce-pricing-update-2025.md }
  - { id: intercom, resource: /sources/intercom-pricing-fin.md }
  - { id: clay, resource: /sources/clay-pricing-memo-2026.md }
  - { id: cursor, resource: /sources/cursor-pricing-clarification-2025.md }
  - { id: zendesk, resource: /sources/zendesk-outcome-pricing-2024.md }
  - { id: atlnotice, resource: /sources/atlassian-fy26-cloud-pricing-notice.md }
  - { id: hubspot, resource: /sources/hubs-10k-2025.md }
  - { id: datadog25, resource: /sources/datadog-10k-2025.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: awspo, resource: /sources/aws-marketplace-private-offers-docs.md }
  - { id: vertice, resource: /sources/vertice-avg-discount-q3-2026.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
x-revops-relations:
  - { rel: part_of, to: /stages/sales-deal-execution.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "catalogue, price book and quote-to-cash process" }
  - { rel: owned_by, to: /roles/crm-administrator.md, note: "configures the quoting tool, product rules and approval routing" }
  - { rel: owned_by, to: /roles/business-systems-analyst.md, note: "quote-to-cash integrations at larger companies" }
  - { rel: hands_off_to, to: /areas/deal-desk.md, note: "non-standard quotes go to the deal desk for approval" }
  - { rel: hands_off_to, to: /areas/closed-won-handoff.md, note: "the signed primary quote becomes the order" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
---

# CPQ and quoting

## Summary

CPQ and quoting covers how a seller turns a qualified opportunity into a priced, approved quote, and
how that quote's data reaches the order, provisioning, invoice and revenue.

What good looks like:

- Every quote is created from one CRM opportunity, and one primary quote sets the deal's products
  and amount.[^operator] Most companies still quote by hand in documents or a separate tool, in one
  operator's experience.[^operator]
- One owner runs the catalogue and price book (RevOps, in the operator's company).[^operator] Reps
  apply discounts inside bright-line rules and can't edit list prices;[^lemkin] the price lever is
  large, with a 1% price rise worth about 8.7% of operating profit across large public
  companies.[^pricelever]
- Variable and usage products are priced by calculators. Usage quotes state the commitment, unit
  price and overage rate; one operator's company priced overage 40–50% above the committed
  rate.[^operator]
- Non-standard quotes are approved on the quote before sending and re-approved if changed.[^gitorder]
  Who approves what is in the [Discount approval matrix](../templates/discount-approval-matrix.md).
- The signed quote flows to billing and provisioning by integration, with nothing retyped.[^operator]
  An analyst firm frames revenue leakage at 3–5% or more of revenue, partly from manual transfer
  between quote and contract.[^mgi] New products are quotable, contractable and billable before they
  go on sale.[^operator]

Top failure modes: [Quotes built outside the CRM](../failure-modes/quotes-outside-the-crm.md),
[Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md),
[Product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md),
[Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).

Owners: usually [sales operations](../roles/sales-operations.md) for the catalogue and process
(GitLab has a quote-to-cash sub-family under sales operations),[^gitjobs] a
[CRM administrator](../roles/crm-administrator.md) for the tool, and at larger companies a
[business systems](../roles/business-systems-analyst.md) owner (Ramp's quote-to-cash systems
engineer sits in engineering).[^ramp] Stage: [Sales and deal execution](../stages/sales-deal-execution.md).

## Scope

From a qualified opportunity to a signed quote that becomes an order: quoting (by hand or in a CPQ
tool, software that configures valid products, prices them from the price book and produces the
quote), the catalogue and price book, pricing calculators and usage quoting, approval routing inside
the quote, new-product launch readiness, and the quote-to-cash data flow (quote → contract → order →
provisioning → invoice → revenue). Approval bands and service levels are on [Deal desk](deal-desk.md);
the amount-matches-quote stage rule on [Pipeline](../connective/pipeline-management.md); what happens
after the order on [Closed-won handoff](closed-won-handoff.md),
[Billing and collections](billing-collections.md) and
[Finance and revenue recognition](finance-revenue-recognition.md).

## Operator view

From the maintainer's interviews, mostly about mid-market and enterprise software and data companies:

- **Quoting from the opportunity:** at one company, a rep pressed a button on the CRM opportunity to
  open the CPQ tool and create a quote tied to that opportunity.[^operator]
- **Ownership:** RevOps owned the product catalogue and the price book.[^operator]
- **What most companies do:** quoting is manual, in documents and spreadsheets, or in a tool separate
  from the CRM. After closed-won, a technical or product team enters delivery parameters by hand to
  start provisioning.[^operator]
- **A good set-up:**
  - the CPQ tool pulls list prices and the catalogue from the CRM;
  - quotes are built in the CPQ tool and sync back to the CRM;
  - the CRM passes billing, delivery and provisioning parameters to the product automatically.[^operator]
- **Integrity checks the operator watched:**
  - quotes with no opportunity;
  - advanced or won opportunities with no quote;
  - won opportunities with nothing delivered or provisioned;
  - discounts above the usual threshold;
  - quotes with a blank product or price;
  - quotes waiting for approval;
  - mismatches between the quote and the opportunity.[^operator]
- **Usage pricing at a software company:**
  - Prepaid credits were quoted as credits per year × list price per credit × (1 − discount).[^operator]
  - Overage (use above the prepaid amount) was priced about 40–50% above the committed credit price.[^operator]
  - Dollar commitments: the customer committed a yearly amount and drew it down across products and
    credits.[^operator]
  - A pricing calculator for each product, combination and bundle produced list prices from the
    product's variables.[^operator]
- **Product launches:** when the product team released a new product, it worked with RevOps so that
  price books, pricing calculators, catalogues, order forms, the CPQ tool and CRM product records
  were ready before launch.[^operator] The questions to ask of any launch: does the product change
  the legal terms, does it have pricing, are the CRM, CPQ and quoting tools ready, and are the order
  forms ready?[^operator]
- **Several desks:** a deal moved on only once every desk it went to had approved it.[^operator]

These are one operator's practices, not research. The overage premium and the credit formula in
particular rest on operator evidence only.

## What good looks like by segment

Only segments where quoting practice differs and there is evidence are listed.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | prices still being found[^koomen] | price from what the problem costs the buyer; don't quote heavy-implementation deals until the need is understood[^koomen] | — |
| [Mid-market](../segments/mid-market.md) | more products, discounts and payment options[^operator] | CPQ tied to the CRM; standard order form; approvals only on exceptions[^operator] | quotes in spreadsheets; amount typed by hand[^operator] |
| [Enterprise](../segments/enterprise.md), [Complex deals](../segments/complex-deal.md) | multi-year, ramps (prices that step up each year), redlines, several approvers[^operator] | versions locked after approval; terms changed only above a deal-size floor; deal moves only when every desk approves[^gitorder][^gitlab][^operator] | approved quote edited before sending[^gitorder] |
| [Product-led](../segments/plg.md) | self-serve plans plus sales contracts above a spend threshold[^posthog] | checkout is the quote below it; sales quotes follow published discount levels[^phrules] | — |
| [Usage-based](../segments/usage-based.md) | commitments, credits, on-demand use billed in arrears[^snowflake] | commitment, rate and overage rate on the quote; calculators set list price[^operator] | overage never billed[^mgi] |
| [Data product](../segments/data-product.md) | custom slices, field bundles, delivery frequency and method[^operator] | a calculator per product and bundle; delivery parameters on the quote[^operator] | delivery parameters typed in after closed-won[^operator] |
| [Partner and channel](../segments/partner-channel.md) | marketplace private offers act as the quote[^awspo] | standard offers built from a rate card[^awspo] | — |
| [Sensitive data](../segments/sensitive-data.md) | data-processing terms are part of the order[^gdpr] | standard data-processing agreement linked from the order form; security documents self-served[^gitnego][^gitassure] | — |
| [Low data sensitivity](../segments/low-data-sensitivity.md) | — | click-through terms on the order form[^operator] | — |

## Practices

### Quoting from the opportunity

| Way | How it works | Where it breaks |
|---|---|---|
| Manual | a document or spreadsheet template, or a quoting tool not linked to the CRM | prices typed by hand; no link to the deal; data retyped after closed-won[^operator][^mgi] |
| CPQ tied to the CRM | a quote created from the opportunity; products and prices from the price book; lines sync back | products the tool can't price push reps back to spreadsheets[^operator] |

In the operator's experience most companies still quote by hand.[^operator] An analyst firm names
manual data transfer between quote and contract as a cause of revenue leakage.[^mgi] No source gives a threshold for adopting CPQ.

**What good looks like**

- A quote can only be created from an opportunity, so every quote sent is linked to one.[^operator]
- One quote is primary; its lines become the opportunity's products and the amount follows.[^operator]
- Late stages need products: Salesforce's example rules block a stage move with no products,[^sfval]
  and a public handbook requires billing and contract details at its proposal stage.[^gitlab] The
  amount-matches-quote rule is on [Pipeline](../connective/pipeline-management.md).
- A rep can produce a standard quote without asking anyone, because small standard discounts (for
  example for annual prepayment) are automated.[^lemkin]

**Common issues, root causes and fixes**

- **Quotes in documents and spreadsheets:** no tool, or a tool that can't price the product. Fix:
  quote from the opportunity in a tool tied to the CRM. See
  [Quotes built outside the CRM](../failure-modes/quotes-outside-the-crm.md).[^operator][^mgi]
- **Amount typed by hand:** products aren't required. Fix: require products at late stages and set
  the amount from them. See [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md).[^sfval]

**Metrics teams usually watch**

- [Quote data integrity](../metrics/quote-data-integrity.md): orphan quotes and won deals with no quote.
- [Quote turnaround time](../metrics/quote-turnaround-time.md): how long a quote takes to be ready to send.
- [Stage field completeness](../metrics/stage-field-completeness.md): products present at late stages.

### Product catalogue and price book ownership

The catalogue lists every sellable product with a code, a unit and rules on what can be sold
together; the price book holds list prices by currency, region or channel. In the operator's
company RevOps owned both.[^operator]

Central ownership matters because the price lever is large and discretion leaks it. Across the
largest 1,200 public companies, a 1% price rise lifts operating profit about 8.7%; in one disguised
manufacturer, routine discounts, bonuses, financing and freight cut the base price 25%, and about a
quarter of orders fell below break-even.[^pricelever] A study of an auto lender found some
salespeople gave larger discounts than needed, and centrally set prices could earn about 20%
more.[^informs] Neither is B2B software, so read them as direction only. The same catalogue should
feed the CRM, the quoting tool, billing and the product, so a product code means the same thing
everywhere.[^operator]

Published price books mix units in one catalogue: Salesforce editions plus Agentforce add-ons from
$125 per user per month;[^sfprice] Intercom seats plus $0.99 per Fin outcome;[^intercom] Clay plans
priced in actions and data credits;[^clay] Atlassian list rises set per edition (+5% to
+10%, Oct 2025);[^atlnotice] HubSpot free products upgrading to paid Hubs.[^hubspot]

**What good looks like**

- One named owner for the catalogue and price book, and a written change process.[^operator]
- Reps can't add a product or change a list price on a quote; they can only apply a discount.[^operator]
- Every product in the price book has a matching billing plan and, where needed, a provisioning set-up.[^operator]
- **By company type:** data and API products have many variables and bundles, so the catalogue needs
  product rules and calculators.[^operator]

**Common issues, root causes and fixes**

- **Several price lists in circulation:** each team kept its own. Fix: one price book, owned by
  RevOps, read by every channel.[^operator]
- **Free-text or "miscellaneous" products on quotes:** the catalogue didn't have the product. Fix:
  block free-text lines; add the product properly. See
  [Product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md).[^operator]
- **Reps editing list prices:** the tool allowed it. Fix: lock list price; reps decide only within a
  small discount range, through approval rules.[^lemkin]

**Metrics teams usually watch**

- [Quote data integrity](../metrics/quote-data-integrity.md): quotes with blank product or price.

### Pricing calculators and usage quoting

| Model | How it is quoted | What the quote must state |
|---|---|---|
| Seat subscription | seats × price per seat × term, minus discount[^unsourced] | seats, term, billing frequency, renewal uplift[^cpaper] |
| Prepaid credits | credits per year × list price per credit × (1 − discount)[^operator] | credits, credit price, what happens to unused credits, overage rate[^operator] |
| Dollar commitment with drawdown | a yearly amount drawn down across products and credits[^operator] | the commitment, drawdown rates, overage rate[^operator] |
| Capacity with on-demand use | committed consumption; use beyond it billed in arrears[^snowflake] | the commitment, the on-demand rate[^snowflake] |
| Pay as you go | no commitment; charged after the period[^phcontracts] | the public rates, or none[^phcontracts] |

**Overage.** In the operator's company, overage was priced about 40–50% above the committed credit
price, so committing was cheaper than paying as you go.[^operator] No outside source on overage
premiums was found.

**Multi-year credits and volume discounts.** One product-led company grants a multi-year credit for
the full term only if paid upfront.[^phcontracts] It publishes discount levels by yearly spend, from
20% at $25,000–59,000 to 40% at $500,000–999,000, with none for monthly payers.[^phrules] Other
discount figures are on [Average discount by band](../metrics/average-discount-by-band.md).

**Calculators.** Where list price depends on variables (data volume, fields, refresh frequency,
delivery method, API calls), a calculator per product and bundle produces the list price, so two
reps get the same answer.[^operator]

**Why the quote matters downstream.** Usage revenue is recognised as customers consume, and they
control the timing.[^snowflake] Forecasts split committed revenue from variable
consumption.[^revengine] Paying sellers mainly on committed bookings can lead them to oversell ahead
of usage.[^poyarusage] So the committed amount and the overage rate are separate quote fields.[^revengine]

Published examples of usage units: Salesforce Flex Credits ($0.10 per action),[^sfflex] Cursor Pro
as $20 of usage at API rates,[^cursor] Confluent committed drawdown.[^cflt] Surveys of how common
each model is are on [Usage-based](../segments/usage-based.md) and
[Hybrid pricing](../segments/hybrid-pricing.md).

**What good looks like**

- Every usage quote states the committed amount, unit price, overage rate and what happens to unused commitment.[^operator]
- List prices for variable products come from a calculator, not the rep.[^operator]
- The committed amount and the expected usage are separate fields.[^revengine]
- Discounts follow written levels by spend or term.[^phrules]
- **By company type:** API products often have large accounts with no minimum, so quoting a
  commitment is a deliberate sales step.[^twilio] Data products need delivery parameters on the
  quote.[^operator]

**Common issues, root causes and fixes**

- **No overage rate on the quote:** the template had no field for it. Fix: a required field, passed
  to billing. See [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md).[^mgi]
- **Each rep prices custom data or bundles differently:** no calculator. Fix: one per product and
  bundle, owned by RevOps.[^operator]
- **Committed and expected usage mixed in one amount:** Fix: separate fields, forecast separately.
  See [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md).[^revengine]
- **Commitments far above use:** sellers paid on bookings alone. Fix: review commitment against
  expected use on the quote.[^poyarusage]

**Metrics teams usually watch**

- [Quote data integrity](../metrics/quote-data-integrity.md): usage quotes missing the overage rate or commitment.
- [Average discount by band](../metrics/average-discount-by-band.md): whether discounts follow the levels.
- Commitment use: consumption to date ÷ committed amount, by account.[^unsourced]

### Quote approval routing

The quoting tool decides which quotes are non-standard and routes them. Who approves what, the bands
and service levels are in the [Discount approval matrix](../templates/discount-approval-matrix.md)
and on [Deal desk](deal-desk.md); this section covers only the mechanics in the quote.

- **Bright lines in the tool:** control discounts rather than ban them; set bright-line rules first,
  then build them into CPQ, so reps decide nothing outside a small range.[^lemkin] Salesforce's
  example routes discounts above 25% to a sales manager and above 50% to a senior vice president,
  with legal in parallel.[^sfapprove]
- **Context travels with the request:** the reason, the previous discount, and what the company gets
  in return.[^gitorder]
- **Buyer pressure:** buyers using one spend-management vendor reported savings off list above 24%
  in every category in Q3 2026 (buyer-side vendor data; more on
  [Average discount by band](../metrics/average-discount-by-band.md)).[^vertice] AWS express private
  offers come from a rate card, so standard offers need no approver.[^awspo]

**What good looks like**

- Approval rules live in the quoting tool, not in people's heads.[^sfapprove][^lemkin]
- No quote is sent before its approval is recorded; a changed approved quote is approved again.[^gitorder]
- Quotes waiting for approval are visible as a queue with their age.[^operator]
- **By company type:** enterprise and complex deals carry more triggers and several desks.[^operator]
  Product-led companies tie approval to published discount levels.[^phrules]

**Common issues, root causes and fixes**

- **Approvals in chat with no record on the quote:** no workflow in the tool. Fix: approval on the
  quote record; requests through a case on the opportunity, not direct messages.[^gitdd] See
  [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).
- **Quote edited after approval:** the record wasn't locked. Fix: lock and re-approve.[^gitorder]
- **Tool thresholds that don't match the deal desk's bands:** set up separately. Fix: configure the
  tool from the one [approval matrix](../templates/discount-approval-matrix.md).[^unsourced]

**Metrics teams usually watch**

- [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md): approval wait.
- Quotes waiting for approval: count and age of the queue.[^operator]
- Discounts above the usual threshold: share of quotes over it.[^operator]

### New-product launch readiness

In the operator's company the product team coordinated each launch with RevOps so the product could
be quoted, contracted, provisioned and billed on day one.[^operator]
A public deal-desk handbook treats a deal that depends on a future release as an exception needing
several approvers, including executives, before legal drafts language.[^gitdd]

**Launch checklist**

| Item | Question | Usual owner |
|---|---|---|
| Legal terms | Does the product change the master agreement, order form, data-processing or security terms?[^operator] | legal |
| Pricing | Is there an approved list price, discount policy and, for usage, an overage rate?[^operator] | product and finance |
| Revenue treatment | Is it a new performance obligation (a distinct promise revenue is recognised against), and how is its revenue recognised?[^deloitte] | finance |
| Catalogue and CRM products | Do product records exist in the CRM and quoting tool, with codes?[^operator] | RevOps |
| Price books | Is it in every price book and currency it is sold in?[^operator] | RevOps |
| Pricing calculator | If price depends on variables, is the calculator built and tested?[^operator] | RevOps |
| Order forms and quote templates | Do they show the product and its terms correctly?[^operator] | RevOps and legal |
| Billing set-up | Can billing invoice it on day one, including usage and overage?[^operator] | billing operations |
| Provisioning | Do the won-deal parameters flow to the product?[^operator] | product or engineering |

Named pricing launches (Cursor's 2025 refunds after a meter change, Clay's 30-day legacy-plan
window, Zendesk's usage dashboard, Atlassian's two-month notice) are on
[Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md).[^cursor][^clay][^zendesk][^atlnotice]

**What good looks like**

- On launch day the product is in the catalogue, price book and quote template.[^operator]
- Legal has decided whether the product changes the terms.[^operator]
- Billing can invoice the product on day one.[^operator]
- **By company type:** usage and data products need metering and calculators.[^operator] Products
  touching sensitive data may need new data-processing terms, since a processing contract must state
  the types of data and purpose.[^gdpr]

**Common issues, root causes and fixes**

- **Product on sale before it can be quoted:** RevOps wasn't in the launch plan. Fix: RevOps
  coordinates with product before every launch. See
  [Product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md).[^operator]
- **Terms don't cover the product:** legal wasn't asked. Fix: legal review as a checklist item.[^operator]
- **Every early deal priced differently:** no calculator at launch. Fix: build it before launch.[^operator]
- **Customers surprised by a new meter:** Fix: notice and in-product usage before invoices arrive.
  See [Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md).[^cursor]

**Metrics teams usually watch**

- [Quote data integrity](../metrics/quote-data-integrity.md): blank product or price after a launch.[^operator]

### Quote-to-cash data flow and integrity

The chain: **quote → contract → order → provisioning → invoice → revenue.**[^operator] Each step
reads the one before; a number retyped at any step can drift.[^mgi]

| Step | What it needs from the quote | Owner page |
|---|---|---|
| Contract | price, term, terms, data-processing terms[^gdpr] | [Deal desk](deal-desk.md) |
| Order | products, quantities, dates, billing frequency, payment terms[^cpaper] | [Closed-won handoff](closed-won-handoff.md) |
| Provisioning | delivery and product parameters[^operator] | [Closed-won handoff](closed-won-handoff.md) |
| Invoice | commitment billed in advance, usage above it in arrears[^datadog25] | [Billing and collections](billing-collections.md) |
| Revenue | performance obligations and prices allocated to them[^deloitte] | [Finance and revenue recognition](finance-revenue-recognition.md) |

Revenue leakage (revenue earned but never billed) and side terms outside the quote are covered on
[Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md); one public company
fixed a material weakness from side terms with a deal-desk policy and attestations.[^evolv]

The operator's four quote checks are defined on [Quote data integrity](../metrics/quote-data-integrity.md);
the other three belong to [Closed-won handoff](closed-won-handoff.md) and [Deal desk](deal-desk.md).[^operator]

**What good looks like**

- The signed primary quote is the only source for the order; nothing is retyped.[^operator]
- Billing, delivery and provisioning parameters pass from the CRM to billing and the product by integration.[^operator]
- All financially significant terms are on the quote or order form before signature.[^evolv]
- Finance approves most orders first time; one public company targets 95% (figures on
  [Quote data integrity](../metrics/quote-data-integrity.md)).[^gitkpi]
- **By company type:** data products pass delivery parameters with the order.[^operator]
  Usage-priced companies reconcile commitments and overage against metered use, since revenue
  follows consumption.[^snowflake]

**Common issues, root causes and fixes**

- **Delivery parameters typed in after closed-won:** no integration from CRM to product. Fix: send
  them from the won deal automatically.[^operator]
- **Quote, order and invoice disagree:** copies edited separately. Fix: one source record and a
  monthly reconciliation. See [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md).[^mgi]
- **Side terms never reach finance:** terms agreed by email. Fix: all terms on the order form;
  attestations before booking.[^evolv]
- **Overage never billed:** rate not passed to billing. Fix: overage rate as a required quote field
  mapped to billing. See [Usage delivered but not billed](../failure-modes/unbilled-usage.md).[^mgi]

**Metrics teams usually watch**

- [Quote data integrity](../metrics/quote-data-integrity.md): the four exception counts.[^operator]
- Won deals with nothing provisioned: count and age, owned by [Closed-won handoff](closed-won-handoff.md).[^operator]
- First-pass order approval: orders approved by finance without rejection ÷ orders submitted.[^gitkpi]

## Metrics

- [Quote data integrity](../metrics/quote-data-integrity.md): quotes in the system, tied to deals and complete.
- [Quote turnaround time](../metrics/quote-turnaround-time.md): how fast a correct quote goes out.
- [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md): the approval part of it.
- [Average discount by band](../metrics/average-discount-by-band.md): whether quoted discounts follow policy.
- [Stage field completeness](../metrics/stage-field-completeness.md): products and quotes present at late stages.

## Failure modes

- [Quotes built outside the CRM](../failure-modes/quotes-outside-the-crm.md): no link to the deal; data retyped downstream.
- [Product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md): sold before catalogue, pricing, terms and billing exist.
- [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md): numbers drift between quote and revenue.
- [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md): terms that never reach the quote, finance or billing.
- [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md): late-stage deals without products or a quote.
- [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md): delivery parameters retyped after the win.
- [Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md): a pricing launch reaches invoices first.

## Auditor questions

- **CPQ-Q01** How does a rep create a quote? Show me one from the last week, and where it is linked to the opportunity.
  - Listen for: [Quotes built outside the CRM](../failure-modes/quotes-outside-the-crm.md)
  - Follow-up: if "a template" or "a spreadsheet", ask CPQ-Q02.
- **CPQ-Q02** After a deal is won, who types what into billing and provisioning, and from which document?
  - Listen for: [Quotes built outside the CRM](../failure-modes/quotes-outside-the-crm.md), [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md)
- **CPQ-Q03** Who owns the product catalogue and price book, and how does a list price change?
  - Listen for: [Product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md)
- **CPQ-Q04** Can a rep add a product or change a list price on a quote?
  - Listen for: [Quotes built outside the CRM](../failure-modes/quotes-outside-the-crm.md)
- **CPQ-Q05** How do you quote usage: commitments, credits, overage? Where is the overage rate recorded, and does billing read it from there?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [Data product](../segments/data-product.md), [API product](../segments/api-product.md)
  - Listen for: [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md)
- **CPQ-Q06** For products whose price depends on variables, how does a rep get the list price?
  - Ask if: [Data product](../segments/data-product.md), [API product](../segments/api-product.md), [Usage-based](../segments/usage-based.md), [Software platform](../segments/software-platform.md), [Complex deals](../segments/complex-deal.md)
  - Listen for: [Quotes built outside the CRM](../failure-modes/quotes-outside-the-crm.md)
- **CPQ-Q07** Take your last product launch. On the day it went on sale, could it be quoted, contracted and billed?
  - Listen for: [Product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md)
- **CPQ-Q08** Is there a launch checklist, and who in RevOps signs it off?
  - Skip if: CPQ-Q07 showed every item ready on launch day.
  - Listen for: [Product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md), [Pricing or meter change surprises customers](../failure-modes/pricing-change-surprises-customers.md)
- **CPQ-Q09** How many won deals last quarter had an amount, product or date different from the signed quote? How do you know?
  - Listen for: [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md)
- **CPQ-Q10** Can an approved quote be changed before it is sent, and are any terms agreed outside the quote?
  - Ask if: [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md), [Complex deals](../segments/complex-deal.md)
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [Quote, order and invoice don't match](../failure-modes/quote-order-mismatch.md)
- **CPQ-Q11** For products priced in brackets, does every unit get the bracket's price or only the units inside it, and do the quote tool and billing agree at each boundary?
  - Listen for: [Tiered and volume pricing confused](../failure-modes/tiered-and-volume-pricing-confused.md)
  - Follow-up: if unsure, price one quantity on each side of a boundary in both systems.

## Maturity rubric

| Level | What an auditor can observe |
|---|---|
| 0 None | Quotes are documents or emails; no price list anyone can point to; won deals have no quote in the CRM.[^operator] |
| 1 Templates | A standard template and price list exist, but quotes aren't linked to opportunities and amounts are typed by hand.[^operator] |
| 2 Linked | Quotes are created from the opportunity; products and list prices come from one price book; approvals are recorded on the quote.[^operator][^gitorder] |
| 3 Integrated | Primary quote lines sync to the opportunity; billing, delivery and provisioning parameters flow downstream without retyping; the four integrity counts are reviewed weekly; launches use a checklist.[^operator] |
| 4 Managed | Calculators price every variable product; integrity counts near zero on won deals; quote-to-invoice reconciliation each month; turnaround measured against a service level.[^operator] |

## Handoffs

- **CPQ-H01** Sales → CPQ (inbound)
  - Trigger: the opportunity reaches the proposal stage, where a public handbook requires billing and contract details.[^gitlab]
  - Owner: the account executive, quoting from the opportunity.[^operator]
  - Data that must travel: account, contacts, currency, products, term, billing frequency, expected usage.[^gitlab][^operator]
  - Service level: one public deal desk targets 8 hours to resolve a basic quote request.[^gitdd]
  - Failure signal: quotes created with no opportunity, or late-stage opportunities with no quote.[^operator]
- **CPQ-H02** CPQ → [Deal desk](deal-desk.md)
  - Trigger: a quote crosses an approval rule (discount, terms, product mix, custom product).[^operator][^gitorder]
  - Owner: the account executive submits; the deal desk decides.[^operator]
  - Data that must travel: the quote, the reason, the previous discount, what the company gets in return.[^gitorder]
  - Service level: set on the deal desk page; one public company targets a response in 6 business hours.[^gitdd]
  - Failure signal: approvals given in chat with no record on the quote; quotes edited after approval.[^gitorder]
- **CPQ-H03** Product → CPQ (inbound, launch)
  - Trigger: a launch date is set for a new product, bundle or price.[^operator]
  - Owner: the product owner; RevOps owns quoting readiness.[^operator]
  - Data that must travel: product definition, pricing, pricing variables, terms impact, billing model.[^operator]
  - Service level: every checklist item ready before launch.[^operator]
  - Failure signal: quotes with blank product or price for the new product.[^operator]
- **CPQ-H04** CPQ → [Closed-won handoff](closed-won-handoff.md)
  - Trigger: the primary quote is signed and the opportunity is won.[^unsourced]
  - Owner: order management approves the closing opportunity; the receiving team owns provisioning.[^gitdd]
  - Data that must travel: products, quantities, dates, delivery and provisioning parameters, all terms.[^operator]
  - Service level: one public company approves or rejects closing opportunities within 12 business hours.[^gitdd]
  - Failure signal: won deals with nothing provisioned; parameters typed in by hand.[^operator]
- **CPQ-H05** CPQ → [Billing and collections](billing-collections.md) and [Finance and revenue recognition](finance-revenue-recognition.md)
  - Trigger: the order is booked.[^unsourced]
  - Owner: RevOps sends; billing operations and finance receive.[^unsourced]
  - Data that must travel: rates, ramp steps, billing frequency, payment terms, commitment and overage rate, renewal uplift, any non-standard terms.[^evolv][^cpaper]
  - Service level: before the first invoice date.[^unsourced]
  - Failure signal: orders rejected by finance; overage never billed.[^gitkpi][^mgi]

## Evidence gaps

- **CPQ adoption:** no source on when companies adopt CPQ or what share quote by hand; "most are
  manual" is the operator's view.
- **Benchmarks:** none for the four integrity counts or quote turnaround; only one public deal desk's
  targets and contract time-to-sign.
- **Usage quoting:** no outside source on overage premiums; 40–50% is one operator's figure.
- **Leakage and central pricing:** the 3–5% is an analyst framing from a paywalled report; the
  central-pricing evidence is consumer lending and a disguised manufacturer, and the discounting
  rules come from one practitioner.
- **Launch readiness:** no source on launch checklists for quoting and billing.
- **Segments:** almost nothing on quoting in SMB, services, partner, marketplace or physical-product
  businesses, so those rows were removed rather than guessed.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^gitorder]: GitLab Handbook, "Sales order processing", 2026-12-01.
[^gitdd]: GitLab Handbook, "Deal Desk", 2026-10-12.
[^gitkpi]: GitLab Handbook, deal desk KPI results, 2024-08-16.
[^gitlab]: GitLab Handbook, "Go to market", 2026-12-01.
[^gitjobs]: GitLab Handbook, sales job families, read 2026-12.
[^gitnego]: GitLab Handbook, collaborating with legal, 2026-11-19.
[^gitassure]: GitLab Handbook, customer assurance, 2026-11-04.
[^ramp]: Ramp, job postings, read 2026.
[^sfval]: Salesforce Help, sample opportunity validation rules, undated.
[^sfapprove]: Salesforce Trailhead, sales approval steps, undated.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^twilio]: Twilio, S-1, 2016-10-07.
[^phcontracts]: PostHog Handbook, "Managing contracts", undated.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^posthog]: PostHog Handbook, sales pages, undated.
[^revengine]: RevOps Impact, "Forecasting in a usage based world", 2026-01-31.
[^poyarusage]: Poyar, switching to usage-based pricing, TechCrunch, 2021-02-23.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed March 2026.
[^cpaper]: Common Paper, cloud contract benchmark, second edition, 2024.
[^deloitte]: Deloitte, summary of ASC 606, 2025-11.
[^informs]: INFORMS, central pricing press release, 2015-08-13.
[^pricelever]: Baker, Marn and Zawada (McKinsey), pricing article in IndustryWeek, 2010.
[^lemkin]: Lemkin, "The confounding logic of discounting", SaaStr (practitioner), c. 2015.
[^gdpr]: EU General Data Protection Regulation, Article 28, 2016.
[^sfflex]: Salesforce, Agentforce Flex Credits, 2025-05-15.
[^sfprice]: Salesforce, pricing update, 2025-06-17.
[^intercom]: Intercom, Fin pricing page, read 2026-12.
[^clay]: Clay, pricing memo (published), 2026-03-11.
[^cursor]: Cursor, "Clarifying our pricing", 2025-07-04.
[^zendesk]: Zendesk, outcome-based pricing, 2024-08-28.
[^atlnotice]: Atlassian, FY26 cloud pricing notice, 2025-09.
[^hubspot]: HubSpot, 10-K for 2025, filed 2026-02-11.
[^datadog25]: Datadog, 10-K for 2025.
[^cflt]: Confluent, 10-K for 2025.
[^awspo]: AWS Marketplace, private offer docs, undated.
[^vertice]: Vertice, average discount from list, Q3 2026 preliminary (buyer-side vendor).
[^koomen]: Koomen, "Enterprise sales for founders", YC, 2024-07-08.
