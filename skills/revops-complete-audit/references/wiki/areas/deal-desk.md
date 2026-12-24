---
type: Funnel Area
title: "Deal desk"
description: "Reviewing non-standard deals: discount and term approvals, structure and margin."
status: stable
tags: [funnel-area, deal-desk]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: gitkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: gitneg, resource: /sources/gitlab-customer-negotiations.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: gitjobs, resource: /sources/gitlab-sales-job-families.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: phcontracts, resource: /sources/posthog-managing-contracts.md }
  - { id: phsales, resource: /sources/posthog-sales-handbook.md }
  - { id: larkinwp, resource: /sources/larkin-hbs-wp-2013.md }
  - { id: larkin, resource: /sources/larkin-gaming-enterprise-software-2014.md }
  - { id: baker, resource: /sources/baker-marn-zawada-pricing-2010.md }
  - { id: sfappr, resource: /sources/salesforce-advanced-approvals.md }
  - { id: commonpaper, resource: /sources/common-paper-benchmark.md }
  - { id: poyarusage, resource: /sources/poyar-usage-comp-2021.md }
  - { id: saastrdisc, resource: /sources/saastr-confounding-discounting.md }
  - { id: saastrsponsor, resource: /sources/saastr-dont-overdiscount.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: abel25, resource: /sources/lenny-abel-enterprise-2025.md }
  - { id: ramanujam, resource: /sources/lenny-ramanujam-ai-pricing-2025.md }
  - { id: revopscoop, resource: /sources/revopscoop-deal-desk-2025.md }
  - { id: anthropic, resource: /sources/anthropic-gtm-postings-2026.md }
  - { id: openai, resource: /sources/openai-gtm-postings-2026.md }
  - { id: workato, resource: /sources/revopsfm-workato-guymon-2024.md }
  - { id: degnan, resource: /sources/firstround-degnan-snowflake-2026.md }
  - { id: stripe, resource: /sources/stripe-sessions-2025-all-systems-grow.md }
  - { id: worldcc, resource: /sources/worldcc-negotiated-terms-2024.md }
  - { id: worldcc25, resource: /sources/worldcc-contract-mgmt-2025.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: okta, resource: /sources/okta-10k-fy2026.md }
  - { id: deloitte, resource: /sources/deloitte-asc606-2025.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: revengine, resource: /sources/revengine-usage-forecasting.md }
  - { id: twilio, resource: /sources/twilio-s1-2016.md }
  - { id: sfflex, resource: /sources/salesforce-agentforce-flex-credits-2025.md }
  - { id: servicenow, resource: /sources/servicenow-10k-fy2025.md }
  - { id: datadog25, resource: /sources/datadog-10k-2025.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: clay, resource: /sources/clay-pricing-memo-2026.md }
  - { id: bain, resource: /sources/bain-ai-pricing-reality-check-2026.md }
  - { id: a16zcio, resource: /sources/a16z-enterprise-ai-cio-2025.md }
  - { id: a16zsvc, resource: /sources/a16z-services-led-growth.md }
  - { id: koomen, resource: /sources/yc-koomen-enterprise-sales-2024.md }
  - { id: awspo, resource: /sources/aws-marketplace-private-offers-docs.md }
  - { id: macc, resource: /sources/microsoft-macc-marketplace.md }
