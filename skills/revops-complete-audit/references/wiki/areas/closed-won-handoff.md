---
type: Funnel Area
title: "Closed-won handoff"
description: "Turning a signed deal into a checked booking, a provisioned product, a billing schedule, revenue-recognition inputs and a customer kickoff without losing context."
status: stable
tags: [funnel-area, handoff, order-management, provisioning, billing, revenue-recognition]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: glorder, resource: /sources/gitlab-order-processing.md }
  - { id: gldd, resource: /sources/gitlab-deal-desk.md }
  - { id: glkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: gljobs, resource: /sources/gitlab-sales-job-families.md }
  - { id: glpre, resource: /sources/gitlab-presales-postsales-transition.md }
  - { id: gltechwin, resource: /sources/gitlab-technical-win.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: ifrs15, resource: /sources/ifrs15-standard-page.md }
  - { id: deloitte, resource: /sources/deloitte-asc606-2025.md }
  - { id: deloittevc, resource: /sources/deloitte-saas-variable-consideration-2019.md }
  - { id: trg57, resource: /sources/fasb-trg-57-commissions-2016.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: worldcc, resource: /sources/worldcc-contract-mgmt-2025.md }
  - { id: worldccterms, resource: /sources/worldcc-negotiated-terms-2024.md }
  - { id: cpaper, resource: /sources/common-paper-benchmark.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: phmanage, resource: /sources/posthog-managing-contracts.md }
  - { id: okta, resource: /sources/okta-10k-fy2026.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: revrenew, resource: /sources/revengine-renewals-salesforce.md }
  - { id: sfben, resource: /sources/salesforceben-renewal-flow.md }
  - { id: gainsight, resource: /sources/gainsight-renewal-center.md }
  - { id: gdpr, resource: /sources/gdpr-art-28.md }
  - { id: datadog25, resource: /sources/datadog-10k-2025.md }
  - { id: mongoq, resource: /sources/mongodb-10q-q3-fy27.md }
  - { id: elasticq, resource: /sources/elastic-10q-q2-fy27.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: figma, resource: /sources/figma-10k-fy25.md }
  - { id: awspo, resource: /sources/aws-marketplace-private-offers-docs.md }
  - { id: macc, resource: /sources/microsoft-macc-marketplace.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
  - { id: murphy, resource: /sources/murphy-handoff-2026.md }
  - { id: jointcomm, resource: /sources/joint-commission-sea58-handoffs-2017.md }
x-revops-relations:
  - { rel: part_of, to: /stages/contract-to-cash.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "order management (the booking check) often sits under the deal desk manager" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "owns the won-stage rules and the handoff package; RevOps in smaller companies" }
  - { rel: owned_by, to: /roles/business-systems-analyst.md, note: "the CRM-to-billing and CRM-to-product feeds; quote-to-cash systems" }
  - { rel: hands_off_to, to: /areas/finance-revenue-recognition.md, note: "CWH-H04: booked deal, contract terms and performance obligations" }
  - { rel: hands_off_to, to: /areas/billing-collections.md, note: "CWH-H03: invoice schedule, payment terms, credits and commitments" }
  - { rel: hands_off_to, to: /areas/onboarding-implementation.md, note: "CWH-H05: goals, promises, stakeholders and provisioned access" }
  - { rel: hands_off_to, to: /areas/renewals-expansion.md, note: "CWH-H06: renewal opportunity created at close, with term and uplift" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
---

# Closed-won handoff

## Summary

This area covers what happens between a signature and a customer who is using, paying for and correctly accounted for the product: the won-stage rules, the booking check, provisioning, billing set-up, revenue-recognition inputs and the kickoff.

What good looks like:

- **Won means signed, approved and complete.** No deal is won while a desk approval is open, and the CRM passes billing and provisioning parameters on without retyping.[^operator]
- **Every won deal is checked against the signed paper.** GitLab targets 95% of deals approved by finance without rejection, and reached 95.64% in one quarter.[^glkpi] Reps certify that no terms sit outside the paper, as in Evolv's fix for a material weakness.[^evolv]
- **Closed won feeds delivery and billing without retyping:** the CRM passes provisioning and billing parameters downstream, and won deals with no delivery record are reported.[^operator]
- **Finance gets what the five revenue steps need:** the contract, each distinct promise, the price with its variable parts, and delivery dates.[^ifrs15]
- **The customer's context travels in a standard package,** and the customer success manager meets the deal before it closes, as at GitLab.[^glpre] Customers who must repeat themselves are the sign it failed.[^murphy] Use the [Closed-won handoff package](../templates/closed-won-handoff-package.md).

Top failure modes: [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md), [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md), [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md), [Usage delivered but not billed](../failure-modes/unbilled-usage.md) and [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md).

Who owns it: at GitLab, order management and the deal desk report to the same manager, and quote-to-cash is a sub-family of sales operations.[^gljobs] See the [deal desk](../roles/deal-desk.md), [sales operations](../roles/sales-operations.md) and [business systems analyst](../roles/business-systems-analyst.md) roles.

Stage: [Contract to cash and revenue recognition](../stages/contract-to-cash.md).

## Scope

From a signed, approved quote (the end of [CPQ and quoting](cpq-quoting.md) and [Deal desk](deal-desk.md)) to a customer who is live, invoiced and correctly accounted for: the won-stage definition, the booking check, provisioning, billing set-up, revenue-recognition inputs and the kickoff. The fields that travel are listed once, in the [Closed-won handoff package](../templates/closed-won-handoff-package.md). Collecting cash is on [Billing and collections](billing-collections.md), the accounting on [Finance and revenue recognition](finance-revenue-recognition.md), onboarding on [Onboarding and implementation](onboarding-implementation.md), and handoff service levels on [Handoffs](../connective/handoffs.md).

## Operator view

From the maintainer's interviews, generalised:[^operator]

- **Most companies hand off by hand.** Quoting runs in documents, spreadsheets or a tool not connected to the CRM; after a deal is won, a technical or product team types the delivery parameters into the product's systems.[^operator]
- **A good set-up is connected end to end.** The quoting tool takes list prices and the catalogue from the CRM, quotes sync back to the opportunity, and the CRM passes billing, delivery and provisioning parameters to the product and billing system automatically.[^operator]
- **What the operator watched:** quotes with no opportunity; advanced or won opportunities with no quote; won opportunities with no delivery or provisioning; discounts above the usual threshold; quotes with a blank product or price; quotes waiting for approval; and mismatches between the quote and the opportunity.[^operator]
- **A deal moved only when every desk had approved it.** At a software company, a deal could need the pricing desk and a separate custom-product desk; engineering checked that a custom product and its delivery were feasible.[^operator]
- **Commercial terms that set up billing:** payment terms of net 30, 60 or 90 days; billing annually upfront, quarterly or monthly; ramped multi-year deals; contracts that renewed automatically with a percentage uplift.[^operator]
- **Usage terms that set up provisioning and billing:** prepaid credits quoted as credits per year × list price × (1 − discount), with overage priced roughly 40–50% above the committed credit price; or a yearly dollar commitment drawn down across products and credits.[^operator]
- **The chain to audit:** closed won → booking checked → provisioned → billed → revenue recognised → onboarded. Each link has an owner and a check. The operator's answers cover the provisioning and billing links;[^operator] the full chain is the wiki's framing.[^unsourced]

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Signed order and delivery as separate gates

**Situation.** A commercial analytics provider found signed agreements outside Closed Won and won records missing billing or contract information.[^operator]

**Operating change.** Deal Desk checked the executed agreement, CRM fields and winning quote. Sellers fixed quote fields and RevOps corrected other CRM fields. The approved order triggered the product delivery handoff. The finance schedule workflow waited for delivery in this company’s process. RevOps reconciled the three systems weekly and assigned exceptions.[^operator]

**Observed result.** Automation reduced manual Finance work and the operator reported a shorter close. The interview did not isolate the impact of individual changes.[^operator]

**Check to apply.** Sample signed-but-open deals and approved-but-undelivered deals. Validate signer and billing details, term dates, payment cadence and line quantities as applicable. Check each downstream event has evidence and an owner for unresolved exceptions.

## What good looks like by segment

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Mid-market](../segments/mid-market.md) | Order form plus master agreement, with special terms added by hand.[^operator] | Any hand-added term is checked before the deal counts.[^unsourced] | Special terms live only in the PDF.[^unsourced] |
| [Enterprise](../segments/enterprise.md) | Redlined paper; PostHog accepts the customer's own paper usually only above about $200k a year.[^phrules] | Order management compares the signed paper with the booking; finance approves it.[^glkpi] | Price changes in the redlines missing from the booking; price is the most disputed contract term in one survey.[^worldccterms] |
| [Hybrid motion](../segments/hybrid-motion.md) | MongoDB bills self-serve usage monthly in arrears and sales-led customers on annual contracts.[^mongoq] | The contract attaches to the existing self-serve account.[^unsourced] | Double billing when the self-serve plan isn't cancelled.[^unsourced] |
| [Usage-based](../segments/usage-based.md) | Revenue follows consumption, not the contract.[^snowflake] | Metering and committed and overage rates loaded before the start date.[^operator] | Usage billed at the wrong rate, or not at all.[^mgi] |
| [Data product](../segments/data-product.md) | A custom product is a data slice, field bundle, frequency and delivery method.[^operator] | Delivery parameters captured on the quote and passed on automatically.[^operator] | A technical team retypes them from the order form.[^operator] |
| [Simple deal](../segments/simple-deal.md) and [Complex deal](../segments/complex-deal.md) | Complex deals carry ramps, custom products, several desks and redlines.[^operator] | Simple deals provision with no human step; complex deals are won only when every desk has approved.[^operator] | A person still starts provisioning for a standard deal.[^operator] |
| [Sensitive data](../segments/sensitive-data.md) | A data-processing agreement sets how data is processed and returned.[^gdpr] | Its terms (data types, sub-processors, deletion) reach the delivery team.[^gdpr] | Provisioning in a region or with a sub-processor the agreement doesn't allow.[^gdpr] |

## Practices

### What "closed won" must mean

Closed won sets commission, bookings, provisioning, billing and the renewal date in motion. This wiki suggests four conditions before a deal may be marked won:[^unsourced] signed paper attached; every non-standard term approved before the quote went out and re-approved if it changed;[^glorder] no desk approval (pricing, custom product, legal) still open;[^operator] and the order fields in Part A of the [handoff package](../templates/closed-won-handoff-package.md) filled in, enforced at the won stage.

- **A technical win is not a close.** The customer's technical team can agree the product fits while the deal is still lost on budget.[^gltechwin]
- **The renewal starts here.** Some teams create the renewal opportunity automatically at close, keeping the original due date apart from the close date (CWH-H06).[^sfben][^gainsight] Renewal ownership is on [Renewals and expansion](renewals-expansion.md).
- **Quarter-end bunching.** ServiceNow signs a much higher share of its agreements in the fourth quarter, so won-stage checks must be staffed for it.[^servicenow]

**What good looks like**

- No deal is closed won while any approval request on it is open.[^operator]
- The signed quote is the approved quote; any later change went back through approval.[^glorder]
- **By company type:** standard-paper deals can be checked by validation rules; enterprise deals need an order desk to confirm the signed redlines.[^glkpi]

**Common issues, root causes and fixes**

- **Deals won before signature** to hit the period. Fix: require the signed document at the won stage. See [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md).[^unsourced]
- **Won with a desk approval open:** desks work in separate channels. Fix: one approval record per deal that every desk writes to.[^operator][^unsourced]
- **Won with blank order fields:** delivery teams chase the rep. Fix: required fields at the won stage.[^operator]

**Metrics teams usually watch**

- [Booking accuracy](../metrics/booking-accuracy.md) and [Stage field completeness](../metrics/stage-field-completeness.md) at the won stage.
- Won deals with no quote attached, from the operator's list.[^operator]

### The order and booking check

The check compares what was booked in the CRM with what the customer signed, field by field (Part A of the [handoff package](../templates/closed-won-handoff-package.md)).

**Side terms are the main risk:** promises in an email, a side letter or a hand-added line. Evolv, a public hardware company, reported material weaknesses (control failures serious enough that the auditor must report them) that included recognising revenue without considering terms outside its sales agreements, and poor information flow from sales to finance. Its fix was a deal-desk policy, sales certifications and contract attestations, so every financially significant term reaches finance before signing.[^evolv]

**Why it pays.** One research firm frames revenue leakage at 3–5% or more of revenue and names manual quote-to-contract data transfer and bypassed approvals among the causes;[^mgi] a contract-management body puts average value lost from contracts at 8.6%.[^worldcc] Both are summaries of paywalled reports, not audited rates.

**What good looks like**

- Every won deal is compared with the signed paper before it counts, and the first-time pass rate has a target.[^glkpi]
- Reps certify at close that no terms sit outside the signed paper.[^evolv]
- A failed check sends the deal back with the reason; bookings, commission and provisioning wait.[^unsourced]
- **By company type:** wherever terms can be agreed outside the order form, all financially significant terms must reach finance before signing, as in Evolv's fix;[^evolv] in mid-market, reps add special terms to the order form by hand, so those terms need a check.[^operator][^unsourced]

**Common issues, root causes and fixes**

- **Booked deal differs from the contract:** the opportunity is edited apart from the quote. Fix: sync the quote to the opportunity and check every won deal. See [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md).[^operator][^glorder]
- **Side terms finance never sees.** Fix: rep certification and a deal-desk rule. See [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).[^evolv]

**Metrics teams usually watch**

- [Booking accuracy](../metrics/booking-accuracy.md): first-time pass rate of the check.
- Quote-to-opportunity mismatches, from the operator's list.[^operator]

Templates for the checks at booking: [Booking rules](../templates/booking-rules.md) and [Who signs at the buyer](../templates/buyer-signing-authority-checklist.md).

### Provisioning and delivery

Provisioning gives the customer what they bought: accounts, seats, features, keys, data feeds or credit balances. It is done by hand from the order form,[^operator] through a ticket to a delivery team, or automatically when the CRM passes the parameters to the product.[^operator] Manual set-up brings delay, typing errors and deals won but never provisioned;[^operator][^mgi] automatic set-up needs an error queue, because a wrong CRM field provisions the wrong thing silently.[^unsourced]

By offering:

- **Data products:** the delivery parameters are the product: data slice, field bundle, frequency and method. At one software company, engineering checked feasibility before close through a custom-product desk.[^operator]
- **API and open-source products:** developers adopt self-serve, and Elastic users sign up with no sales contact, so a sales contract has to plug into the same self-serve system.[^twilio][^elasticq]
- **Credits and commitments:** load the balance, the price per credit and the overage rate.[^operator] PostHog grants multi-year credit for the full term only if paid upfront, otherwise 12 months at a time.[^phmanage] Figma added AI credits to all seats in 2025 and planned to enforce limits from March 2026.[^figma]
- **Usage products:** metering live before the start date; customers can use more than they committed.[^snowflake] AWS Marketplace private offers revert to public rates when they end, so the end date is tracked.[^awspo]

**What good looks like**

- Every won deal has a provisioning record within its service level.[^operator]
- Delivery parameters are captured on the quote, not collected after close.[^operator]
- Standard products provision automatically from the CRM; only custom products need a person.[^operator]

**Common issues, root causes and fixes**

- **Manual provisioning after close:** no integration from CRM to product. Fix: capture parameters on the quote and pass them automatically. See [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md).[^operator]
- **Won but never provisioned:** no trigger, or one that fails silently. Fix: a daily report of won deals with no provisioning record.[^operator]
- **Wrong entitlements:** CRM product names don't map one-to-one to entitlements. Fix: one catalogue mapped to product entitlements.[^operator][^unsourced]
- **Metering not tied to the contract.** Fix: load contract rates into billing at provisioning. See [Usage delivered but not billed](../failure-modes/unbilled-usage.md).[^mgi]

**Metrics teams usually watch**

- [Won without provisioning](../metrics/won-without-provisioning.md) and [Time to provision](../metrics/time-to-provision.md).

### Billing set-up

Billing set-up turns the signed terms into an invoice schedule; billing itself is on [Billing and collections](billing-collections.md). The terms that must reach billing (how common each is, from one vendor's contract benchmark, is on [Billing and collections](billing-collections.md) and [Days sales outstanding](../metrics/days-sales-outstanding.md)):[^operator]

- **Payment terms:** net 30, 60 or 90 days.[^operator]
- **Billing frequency:** annual upfront, quarterly or monthly; Okta reports most of its customers pay annually in advance.[^okta]
- **Auto-renewal and uplift:** whether the contract renews and by how much the price rises; 90% of agreements in that benchmark auto-renew.[^cpaper]
- **Ramps:** GitLab treats ramps whose periods aren't 12 months as non-standard.[^gldd]
- **Credits, commitments and overage:** quantity, price, drawdown, rollover and overage rate.[^operator] Datadog bills commitments in advance and usage above them monthly in arrears;[^datadog25] Confluent sells committed drawdown.[^cflt]

**Discounts often depend on payment terms.** PostHog gives no discount for monthly payment, requires upfront payment for discounted contracts, and lowers the discount for each 15 days of terms beyond net 30,[^phrules] so billing must hold the terms the discount was approved on.

**What good looks like**

- The invoice schedule is generated from the booked deal, not typed from the PDF.[^operator][^mgi]
- Ramps, credits, commitments, overage rates and uplifts are each a field, not a note.[^operator][^unsourced]
- **By company type:** usage and hybrid companies bill commitments in advance and usage in arrears, so billing needs both.[^datadog25][^phmanage]

**Common issues, root causes and fixes**

- **Schedule retyped from the contract:** no link from CRM to billing. Fix: sync the booked deal to billing.[^mgi]
- **Overages never billed:** usage billed through spreadsheets.[^mgi] Fix: load overage rates at set-up.
- **Renewal uplift missed:** the uplift sits in contract text only. Fix: an uplift field copied to the renewal opportunity.[^operator][^revrenew]

**Metrics teams usually watch**

- Days from closed won to first invoice; [Unbilled usage rate](../metrics/unbilled-usage-rate.md).

### Revenue-recognition inputs

RevOps doesn't recognise revenue, but it owns much of the data finance needs. IFRS 15 and its US twin ASC 606 recognise revenue as promised goods or services transfer, through five steps.[^ifrs15][^deloitte] The right-hand column is this wiki's reading of what each step needs from the deal.

| Step (from the standard) | What it needs from the deal |
|---|---|
| 1. Identify the contract | The signed paper and every side term.[^evolv] |
| 2. Identify the performance obligations: each distinct promise[^ifrs15] | Products, services and hardware as separate lines; any promised future feature flagged.[^gldd] |
| 3. Determine the transaction price, including variable amounts[^ifrs15] | Discounts, credits, commitments, minimums and their reset period, overage rates, ramps.[^deloittevc] |
| 4. Allocate it by relative stand-alone selling price[^ifrs15] | List prices per line, so finance can estimate the split. |
| 5. Recognise revenue at a point in time or over time[^ifrs15] | Start, provisioning and acceptance dates; usage data. |

- **Usage is variable.** Snowflake recognises revenue as customers consume.[^snowflake] Deloitte's guidance makes the treatment depend on fixed fees, minimums and whether they reset monthly or annually.[^deloittevc]
- **Roadmap promises.** GitLab requires several approvals, including executives, before a deal that depends on a future release goes to legal.[^gldd] Whether such a promise is a separate obligation is for finance to decide.
- **Commissions** are usually capitalised and spread over the period the customer is served, so finance needs commission per deal.[^trg57]

The accounting is on [Finance and revenue recognition](finance-revenue-recognition.md).

**What good looks like**

- Every booked line maps to a performance obligation finance has defined; the standard requires the obligations, the mapping is this wiki's control.[^ifrs15]
- Deals that depend on a future feature are flagged and approved in advance.[^gldd]
- **By company type:** usage, credit and commitment deals need rates, minimums and their reset period, rollover rules and usage data.[^snowflake][^deloittevc]

**Common issues, root causes and fixes**

- **Side terms change revenue timing.** Fix: rep certification and deal-desk review.[^evolv]
- **Bundles with no line detail** leave finance nothing to allocate from. Fix: separate lines with list prices.[^ifrs15]
- **Roadmap promises in emails.** Fix: a flag and an approval for any deal that depends on a future release.[^gldd]

**Metrics teams usually watch**

- Revenue adjustments traced to deal data errors (FIN-Q08); deals flagged as dependent on a future feature.[^gldd]

### Kickoff handoff to customer success

What must travel to onboarding and customer success (goals and success measures, promises, stakeholders, risks, commercial facts) is Part B of the [handoff package](../templates/closed-won-handoff-package.md). GitLab introduces the customer success manager (CSM) during technical evaluation or proposal, before close.[^glpre] A practitioner's test: the customer arrives knowing what was promised and what the first 30 days look like.[^murphy] By analogy from hospitals, the Joint Commission asks for standardised written content plus a live exchange where the receiver can ask questions.[^jointcomm]

- **Implementation decides the renewal.** YC's Pete Koomen says Optimizely closed six-figure deals and found at renewal that customers hadn't run a single test.[^koomen]
- **AI deals** often hand off to forward-deployed engineers rather than a classic CSM.[^a16zsvc]

**What good looks like**

- The CSM is on the deal before close.[^glpre]
- The package is written into fields and then talked through with the seller on a call.[^jointcomm][^operator]

**Common issues, root causes and fixes**

- **Context lost at handoff:** customers repeat themselves and adoption is slow.[^murphy] Fix: the package plus an internal call. See [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md).
- **Promises nobody knew about**, made outside the paper.[^evolv] Fix: record promises on the deal.
- **No access at kickoff.** Fix: kickoff checks provisioning.[^unsourced]

**Metrics teams usually watch**

- Days from closed won to kickoff, against [Time to provision](../metrics/time-to-provision.md).

## Metrics

- [Booking accuracy](../metrics/booking-accuracy.md): whether the booked deal matches the signed paper the first time it is checked.
- [Won without provisioning](../metrics/won-without-provisioning.md): won deals that never reached delivery.
- [Time to provision](../metrics/time-to-provision.md): how long the customer waits for what they bought.
- [Stage field completeness](../metrics/stage-field-completeness.md): whether order fields are filled in at the won stage.
- [Unbilled usage rate](../metrics/unbilled-usage-rate.md): usage deals whose rates never reached billing.

## Failure modes

- [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md): delivery parameters retyped by hand after the deal is won.
- [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md): the CRM, billing and the signed paper disagree.
- [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md): deals marked won with blank order fields.
- [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md): usage deals treated as if the booking were the revenue.
- [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md): timing pressure that closes deals before the paper is ready.
- [Usage delivered but not billed](../failure-modes/unbilled-usage.md): contract rates and metering never set up, so usage isn't invoiced.
- [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md): onboarding starts without the seller's knowledge of the customer.

## Auditor questions

- **CWH-Q01** What has to be true before a deal can be marked closed won, and what stops a rep marking it won early?
  - Listen for: [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md), [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
  - Follow-up: if "a signed contract", ask whether the CRM checks for it.
- **CWH-Q02** Who compares a won deal with the signed paper, and how often does the check find a difference?
  - Listen for: [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md), [Contract terms answered without clause evidence](../failure-modes/contract-terms-answered-without-clause-evidence.md)
  - Follow-up: if nobody, ask CWH-Q03.
- **CWH-Q03** How does finance find out about terms agreed outside the standard order form, such as hand-added lines, side letters or emails?
  - Ask if: [Mid-market](../segments/mid-market.md), [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md), [Physical product](../segments/physical-product.md)
  - Listen for: [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
- **CWH-Q04** After a deal is won, how does the customer get access? Who sets it up, and from what data?
  - Listen for: [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md)
  - Follow-up: if "the product team types it in", ask CWH-Q05.
- **CWH-Q05** How many won deals in the last quarter had no provisioning record, and what's the usual time from won to live?
  - Skip if: CWH-Q04 described automatic provisioning with a monitored error queue.
  - Listen for: [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md)
- **CWH-Q06** For custom products, where are delivery parameters (data slice, fields, frequency, method) recorded, and who checks they can be delivered before the deal closes?
  - Ask if: [Data product](../segments/data-product.md), [API product](../segments/api-product.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md)
- **CWH-Q07** How do credits, commitments, overage rates and metering get set up for a usage deal, and how do you check usage is billed at the contract rate?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [API product](../segments/api-product.md), [Data product](../segments/data-product.md)
  - Listen for: [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md), [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md), [Usage delivered but not billed](../failure-modes/unbilled-usage.md)
- **CWH-Q08** How is the invoice schedule created: from the booked deal, or typed from the contract? Where do ramps and renewal uplifts live?
  - Listen for: [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
- **CWH-Q09** What does finance need from a deal to recognise revenue, and how does it learn about promised future features?
  - Ask if: [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md), [Services-heavy](../segments/services-heavy.md), [Professional services](../segments/professional-services.md), [Usage-based](../segments/usage-based.md)
  - Listen for: [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md), [Usage revenue forecast like bookings](../failure-modes/usage-forecast-as-bookings.md)
- **CWH-Q10** What does customer success receive at closed won, and how soon is the kickoff?
  - Listen for: [Context lost at the CS handoff](../failure-modes/context-lost-at-cs-handoff.md), [Manual provisioning after close](../failure-modes/manual-provisioning-after-close.md)

## Maturity rubric

| Level | What an auditor can observe |
|---|---|
| 0 | Closed won is the rep's call. Billing and delivery learn about deals by email or chat. Nobody can list won deals that aren't provisioned or billed.[^unsourced] |
| 1 | A signed document is expected at close, but not enforced. A person reads each contract to set up billing and provisioning by hand.[^operator] |
| 2 | Closed won requires a signed document and order fields. Order management checks deals against the paper. A report lists won deals with no provisioning.[^glkpi][^operator] |
| 3 | Quotes sync to the opportunity; billing schedules are generated from the booked deal; standard products provision automatically. Booking accuracy and time to provision are measured against targets.[^operator][^glkpi] |
| 4 | Every desk approval, rep certification and order check is recorded on the deal. Custom delivery parameters are captured on the quote. Metering, billing and revenue inputs flow without retyping, and exceptions are reviewed weekly.[^operator][^evolv][^unsourced] |

## Handoffs

Each item's title gives its direction. Service levels are set on [Handoffs](../connective/handoffs.md); triggers, owners and levels below are this wiki's suggested defaults unless footnoted.[^unsourced] The full data list is in the [handoff package](../templates/closed-won-handoff-package.md).

- **CWH-H01** Sales to order management: the booking check.
  - Trigger: the rep moves the deal to closed won.
  - Owner: order management, which at GitLab sits with the deal desk; finance or RevOps in smaller companies.[^gljobs]
  - Data that must travel: signed paper, approved quote, every desk approval, special terms, entity, billing contact, start date, term.[^glorder][^operator]
  - Service level: same or next business day. GitLab's deal desk targets 6 hours per case.[^glkpi]
  - Failure signal: bookings reversed after month end, or booking accuracy below target.[^glkpi]
- **CWH-H02** Order management to the product or delivery team: provisioning.
  - Trigger: the booking check passes.
  - Owner: the delivery team, with RevOps owning the data feed.[^operator]
  - Data that must travel: products and entitlements, seats, credit balances or commitment, delivery parameters, start date, data-processing terms.[^operator][^gdpr]
  - Service level: same day for automatic provisioning; set per product otherwise.
  - Failure signal: won deals with no provisioning record; customers asking for access.[^operator]
- **CWH-H03** Order management to billing: the invoice schedule.
  - Trigger: the booking check passes.
  - Owner: billing.
  - Data that must travel: payment terms, billing frequency, ramps, credits, commitments, overage rates, auto-renewal and uplift.[^operator][^cpaper]
  - Service level: set up before the first invoice date.
  - Failure signal: late first invoices; usage with no invoice line.[^mgi]
- **CWH-H04** Order management to revenue accounting: revenue-recognition inputs.
  - Trigger: the booking check passes; again when provisioning or acceptance happens.
  - Owner: revenue accounting.
  - Data that must travel: contract, line items with list prices, variable terms, future-feature promises, delivery and acceptance dates, commission per deal.[^ifrs15][^gldd][^trg57]
  - Service level: before the period closes.
  - Failure signal: revenue restated or adjusted for terms finance didn't know about.[^evolv]
- **CWH-H05** Sales to onboarding and customer success: the kickoff.
  - Trigger: closed won, with provisioning under way; the CSM joins before close.[^glpre]
  - Owner: the onboarding or CS lead.
  - Data that must travel: goals and success measures, promises, stakeholders, risks, services scope, renewal date and owner.[^glpre]
  - Service level: kickoff booked within a set number of days.
  - Failure signal: customers repeating what they told sales; slow adoption.[^murphy]
- **CWH-H06** Closed won to [Renewals and expansion](renewals-expansion.md): the renewal opportunity.
  - Trigger: closed won.
  - Owner: RevOps, through an automatic flow.[^sfben]
  - Data that must travel: term, original due date, renewable amount, auto-renewal and uplift.[^gainsight][^revrenew]
  - Service level: created at close.[^sfben]
  - Failure signal: renewals with no opportunity, or a due date that doesn't match the contract.[^gainsight]

## Evidence gaps

- No public benchmark for time to provision or the share of won deals unprovisioned; booking accuracy rests on GitLab's one figure.[^glkpi]
- Revenue-leakage and value-erosion figures are summaries of paywalled reports.[^mgi][^worldcc]
- Standards: the IFRS 15 page and Deloitte summary cover the five steps; the ASC 606 text is unread, and material rights from credits and future-feature promises need a fuller guide.[^ifrs15][^deloittevc]
- Handoff evidence is a clinical analogy and one practitioner; no B2B study measures what is lost at this handoff.[^jointcomm][^murphy]
- Marketplace and partner order flows rest on AWS and Microsoft documentation only.[^awspo][^macc]
- The connected "good set-up" and the custom-product desk are operator experience only.[^operator]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^glorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^gldd]: GitLab Handbook, "Deal Desk", modified 2026-10-12.
[^glkpi]: GitLab Handbook, "Deal desk and order management KPI results", modified 2024-08-16.
[^gljobs]: GitLab Handbook, "Sales job families", 2026-03-04.
[^glpre]: GitLab Handbook, "Transitioning accounts from pre-sales to post-sales", undated.
[^gltechwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed March 2026.
[^ifrs15]: IFRS Foundation, "IFRS 15 Revenue from Contracts with Customers", issued 2014-05 (standard).
[^deloitte]: Deloitte, "Revenue recognition: the five steps" (ASC 606 summary), 2025-11-24.
[^deloittevc]: Deloitte, "Accounting for cloud-based or hosted software arrangements with variable consideration", 2019-12-02.
[^trg57]: FASB Transition Resource Group, memo 57 on incremental costs of obtaining a contract, 2016-11-07.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^worldcc]: World Commerce & Contracting, contract management whitepaper, August 2025.
[^worldccterms]: World Commerce & Contracting, "Most negotiated terms", 2024.
[^cpaper]: Common Paper, contract benchmark, 2024 (vendor).
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^phmanage]: PostHog Handbook, "Managing contracts", undated.
[^okta]: Okta, 10-K for fiscal 2026, filed March 2026.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^twilio]: Twilio, S-1, 2016-10-07.
[^revrenew]: Ignacio, "How to manage renewals in Salesforce", RevOps Impact, 2023-04-03.
[^sfben]: Salesforce Ben, "Launch renewal opportunities with Salesforce Flow", 2023-02-13.
[^gainsight]: Gainsight, "Configure Renewal Center", 2026-11-30.
[^gdpr]: GDPR, Article 28 (processor), 2016.
[^datadog25]: Datadog, 10-K for the year ended 2025-12-31.
[^mongoq]: MongoDB, 10-Q for the quarter ended 2026-10-31, filed 2026-12-01.
[^elasticq]: Elastic, 10-Q for the quarter ended 2026-10-31, filed 2026-11-20.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^figma]: Figma, 10-K for the year ended 2025-12-31, filed 2026-02-18.
[^awspo]: AWS, "Preparing a private offer for your AWS Marketplace product", undated.
[^macc]: Microsoft Learn, "Azure consumption commitment benefit", 2025-10-24.
[^koomen]: Koomen, "Enterprise sales for founders", YC Library, 2024-07-08.
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^murphy]: Murphy, "The handoff is where CS goes to die", 2026-03-23 (practitioner).
[^jointcomm]: The Joint Commission, "Sentinel Event Alert 58: Inadequate hand-off communication", 2017-09-12 (clinical standard; analogy).