x-revops-relations:
  - { rel: part_of, to: /stages/sales-deal-execution.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "a dedicated desk once volume or complexity grows; finance and legal approve within it" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "early on, a fraction of a sales ops or RevOps person's time" }
  - { rel: hands_off_to, to: /areas/closed-won-handoff.md, note: "approved terms travel to booking, billing and revenue recognition" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
  - { rel: governed_by, to: /connective/gtm-planning-quotas.md, note: "the compensation plan shapes discounting and deal timing" }
---

# Deal desk

## Summary

The deal desk reviews deals that fall outside the written standard (discounts above a rep's authority, unusual payment, billing, term, ramp or renewal terms, usage commitments, custom products and roadmap promises) and passes the approved terms on to quoting and booking.[^operator][^gitdd] It belongs to the [Sales and deal execution](../stages/sales-deal-execution.md) stage.

What good looks like:

- **"Standard" is written down** and signed off by finance and RevOps. A deal is non-standard if it crosses an approval threshold, has custom terms, or combines product, payment and billing terms outside that standard.[^operator]
- **A written approval matrix** names each approver's discount limit by segment. The quoting tool won't send a quote above the rep's band, and an edited quote is approved again.[^larkinwp][^gitorder] Every discount buys something: commitment, term or upfront payment.[^phrules][^saastrdisc] Use the [discount approval matrix](../templates/discount-approval-matrix.md).
- **One route in, timed.** One public company targets a response within 6 business hours and averaged 8 h 16 min over 12,278 cases in one quarter.[^gitdd][^gitkpi] One operator's chat-channel desk usually answered the same business day.[^operator] Speed is measured with accuracy, against a 95% first-time approval target at that company.[^gitkpi] Use the [intake form and SLA](../templates/deal-desk-intake-form.md).
- **Custom and roadmap requests** go to their own desk with engineering approval, and a deal moves only when every desk it went to has approved it.[^operator][^gitdd]
- **Finance sees every financially significant term before signature.**[^evolv]

The headline risk is quarter-end discounting: at one enterprise software vendor nearly 70% of deals closed on the quarter's last day, and deals pulled in for commission reasons carried 6.2 points more discount.[^larkinwp]

Top failure modes: [Unclear discount authority](../failure-modes/unclear-discount-authority.md), [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md), [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md).

Owners: the desk usually starts as a fraction of a RevOps or [sales operations](../roles/sales-operations.md) person's time and splits out as a dedicated [deal desk](../roles/deal-desk.md) team as volume grows.[^revopscoop]

## Scope

It covers five things: what counts as non-standard; discount guidelines and approval chains; the desk itself (staffing, intake, service levels, measures); deal structure (payment, billing, term, ramps, uplifts, credits, commitments, overage); and custom products, feasibility and roadmap promises.[^operator][^gitdd]

Building the quote, the product catalogue and price books belong to [CPQ and quoting](cpq-quoting.md). Buyer-side legal, security and data-processing reviews belong to [Procurement and security review](procurement-security-review.md). What happens after signature belongs to [Closed-won handoff](closed-won-handoff.md); this page covers only what the deal desk must pass to it. Staffing, reporting lines and when to hire are on the [deal desk role](../roles/deal-desk.md) page.

## Operator view

From the maintainer's interviews, generalised:[^operator]

- **Approval chain:** reps could approve discounts up to a threshold, sales managers up to a higher one, and the sales VP had the final say and the highest threshold. Bands and approvers differed between mid-market and enterprise. The chain rep → sales manager → sales VP is typical, but the bands vary by company.[^operator]
- **What made a deal non-standard:** crossing at least one approval threshold, having custom terms, or combining product mix, payment terms and billing terms outside the standards finance and RevOps had approved.[^operator]
- **How the desk worked:** non-standard requests were posted in a team chat channel and picked up by whichever sales manager or RevOps person was free first. Turnaround was usually the same business day.[^operator]
- **Scope by segment:** for mid-market, the desk reviewed discounts, custom terms, deal parameters and combinations outside the standard. For enterprise it did the same, plus contract redlines, and redlines were only allowed above a higher deal-size floor.[^operator]
- **How it was measured:** on speed and accuracy of review.[^operator]
- **Custom products at a software company:** a custom product meant a custom scope, a custom configuration, a custom delivery schedule or a custom delivery method. These requests went to a separate custom-product desk, also a chat channel. Engineering reviewed whether the product and its delivery were feasible. A deal moved forward only once every desk it had been submitted to had approved it.[^operator]
- **Deal structure:** payment terms of net 30, 60 or 90. Billing annual upfront, quarterly or monthly. Multi-year deals were ramped. Contracts usually renewed automatically with a percentage uplift.[^operator]
- **Usage pricing at a software company:** prepaid credits were quoted as credits per year × list price × (1 − discount). Overage was priced 40–50% above the committed credit price. With a dollar commitment, the customer committed a yearly amount and drew it down across products and credits.[^operator]
- **Beyond the desk:** the maintainer also wants the chain from closed-won to provisioned, billed and recognised, and product-launch readiness, covered. Those live on [CPQ and quoting](cpq-quoting.md) and [Closed-won handoff](closed-won-handoff.md).[^operator]

## What good looks like by segment

Only segments where practice really differs are listed.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [Early-stage](../segments/early-stage.md) | Before product-market fit, pricing is the founder's job.[^koomen] | Price from what the problem costs the buyer; treat each pricing conversation as an experiment;[^koomen] discount only for something back, such as a two-year reference.[^abel] | Selling a few self-serve seats at SMB prices, which anchors the later enterprise price.[^abel25] |
| [SMB](../segments/smb.md), [PLG](../segments/plg.md) | High volume, standard paper; sales leads come from product and billing thresholds.[^phsales] | A published ladder tied to spend and upfront payment, with no approval inside it and no discount on monthly plans.[^phrules] | Sales discounts below the self-serve price.[^unsourced] |
| [Mid-market](../segments/mid-market.md) | Discounts, custom terms and term combinations, but no redlines.[^operator] | One operator's desk reviewed these the same business day.[^operator] | Special terms added to order forms without review.[^unsourced] |
| [Enterprise](../segments/enterprise.md) | Larger discounts, redlines, longer terms.[^operator] Many enterprise buyers expect 10–20% off.[^saastrdisc] | Redlines only above a deal-size floor, at one operator's company and one product-led company;[^operator][^phrules] legal in the chain, as in one vendor's training example.[^sfappr] | Discounts deepen at quarter end.[^larkinwp] |
| [Usage-based](../segments/usage-based.md), [API product](../segments/api-product.md) | Commitments, credits and overage instead of seats;[^snowflake] large users may have no commitment.[^twilio] | Commitment sized to expected use;[^poyarusage] overage priced by rule against the credit price, as at one operator's company.[^operator] | Commitments sold far above usage to hit a bookings target.[^poyarusage] |
| [Data product](../segments/data-product.md) | Custom slices, field bundles, delivery frequency and method.[^operator] | A separate custom-product desk with engineering approval before signature.[^operator] | Custom data deals signed before anyone checks delivery.[^unsourced] |
| [Software platform](../segments/software-platform.md) | Roadmap and feature requests in negotiations.[^gitdd] | Roadmap-dependent deals need executive approval before contract language.[^gitdd] | Features promised in emails.[^unsourced] |
| [Partner channel](../segments/partner-channel.md), [Marketplace](../segments/marketplace.md) | Marketplace private offers can carry custom prices, instalments and renewal uplifts;[^awspo] eligible purchases can draw down a customer's cloud commitment.[^macc] | Partner, marketplace and direct discounts follow one matrix, so total margin is visible.[^unsourced] | Private offers created outside the deal desk.[^unsourced] |
| [Physical product](../segments/physical-product.md) | Sales agreements can carry extra-contractual terms.[^evolv] | All financially significant terms reach finance before signature, as one hardware company now requires.[^evolv] | Revenue recognised without considering extra-contractual terms.[^evolv] |

## Practices

### Standard and non-standard deals

A deal desk can only review exceptions if "standard" is written down. One operator's definition of a non-standard deal: it crosses at least one approval threshold, has custom terms, or combines product mix, payment terms and billing terms outside the standards finance and RevOps approved.[^operator] Public examples of what makes a deal non-standard:

- Payment terms other than net 30 must show on the quote and be approved.[^gitdd]
- Ramp deals whose periods aren't 12 months need approval.[^gitdd]
- A deal that depends on a future product or feature release needs several stakeholders' approval.[^gitdd]
- How far terms change depends on deal size and strategic value; minimal changes are expected on a small deal.[^gitneg]

What "standard" usually contains in smaller technology companies' signed agreements, from one vendor: payment 30 days from invoice, an annual term and automatic renewal; the figures are on [Non-standard deal share](../metrics/non-standard-deal-share.md).[^commonpaper] Standards matter most where buyers push: in one contracting survey, limitation of liability was the most negotiated term, followed by price and indemnification; price was the most disputed.[^worldcc]

Paper differs by segment. At one operator's company, the deal desk reviewed mid-market discounts and custom terms, but only enterprise deals above a higher deal-size floor could redline the contract.[^operator] A product-led company only considers redlines above $20,000 a year, and the customer's own paper above about $200,000.[^phrules]

Public companies' standard structures differ: ServiceNow subscriptions typically run three years;[^servicenow] Snowflake sells one-to-four-year capacity contracts or on-demand use;[^snowflake] Datadog has three contract forms and Confluent two.[^datadog25][^cflt]

**What good looks like**

- A written standard lists approved product mixes, payment terms, billing frequencies, term lengths and renewal terms, signed off by finance and RevOps.[^operator]
- Each non-standard element is a structured field or approval on the quote.[^gitorder]
- A deal-size floor for redlines and for using the customer's paper is written down.[^phrules][^operator]
- **By company type:** see [What good looks like by segment](#what-good-looks-like-by-segment).

**Common issues, root causes and fixes**

- **No written standard:** it lives in people's heads. Fix: write it with finance and RevOps, as one operator's company did,[^operator] and put it in the quoting tool.[^unsourced]
- **Terms typed by hand on the order form:** free text with no approval leaks value; one association puts average value lost through contracts at 8.6%.[^worldcc25] Fix: structured clauses. See [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).[^evolv]
- **A standard nobody uses:** most deals are approved as exceptions because the standard doesn't fit the market. Fix: make the exceptions approved nearly every time part of the standard.[^unsourced] In one company's test (event sponsorship, not software), sponsors on standard terms closed fastest and renewed more often than those on non-standard terms.[^saastrsponsor]

**Metrics teams usually watch**

- [Non-standard deal share](../metrics/non-standard-deal-share.md): how often deals leave the standard, and which way.
- Redline rate: share of deals with contract redlines, by segment.[^unsourced]

Templates for terms the desk approves and tracks: [MFN clause review](../templates/mfn-clause-review.md) and [Booking rules](../templates/booking-rules.md).

### Discount guidelines and approval chains

The approval matrix says who may approve which discount. Fill in the [discount approval matrix](../templates/discount-approval-matrix.md). Published examples run from a 2013 enterprise software vendor (reps up to 20%, three management levels up to 30%, 40% and 60%, the chief executive above)[^larkinwp] to a vendor training example (sales manager above 25%, senior VP above 50%, legal in parallel).[^sfappr] One operator's chain is in the Operator view. These are examples, not benchmarks; the full comparison is on [Unclear discount authority](../failure-modes/unclear-discount-authority.md).

**Why it matters.** Price is the biggest profit lever: for the largest 1,200 public companies, a 1% price rise lifted operating profit about 8.7%, more than a 1% cost cut.[^baker] Discount leakage is on [Average discount by band](../metrics/average-discount-by-band.md).

**Give-gets.** A discount should buy something: a larger commitment, a longer term, upfront payment, a reference or a signature date.[^saastrdisc][^abel] A product-led company publishes a ladder: 20% at $25–59k a year, rising to 40% at $500–999k; no discount for monthly payment; +2.5% per extra year paid upfront; −2.5% for every 15 days of payment terms beyond net 30.[^phrules] A practitioner marks list about 20% above the modelled price and automates small discounts, such as 20% for annual prepayment.[^saastrdisc] Approval requests should carry the reason, the previous discount and what the company gets in return.[^gitorder] Shrinking concession steps signal the end of a negotiation (a consultant's view).[^ramanujam]

**Quarter-end discounting.** At one enterprise software vendor, nearly 70% of deals closed on the last day of the quarter, and deals pulled in for commission reasons were discounted 6.2 points more. Lower-than-needed prices cost about 6–8% of revenue.[^larkinwp][^larkin] A practitioner estimates that large buyers wait for period end to ask for the biggest discount 7–8 times in 10.[^saastrdisc] The fix is partly in the compensation plan; see [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md). Discount levels by category and segment are on [Average discount by band](../metrics/average-discount-by-band.md).

**What good looks like**

- A written matrix names each approver and their discount limit, by segment.[^larkinwp][^operator]
- The quoting tool won't send a quote above the rep's band until approved, and an edited quote is approved again.[^gitorder]
- Every approval request states reason, previous discount and the give-get.[^gitorder]
- Unapproved discounts beyond the matrix don't count toward quota.[^phrules]
- **By company type:** see [What good looks like by segment](#what-good-looks-like-by-segment).

**Common issues, root causes and fixes**

- **Nobody knows who can approve what:** the matrix was never written, or lives in chat. Fix: bright-line rules, then enforce them in the quoting tool.[^saastrdisc][^gitorder] See [Unclear discount authority](../failure-modes/unclear-discount-authority.md).
- **Discounts deepen at quarter end:** the compensation plan rewards timing. Fix: review discount by week of quarter and change the plan.[^larkinwp]
- **Discount with nothing in return:** no give-get rule. Fix: tie each band to commitment, term or payment timing.[^phrules][^gitorder]
- **Deals clustered just under a threshold:** reps learn the limits. Fix: watch the distribution, not only the average.[^unsourced]
- **Discounts used to patch a mispriced plan:** the list price was wrong, so each deal is a negotiation. Fix: change the price book; Clay rebuilt its plans after finding its Pro tier had run at a loss.[^clay]

**Metrics teams usually watch**

- [Average discount by band](../metrics/average-discount-by-band.md): by deal size, segment, approval level and week of quarter.
- Approval escalation rate: share of quotes that need approval above the rep.[^unsourced]
- Quotes waiting for approval: count and age; see [CPQ and quoting](cpq-quoting.md).

### The deal desk itself

**Who staffs it and when.** One operator's desk was a chat channel staffed by sales managers and RevOps.[^operator] A practitioner describes the usual path: a fraction of a RevOps person's time, split out when slow legal responses, stalled redlines, hard-to-reach approvers, complex bundling or unautomated approvals pile up.[^revopscoop] At scale it is a dedicated team: GitLab has deal desk and order management specialists under one manager,[^gitjobs] Anthropic runs regional desks handling multi-year, consumption, commit and ramp structures,[^anthropic] and one scaled company ran a desk of 3 inside about 35 GTM operations staff (self-reported).[^workato] No source gives a revenue threshold; staffing and reporting lines are on the [deal desk role](../roles/deal-desk.md) page.

**Chat channel, quoting-tool approval or case.** A chat channel where the first free reviewer answers suits a small team with few exceptions, as at one operator's company, but leaves no timestamps unless logged.[^operator] Approval steps in the quoting tool handle standard discounts and terms;[^gitorder] a large company routes everything else through a case on the opportunity, not direct messages.[^gitdd]

**Service levels.** One public company aims to respond within 6 business hours, escalates at 24 hours, and assumes the request is complete when the clock starts; current-quarter requests take priority at month and quarter end.[^gitdd] It averaged 8 hours 16 minutes over 12,278 cases in one quarter, missing its target.[^gitkpi] One operator's turnaround was usually the same business day.[^operator] Defaults by request type are in the [intake form and SLA](../templates/deal-desk-intake-form.md); more figures are on [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md).

**Measures: speed and accuracy.** The same company targets 95% of opportunities approved by finance without rejection, and reached 95.64% in one quarter.[^gitkpi] A practitioner names time from contract submission to finance approval as the core metric.[^revopscoop] 

**What good looks like**

- Requests arrive through one route, a case on the opportunity rather than direct messages, with a logged start and decision time.[^gitdd]
- A written service level exists, with quarter-end priority rules.[^gitdd]
- The desk is measured on speed and accuracy together.[^gitkpi][^operator]
- Reviewers apply one written standard, so the answer doesn't depend on who picks up the request.[^unsourced]
- **By company type:** small teams start with a channel and a policy and a fraction of one person;[^operator][^revopscoop] large companies run a dedicated team with a case queue;[^gitdd][^gitjobs] usage-priced AI companies staff desks for commit and ramp structures.[^anthropic]

**Common issues, root causes and fixes**

- **First-free-reviewer answers differ:** no written standard. Fix: one matrix and standard, and a log of decisions. See [Unclear discount authority](../failure-modes/unclear-discount-authority.md).[^unsourced]
- **Quarter-end queue:** everything arrives at once. Fix: priority rules for current-quarter deals,[^gitdd] and don't leave one person to carry the peak.[^revopscoop]
- **No timestamps:** requests in chat only. Fix: a case or quote approval step that logs start and end.[^unsourced]
- **Fast but wrong:** speed was measured alone. Fix: track downstream rejections too.[^gitkpi]

**Metrics teams usually watch**

- [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md), with approval accuracy alongside.
- Request volume by type and segment.[^unsourced]

### Deal structure

| Element | Common options | What to decide |
|---|---|---|
| Payment terms | net 30, 60, 90 at one operator's company[^operator] | The standard term; price longer terms, e.g. −2.5% per 15 extra days at one company[^phrules] |
| Billing frequency | annual upfront, quarterly, monthly at one operator's company[^operator] | Whether discount requires upfront payment[^phrules] |
| Term length | one-year or multi-year | Multi-year credit for the full term only if paid upfront, at one company;[^phcontracts] a large public company sells mainly multi-year, mostly paid annually in advance[^okta] |
| Ramps | step-ups by year | 12-month periods as standard; other ramps need approval at one company[^gitdd] |
| Auto-renewal and uplift | renewal with a percentage increase, at one operator's company[^operator] | Whether waiving the uplift needs approval like a discount[^unsourced] |
| Prepaid credits | credits per year × list price × (1 − discount), at one operator's company[^operator] | Whether unused credits expire or roll over; write it on the order form[^snowflake][^bain] |
| Dollar commitments | yearly amount drawn down across products, at one operator's company[^operator] | Which products draw down, and at which rate card[^unsourced] |
| Overage | price above commitment | One operator priced overage 40–50% above the committed price[^operator] |

**Usage commitments.** In consumption businesses, customers commit to an amount, revenue is recognised as they consume, and they can use more than committed.[^snowflake] Paying sellers on bookings can lead them to oversell a commitment ahead of use.[^poyarusage] Committed revenue (minimums and prepaid credits) and variable consumption (overage) should be tracked apart.[^revengine]

**Rollover is where sources disagree.** Snowflake lets unused capacity roll over, generally when more is bought at renewal;[^snowflake] about four in five vendors adding AI pricing choose capacity models with no rollover or refund.[^bain] Rollover terms also interact with pay: early at Snowflake, customers could roll unused consumption over by renewing for a dollar, which made renewal quotas unreachable after big lands; one rep quit and the renewal number was dropped.[^degnan]

Public examples: Snowflake gets about 97% of revenue from capacity customers, whose consumption often exceeds the commitment, so they amend or renew early;[^snowflake] Datadog and Confluent bill commitments in advance and usage beyond them in arrears or as drawdown;[^datadog25][^cflt] Salesforce lets spend move between licences and Flex Credits;[^sfflex] cloud-marketplace private offers support instalments and renewal uplifts and can draw down a customer's cloud commitment.[^awspo][^macc]

**What good looks like**

- Each element above has a written default and an approval rule for anything else.[^operator][^gitdd]
- Discount depends on payment timing and term, as a published rule.[^phrules]
- Ramp, uplift and renewal terms are structured fields that reach billing.[^unsourced]
- Commitments are sized against expected usage, and the overage premium is set by rule.[^poyarusage][^operator]
- Rollover or expiry of unused commitment is written on the order form.[^snowflake][^bain]
- **By company type:** seat subscriptions centre on term, uplift and billing frequency;[^commonpaper] usage-based and data products on credits, commitments and overage;[^operator] enterprise on multi-year and ramps.[^okta][^gitdd]

**Common issues, root causes and fixes**

- **Uplifts waived quietly:** no approval needed to drop the uplift at renewal. Fix: treat removing an uplift as a discount.[^unsourced]
- **Long payment terms given free:** payment terms aren't priced. Fix: price them in the ladder.[^phrules]
- **Commitments far above use:** bookings-based pay. Fix: size commitments to usage and pay partly on consumption.[^poyarusage]
- **Buyers want usage pricing but fear the bill:** most CIOs in one survey prefer usage pricing for AI apps and worry about outcome pricing's unpredictable cost;[^a16zcio] one AI lab found customers confused by token pricing.[^stripe] Fix: a commitment with visible usage, and an agreed rule for overage.[^unsourced]
- **Ramp and multi-year terms that billing can't read:** terms in free text. Fix: structured fields. See [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).[^evolv]

**Metrics teams usually watch**

- [Non-standard deal share](../metrics/non-standard-deal-share.md), by structure type.
- Commitment utilisation: consumption ÷ committed amount, for usage deals.[^revengine]

### Custom product requests and engineering feasibility

Some deals ask for something the price book doesn't contain. At one software company, that meant custom scope, configuration, delivery schedule or delivery method. Those requests went to a separate custom-product desk; engineering reviewed feasibility; and a deal moved forward only once every desk it went to had approved it.[^operator] For technical products, the buyer's technical people confirming fit and feasibility is a separate check, a technical win.[^gitwin]

**Roadmap promises.** One public company requires several stakeholders, including executives, to approve any deal that depends on a future product or feature release, before legal drafts contract language.[^gitdd] Revenue recognition starts from the promises in the contract and the price allocated to each, so ask your accountants how a roadmap promise affects it.[^deloitte] Another public company reported a material weakness from recognising revenue without considering extra-contractual terms, and fixed it with a deal desk policy and contract attestations.[^evolv]

**Services in the deal.** a16z argues complex AI products should accept lower early gross margin and staff forward-deployed engineers, possibly selling services at cost (a VC's thesis).[^a16zsvc] YC's Pete Koomen calls treating implementation as the customer's job the biggest mistake.[^koomen]

**What good looks like**

- Custom requests have their own intake, with engineering or delivery as a named approver.[^operator]
- No deal moves forward until every desk it was sent to has approved it.[^operator]
- Roadmap-dependent deals have executive approval before contract language is drafted.[^gitdd]
- Finance sees every custom or roadmap term before signature.[^evolv]
- Services needed to deliver a custom or complex deal are scoped, priced and approved with it, even when sold at cost.[^a16zsvc][^koomen]
- **By company type:** see [What good looks like by segment](#what-good-looks-like-by-segment).

**Common issues, root causes and fixes**

- **Custom deals signed before engineering looks:** no feasibility gate. Fix: a custom-product desk and an all-desks-approve rule. See [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md).[^operator]
- **Features promised in emails:** no approval path for roadmap terms. Fix: executive approval and finance visibility. See [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).[^gitdd][^evolv]
- **Feasibility review too slow:** reps route around it. Fix: a service level for the custom desk, set in the [intake form and SLA](../templates/deal-desk-intake-form.md).[^unsourced]

**Metrics teams usually watch**

- [Non-standard deal share](../metrics/non-standard-deal-share.md), custom and roadmap types, with approval completeness.
- Custom-desk turnaround, measured like [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md).

## Metrics

- [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md): whether the desk is fast enough that reps don't route around it, with accuracy alongside.
- [Average discount by band](../metrics/average-discount-by-band.md): whether discounting follows the matrix and resists quarter-end pressure.
- [Non-standard deal share](../metrics/non-standard-deal-share.md): how often deals leave the standard, of what type, and whether every required approval came first.
- [Close-date push rate](../metrics/close-date-push-rate.md): deals pulled into or pushed out of a quarter often carry discount changes.
- [Quota attainment](../metrics/quota-attainment.md): read with discount data, it shows whether attainment was bought with price.

## Failure modes

- [Unclear discount authority](../failure-modes/unclear-discount-authority.md): nobody can say who approves what, so discounts drift.
- [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md): terms finance never sees, which can affect revenue recognition.
- [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md): custom or roadmap commitments signed before anyone checks delivery.
- [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md): the plan rewards quarter-end timing and discounting.
- [Partner registration rules not enforced](../failure-modes/partner-registration-rules-not-enforced.md): partner credit without a valid registration.

## Auditor questions

- **DDK-Q01** Who can approve a discount, up to what level, and where is that written?
  - Listen for: [Unclear discount authority](../failure-modes/unclear-discount-authority.md)
  - Follow-up: if "it depends who you ask", ask for three recent approved deals and who approved them.
- **DDK-Q02** Does the average discount change in the last weeks of the quarter, and how would you know?
  - Ask if: [Enterprise](../segments/enterprise.md), [Mid-market](../segments/mid-market.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Compensation plan that pays for the wrong behaviour](../failure-modes/comp-pays-wrong-behaviour.md), [Unclear discount authority](../failure-modes/unclear-discount-authority.md)
- **DDK-Q03** What makes a deal non-standard, and who signed off the standard?
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [Unclear discount authority](../failure-modes/unclear-discount-authority.md)
- **DDK-Q04** Can a rep add or change terms on the order form or in an email without approval? Where would finance see them?
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md)
  - Follow-up: sample signed contracts against CRM and billing records.
- **DDK-Q05** Who staffs the deal desk, how do requests reach it, and what is its service level?
  - Skip if: [Early-stage](../segments/early-stage.md), [Transactional](../segments/transactional.md)
  - Listen for: [Unclear discount authority](../failure-modes/unclear-discount-authority.md)
- **DDK-Q06** How is the deal desk measured, and how many of its approvals are later rejected by finance or order management?
  - Skip if: DDK-Q05 found no deal desk.
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md)
- **DDK-Q07** What are the standard payment terms, billing frequency, term length, ramp and renewal uplift, and who approves anything else?
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [Unclear discount authority](../failure-modes/unclear-discount-authority.md)
- **DDK-Q08** How are prepaid credits, dollar commitments and overage priced, and who approves the discount on each?
  - Ask if: [Usage-based](../segments/usage-based.md), [Hybrid pricing](../segments/hybrid-pricing.md), [Data product](../segments/data-product.md), [API product](../segments/api-product.md)
  - Listen for: [Unclear discount authority](../failure-modes/unclear-discount-authority.md), [Usage forecast treated as bookings](../failure-modes/usage-forecast-as-bookings.md)
- **DDK-Q09** What happens when a buyer asks for something not in the price book? Who checks it can be built and delivered?
  - Ask if: [Data product](../segments/data-product.md), [API product](../segments/api-product.md), [Software platform](../segments/software-platform.md), [Services-heavy](../segments/services-heavy.md), [Professional services](../segments/professional-services.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md)
- **DDK-Q10** Has a deal ever been signed on a promise of a future feature? Who approved it, and did finance know?
  - Ask if: [Software platform](../segments/software-platform.md), [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Custom deal sold without a feasibility check](../failure-modes/custom-deal-without-feasibility-check.md), [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md)
- **DDK-Q11** How are partner and marketplace discounts approved, and can you see total margin on a partner deal?
  - Ask if: [Partner channel](../segments/partner-channel.md), [Marketplace](../segments/marketplace.md)
  - Listen for: [Unclear discount authority](../failure-modes/unclear-discount-authority.md)
- **DDK-Q12** At booking, who checks that a partner's registration was approved, still active and first for that account before credit or a partner discount is given?
  - Listen for: [Partner registration rules not enforced](../failure-modes/partner-registration-rules-not-enforced.md)

## Maturity rubric

- **0 — None:** no written discount policy; prices and terms are set deal by deal; nobody can list last quarter's exceptions.[^unsourced]
- **1 — Informal:** an approval chain exists by habit, and approvals happen in chat with no record on the quote.[^operator]
- **2 — Written:** a written matrix and standard exist; requests go through one channel; turnaround is roughly known.[^operator][^unsourced]
- **3 — Enforced:** the quoting tool enforces bands and re-approval on edits; requests are timestamped; custom and roadmap requests have their own approvers; finance sees all non-standard terms before signature.[^gitorder][^gitdd][^evolv]
- **4 — Managed:** service level and accuracy are reported;[^gitkpi] discount by band and week of quarter, and non-standard share by type, are reviewed quarterly and used to change the standard, the bands and the compensation plan.[^larkinwp][^unsourced]

## Handoffs

Handoff service-level rules in general live on [Handoffs](../connective/handoffs.md).

- **DDK-H01** Sales → deal desk.
  - Trigger: a quote exceeds the rep's band, or contains any non-standard term.[^gitorder][^operator]
  - Owner: the rep submits; the deal desk owns the decision.[^gitdd]
  - Data that must travel: opportunity and quote, discount requested and previous discount, reason and give-get, terms requested, segment, close date.[^gitorder]
  - Service level: same business day, or 6 business hours at one company.[^operator][^gitdd]
  - Failure signal: approvals given in chat with no record; quotes sent before approval.[^gitdd][^gitorder]
- **DDK-H02** Deal desk → custom-product desk and engineering.
  - Trigger: a request for a product, data scope, delivery method or feature not in the price book.[^operator]
  - Owner: the custom-product desk; engineering decides feasibility.[^operator]
  - Data that must travel: what the customer asked for, volumes, delivery dates, the commercial terms proposed.[^unsourced]
  - Service level: none found in a source; set one in the [intake form and SLA](../templates/deal-desk-intake-form.md).[^unsourced]
  - Failure signal: custom deals signed without a dated feasibility approval.[^unsourced]
- **DDK-H03** Deal desk → [CPQ and quoting](cpq-quoting.md).
  - Trigger: approval granted or a counter-proposal agreed.[^unsourced]
  - Owner: the rep updates the quote; the quoting tool records the approval.[^gitorder]
  - Data that must travel: approved discount, terms and approver, tied to the quote version.[^gitorder]
  - Service level: before the quote is sent.[^gitorder]
  - Failure signal: quote edited after approval without re-approval.[^gitorder]
- **DDK-H04** Deal desk → [Procurement and security review](procurement-security-review.md) and legal.
  - Trigger: an enterprise deal above the redline floor asks for contract or data-processing changes.[^operator][^phrules]
  - Owner: legal for redlines; the deal desk for the commercial impact.[^unsourced]
  - Data that must travel: deal size, the terms requested, what the deal desk already approved.[^unsourced]
  - Service level: none found in a source.[^unsourced]
  - Failure signal: legal agrees commercial changes the deal desk never saw.[^unsourced]
- **DDK-H05** Deal desk → [Closed-won handoff](closed-won-handoff.md), finance and billing.
  - Trigger: the deal closes won.[^unsourced]
  - Owner: the deal desk confirms that the signed contract matches the approved terms; order management approves or rejects closing opportunities at one company.[^evolv][^gitdd]
  - Data that must travel: every non-standard term (payment, billing, ramp, uplift, credits, commitment, overage price, custom delivery, roadmap promises) in structured fields.[^evolv][^operator]
  - Service level: before booking; financially significant terms reach finance before signature.[^evolv] One company's order management decides within 12 business hours.[^gitdd]
  - Failure signal: billing disputes or revenue adjustments from terms found after signature.[^evolv][^mgi]

## Evidence gaps

- No independent benchmark for discount levels, approval bands or non-standard deal share in B2B software. The approval examples are one vendor from 2013, one vendor's training example and one operator;[^larkinwp][^sfappr][^operator] practitioners give rules but no levels.[^saastrdisc]
- Service levels and accuracy come from one public company's handbook, with KPI data from fiscal 2023.[^gitkpi] Quarter-end discounting evidence is one vendor's data from over a decade ago.[^larkinwp]
- When to create a desk has a practitioner's triggers and a few team sizes, but no revenue threshold.[^revopscoop][^workato] AI labs have job postings for deal desks but nothing public on their matrices or service levels.[^anthropic][^openai]
- Overage premiums and dollar-commitment rules rest on operator experience only.[^operator] Rollover has two sources that disagree, and none counts how common each is.[^snowflake][^bain]
- The revenue-recognition effect of roadmap promises needs an accounting source beyond the five-step summary.[^deloitte] Contract-term figures come from a vendor whose users skew to small technology companies.[^commonpaper]
- Partner and marketplace practice is sourced only to platform docs;[^awspo][^macc] services-heavy and professional-services practice has no source and was cut.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitdd]: GitLab Handbook, "Deal desk", modified 2026-10-12.
[^gitorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^gitkpi]: GitLab Handbook, "Deal desk and order management KPI results", modified 2024-08-16 (fiscal 2023 data).
[^gitneg]: GitLab Handbook, "Sales guide to collaborating with legal", modified 2026-11-19.
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^gitjobs]: GitLab Handbook, "Sales job families", read 2026-12.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^phcontracts]: PostHog Handbook, "Managing contracts", undated.
[^phsales]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^larkinwp]: Larkin, "The cost of high-powered incentives" (working paper), Harvard Business School, 2013-02-20.
[^larkin]: Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 (abstract).
[^baker]: Baker, Marn and Zawada, "The payoff from investing in pricing capabilities", IndustryWeek, 2010 (consultants' analysis).
[^sfappr]: Salesforce Trailhead, "Configure sales approval steps", undated (vendor example).
[^commonpaper]: Common Paper, contract benchmark, second edition, 2024 (vendor).
[^poyarusage]: Poyar, "How to overcome the challenges of switching to usage-based pricing", TechCrunch, 2021-02-23.
[^saastrdisc]: Lemkin, "The confounding logic of discounting", SaaStr (practitioner; estimates are the author's).
[^saastrsponsor]: Lemkin, "Don't overdiscount when things get harder", SaaStr (one company's sponsor test, not software).
[^abel]: Jen Abel on Lenny's Podcast, "The ultimate guide to founder-led sales", 2024-11-24 (practitioner).
[^abel25]: Jen Abel on Lenny's Podcast, "$1M to $10M: the enterprise sales playbook", 2025-11-09 (practitioner).
[^ramanujam]: Madhavan Ramanujam on Lenny's Podcast, "Pricing your AI product", 2025-07-27 (consultant).
[^revopscoop]: RevOps Co-op, "Building a deal desk function in B2B", 2025-05-13 (practitioner).
[^anthropic]: Anthropic careers, GTM operations job postings, read 2026 (company).
[^openai]: OpenAI careers, GTM operations job postings, read 2026 (company).
[^workato]: RevOps FM ep. 36, Workato's RevOps leader on scaling from $100M to $1B ARR, 2024 (self-reported).
[^degnan]: First Round, Chris Degnan on scaling Snowflake's sales, 2026-02-26 (practitioner).
[^stripe]: Stripe Sessions 2025, "All systems grow" (Anthropic's head of revenue), 2025.
[^worldcc]: World Commerce & Contracting, "Most negotiated terms", 2024.
[^worldcc25]: World Commerce & Contracting, contract management summary, 2025-08.
[^mgi]: MGI Research, revenue leakage research note, 2025-12-19.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed 2026-03.
[^okta]: Okta, 10-K for fiscal 2026, filed 2026-03.
[^deloitte]: Deloitte, "Revenue recognition: the five steps" (ASC 606 summary), 2025-11-24.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^revengine]: Ignacio, "Forecasting in a usage based world", RevOps Impact, 2026-01-31.
[^twilio]: Twilio, S-1, October 2016.
[^sfflex]: Salesforce, "Agentforce flexible pricing (Flex Credits)", announcement, 2025-05-15.
[^servicenow]: ServiceNow, 10-K for fiscal 2025, filed 2026-01.
[^datadog25]: Datadog, 10-K for the year ended 2025-12-31.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^clay]: Clay, pricing memo (published), 2026-03-11.
[^bain]: Bain & Company, "AI pricing: a reality check on effort, usage and outcomes", 2026-08-10.
[^a16zcio]: Andreessen Horowitz, "How 100 enterprise CIOs are building and buying gen AI in 2025", 2025-06-10.
[^a16zsvc]: Andreessen Horowitz, "Trading margin for moat: why the forward deployed engineer is the hottest job in startups", 2025-06-04.
[^koomen]: Koomen, "Enterprise sales for founders", YC Library, 2024-07-08.
[^awspo]: AWS, "Preparing a private offer for your AWS Marketplace product", undated.
[^macc]: Microsoft Learn, "Azure consumption commitment benefit", 2025-10-24.
