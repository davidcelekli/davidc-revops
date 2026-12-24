---
type: Funnel Area
title: "Procurement, security and compliance review"
description: "Getting through the buyer's vendor, legal, security and privacy review."
status: stable
tags: [funnel-area, procurement, security, legal]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: gitlab-assure, resource: /sources/gitlab-customer-assurance.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitproc, resource: /sources/gitlab-procurement.md }
  - { id: gitassure, resource: /sources/gitlab-customer-assurance.md }
  - { id: gitneg, resource: /sources/gitlab-customer-negotiations.md }
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: gitkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: gitwin, resource: /sources/gitlab-technical-win.md }
  - { id: phrules, resource: /sources/posthog-contract-rules.md }
  - { id: phsales, resource: /sources/posthog-sales-handbook.md }
  - { id: cpaper, resource: /sources/common-paper-benchmark.md }
  - { id: wccterms, resource: /sources/worldcc-negotiated-terms-2024.md }
  - { id: wccmgmt, resource: /sources/worldcc-contract-mgmt-2025.md }
  - { id: gdpr, resource: /sources/gdpr-art-28.md }
  - { id: sig, resource: /sources/sig-2025.md }
  - { id: caiq, resource: /sources/csa-caiq.md }
  - { id: sfcat, resource: /sources/salesloft-forecast-categories.md }
  - { id: pocus, resource: /sources/pocus-poyar-pls-2023.md }
  - { id: atlassian, resource: /sources/atlassian-f1-2015.md }
  - { id: slack, resource: /sources/slack-s1-2019.md }
  - { id: evolv, resource: /sources/evolv-10k-fy2025.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: jolt, resource: /sources/hbr-dixon-mckenna-indecision-2022.md }
  - { id: sfappr, resource: /sources/salesforce-advanced-approvals.md }
  - { id: snowflake, resource: /sources/snowflake-10k-fy2026.md }
  - { id: larkin, resource: /sources/larkin-hbs-wp-2013.md }
  - { id: a16zcio, resource: /sources/a16z-enterprise-ai-cio-2025.md }
  - { id: aicaiq, resource: /sources/csa-ai-caiq.md }
  - { id: codex, resource: /sources/stanford-codex-ai-vendor-contracts-2025.md }
  - { id: awspo, resource: /sources/aws-marketplace-private-offers-docs.md }
  - { id: macc, resource: /sources/microsoft-macc-marketplace.md }
  - { id: tackle, resource: /sources/tackle-state-cloud-gtm-2025.md }
  - { id: anthropic, resource: /sources/anthropic-series-g-2026.md }
  - { id: cflt, resource: /sources/cflt-10k-2025.md }
  - { id: elastic, resource: /sources/elastic-10k-fy2026.md }
  - { id: datadog25, resource: /sources/datadog-10k-2025.md }
  - { id: forr24, resource: /sources/forrester-state-business-buying-2024.md }
  - { id: forr26, resource: /sources/forrester-state-business-buying-2026.md }
  - { id: csavanta, resource: /sources/csa-vanta-security-questionnaires-2025.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
x-revops-relations:
  - { rel: part_of, to: /stages/sales-deal-execution.md }
  - { rel: owned_by, to: /roles/deal-desk.md, note: "routes redlines and tracks review status; legal, security and privacy teams own the content of the review" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "close-plan and review-status fields and stage rules" }
  - { rel: hands_off_to, to: /areas/closed-won-handoff.md, note: "signed contract, DPA, special terms and security commitments travel to the handoff" }
  - { rel: runs_on, to: /connective/data-model.md }
  - { rel: governed_by, to: /connective/handoffs.md }
  - { rel: runs_on, to: /connective/systems.md }
  - { rel: governed_by, to: /connective/pipeline-management.md, note: "close plans and late-stage fields" }
---

# Procurement, security and compliance review

## Summary

This area covers the seller's side of everything between "the buyer wants to buy" and a signed contract: the buyer's purchasing steps, security review, contract paper, data-processing agreements (DPAs) and redlines. It belongs to the [sales and deal execution](../stages/sales-deal-execution.md) stage.

What good looks like:

- **The buyer's process is planned, not discovered.** Buying groups are large: about 13 people on average in one analyst survey, and procurement is a decision-maker 53% of the time (blog summaries of Forrester surveys).[^forr24][^forr26] Every enterprise deal has a dated close plan with procurement, security, legal, vendor onboarding and signature steps, and no deal enters commit without one.[^sfcat][^gitstages]
- **Security review is asked about at qualification.** A trust centre with the SOC 2 report and a penetration-test summary goes out before the buyer's own questionnaire.[^phsales][^gitassure][^operator] At one public company's buying process, security, compliance and privacy reviews take 4–14 days each, and start only once the supplier's questionnaire is complete.[^gitproc]
- **Paper is fixed by segment, with written redline floors.** Published examples: no changes to standard terms below $20,000 a year at one product-led company and below $25,000 at a public one.[^phrules][^gitstages] In the operator's practice, mid-market deals could not redline at all.[^operator]
- **A standard DPA** covers what GDPR Article 28 requires, with a published sub-processor list.[^gdpr][^gitneg]
- **Deviations are approved before the contract goes out,** through the deal desk, and reach finance before signature.[^gitorder][^evolv] In the operator's practice the deal desk usually answered redlines the same business day.[^operator]

Top failure modes: [security review found late](../failure-modes/security-review-found-late.md), [redlines on every deal](../failure-modes/redlines-on-every-deal.md), [side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [stale pipeline left open](../failure-modes/stale-pipeline.md) and [booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md).

Owners: the [deal desk](../roles/deal-desk.md) routes redlines and tracks review status, and [sales operations](../roles/sales-operations.md) owns the close-plan fields and stage rules.

## Scope

The seller's side of the buyer's purchasing steps and buying group, security review, contract paper, DPAs, redlines and the legal playbook, legal readiness of new products, and cloud-marketplace buying. Discount and non-standard deal approval belong to the [deal desk](deal-desk.md); the quote and order form to [CPQ and quoting](cpq-quoting.md); what happens after signature to the [closed-won handoff](closed-won-handoff.md); close-date rules to [pipeline management](../connective/pipeline-management.md).

## Operator view

From the maintainer's interviews, generalised:

- **Four streams in enterprise deals:** legal redlines; finance requests such as vendor onboarding; the buyer's security review; and a data-processing agreement.[^operator]
- **Security questionnaires varied.** Sometimes it was a standard questionnaire, sometimes the customer's own form, often a spreadsheet or a vendor-risk portal. The company kept a public trust page, a trust centre and a SOC 2 report to answer them.[^operator]
- **Mid-market paper was fixed:** click-through terms, an order form and a master agreement, with a standard DPA on request. Mid-market deals could not redline. Reps could add special or extra terms only by typing them on the order form.[^operator]
- **Only enterprise deals could redline,** and only above a higher deal-size floor.[^operator]
- **Redlines went through the deal desk.** The deal desk was a team chat channel staffed by sales managers and RevOps. For enterprise it reviewed redlines as well as discounts, custom terms and deal parameters. It was measured on the speed and accuracy of its reviews, and usually answered the same business day. Playbook fallbacks were decided there; only what fell outside them went to legal.[^operator]
- **Close dates came from the buyer's plan.** The close plan named each review, its owner on both sides and its date; the close date was the last step of the buyer's plan, not the rep's hope.[^operator]
- **Custom products touched data terms.** A custom slice of data, a custom bundle of fields or a custom delivery method could change what personal data was processed, so it could need DPA changes, not only price changes.[^operator]

### Anonymised interview cases

These are firsthand operator accounts. The checks are suggested audit procedures.

#### Standard evidence and escalation before deal close

**Situation.** A developer-led vendor faced late enterprise deal delays from repeated security requests, bespoke terms and bespoke technical requirements.[^operator]

**Operating change.** Deployment staff could share approved material. Legal owned redlines and Engineering owned technical questions. RevOps consolidated templates and tracked audit readiness. Standardizing technically supported options and setting a commercial threshold for resource-intensive reviews were planned changes.[^operator]

**Check to apply.** Classify standard and nonstandard requests at intake. Track elapsed time by blocker and confirm approvals and evidence before close. Test any future threshold against gross opportunity, delivery capacity and the cost of the review before treating it as policy.

## What good looks like by segment

Only segments where practice really differs.

| Segment | What changes | What good looks like | Warning sign |
|---|---|---|---|
| [SMB](../segments/smb.md), [transactional](../segments/transactional.md) | Little or no procurement; some companies sold on click-through with no sales team.[^atlassian] | Click-through or order form on published terms; no redlines.[^atlassian][^phrules] | Legal time spent on small deals.[^unsourced] |
| [Mid-market](../segments/mid-market.md) | DPA requests on standard paper; lighter security questions.[^operator] | Standard master agreement, DPA on request, no redlines.[^operator] | Reps typing new terms into order forms without review.[^operator] |
| [Enterprise](../segments/enterprise.md), [complex deal](../segments/complex-deal.md) | Full buying group; possible bidding.[^gitproc][^operator][^forr26] AI buying now runs like traditional software buying, with security and cost weighted more.[^a16zcio] | Close plan with each review, owner and date agreed with the buyer; redlines only above a floor.[^sfcat][^gitstages][^gitneg] | No decision: the buyer never finishes its own process.[^jolt][^forr24] |
| [Product-led](../segments/plg.md) | Self-serve buyers click through; larger accounts bring procurement and legal later.[^pocus] | Admin and security needs such as single sign-on handled in the product.[^slack] | A growing account stalls when procurement asks for paper nobody owns.[^pocus] |
| [Sensitive data](../segments/sensitive-data.md), [API product](../segments/api-product.md) | Security review, DPA and sometimes health-data terms on nearly every deal.[^phsales] | Asked at qualification; trust pack and DPA self-serve.[^phsales][^gitassure] | Review found after price is agreed.[^unsourced] |
| [Data product](../segments/data-product.md) | Questions on data origin, licence scope and personal data.[^unsourced] | Permitted-use terms, DPA and sub-processor list ready.[^gdpr] | Custom data slices sold on terms that don't cover them.[^unsourced] |
| [Partner and channel](../segments/partner-channel.md) | Marketplace private offers carry the seller's own licence (up to five documents on AWS).[^awspo] | Private offers follow the same approval matrix.[^unsourced] | Private offers made outside the deal desk.[^unsourced] |

### Public comparison: GitLab’s customer assurance intake

GitLab’s customer assurance process steers sellers toward self-service evidence in its trust center before engaging specialists.[^gitlab-assure]

**Check to apply.** Track time to fulfill standard evidence requests separately from legal changes and technical validation. Compare like review types and route exceptions to an authorized role.

## Practices

### Planning the buyer's purchasing process into the close plan

About 13 people are involved in a typical B2B purchase, most purchases span two or more departments, and procurement is a decision-maker 53% of the time; groups for purchases with generative AI features average 14 against 7 without (public summaries of paywalled Forrester surveys).[^forr24][^forr26] Self-serve usage can start the relationship, but larger teams usually need a person to take the deal through procurement, legal and buy-in.[^pocus]

What the seller meets, in rough order:[^gitproc][^operator] purchase request and budget approval (rep supplies quote and business case); a bid above a threshold (rep and pre-sales); security, compliance and privacy review (security team: answers, reports, DPA); legal review (legal via the deal desk); vendor onboarding (finance or RevOps: tax, banking, insurance, supplier portal); signature and purchase order (rep, then billing).

One public company's own buying page: purchase request five days to over three weeks; legal 3–21 days; negotiation about 12 days; security, compliance and privacy 4–14 days each; bids above $250,000 with typically five or more bidders; no payment until the supplier gives banking and tax details.[^gitproc] One consultant, from her client work, says procurement can add three to four months and advises knowing who signs before entering it.[^abel]

**The close plan (or mutual action plan)** is a dated list of steps to signature, agreed with the buyer; the close date is its last step.[^operator] One vendor says a deal shouldn't be in commit until the buyer understands the purchase process and a mutual action plan is under way;[^sfcat] one public company requires a written close plan at its proposal stage.[^gitstages]

**What good looks like**

- Every enterprise opportunity past discovery has a dated close plan with procurement, security, legal, onboarding and signature steps; no commit without it.[^gitstages][^sfcat]
- Qualification records whether a security review, custom DPA or master agreement is expected.[^phsales]
- **By company type:** SMB and product-led deals need no close plan;[^atlassian][^pocus] AI sellers should expect a full software procurement.[^a16zcio]

**Common issues, root causes and fixes**

- **Steps found late:** the rep plans only to the business buyer's yes. Fix: ask in discovery how the buyer buys a contract this size and build the plan with the buyer.[^operator][^sfcat] See [security review found late](../failure-modes/security-review-found-late.md).
- **Seller-set close dates:** dates reflect quota. Fix: the close date is the plan's last step.[^operator] See [stale pipeline left open](../failure-modes/stale-pipeline.md).
- **No decision:** 91% of purchases stall at some point, the buyer's own process being the third most common reason;[^forr24] 40–60% of deals are lost to indecision in one practitioner study.[^jolt] Fix: a plan the buyer helped write, reviewed weekly.
- **Bid thresholds and first invoice:** the deal crosses the buyer's bid threshold, or onboarding waits until after signature. Fix: ask the threshold early; send the onboarding pack with the contract.[^gitproc]

**Metrics teams usually watch**

- [Close-date push rate](../metrics/close-date-push-rate.md) by push reason; [commit slip rate](../metrics/commit-slip-rate.md) with and without a close plan; [sales cycle length](../metrics/sales-cycle-length.md) with procurement time shown.

Find out who signs, and up to what amount, with the [signing authority checklist](../templates/buyer-signing-authority-checklist.md).

### Security review: questionnaires, reports and trust centres

In the operator's experience a review took one of three forms:[^operator]

- **A standard questionnaire:** SIG Lite (128 questions), SIG Core (627) or the full SIG (1,936) from Shared Assessments;[^sig] CAIQ v4 (261) or CAIQ-Lite (124) from the Cloud Security Alliance;[^caiq] AI-CAIQ (v1.1.0, October 2025) adds AI-specific questions.[^aicaiq]
- **The customer's own questionnaire,** often a spreadsheet or a vendor-risk portal.[^operator]
- **Reports instead of answers:** a SOC 2 report (an independent auditor's report on security controls) and an ISO 27001 certificate; one buyer says uploading both speeds approval.[^gitproc]

**Trust centre.** A public trust page plus documents such as the SOC 2 Type 2 report and a penetration-test summary; one public company points its sellers to this self-service material before they ask the security team.[^gitassure] A vendor article argues the same shift, claiming a questionnaire takes 5–15 hours (no source given) and citing a report that only 34% of third-party-risk professionals believe questionnaire answers.[^csavanta]

**Who answers:** the rep owns the request and date, the security team the answers, legal or privacy the DPA (the page's suggestion).[^unsourced] To shorten reviews: ask at qualification,[^phsales] send the trust centre first,[^gitassure] treat security as part of the technical win,[^gitwin] and log the request date, because one buyer starts reviewing only once the questionnaire is complete, which often takes the supplier one to two weeks.[^gitproc]

**What good looks like**

- A trust page and trust centre with the SOC 2 report and penetration-test summary.[^gitassure][^operator]
- Current SIG or CAIQ answers, plus AI-CAIQ for AI products.[^sig][^caiq][^aicaiq]
- Every review logged with request, completion and approval dates; the security team learns of it from qualification data.[^phsales]
- **By company type:** enterprise, sensitive-data and API sellers need the full set; in the operator's mid-market experience the trust centre answered most questions.[^operator]

**Common issues, root causes and fixes**

- **Review found after price is agreed:** no qualification question. Fix: ask at qualification and add it to the close plan.[^phsales] See [security review found late](../failure-modes/security-review-found-late.md).
- **Answers written from scratch:** no library; every buyer gets the full treatment. Fix: trust-centre documents first, reuse past answers.[^gitassure][^csavanta]
- **Answers that promise too much:** reps edit answers. Fix: only the security team approves them; commitments go into the contract record.[^unsourced]

**Metrics teams usually watch**

- [Security review cycle time](../metrics/security-review-cycle-time.md) (seller and buyer time apart, late-find rate); [close-date push rate](../metrics/close-date-push-rate.md) for deals with a review.

### Contract paper by segment

The documents the buyer signs:[^operator][^atlassian] **click-through terms** (some companies sold this way with no sales team[^atlassian]); an **order form** listing products, prices, term and billing under the standard terms;[^operator] a **master agreement** signed once, with later purchases as order forms under it;[^operator] or **the customer's own paper**, reviewed clause by clause.[^phrules][^gitstages]

**Who can add terms.** At one company the maintainer worked at, mid-market reps could only add special terms by typing them on the order form; only enterprise deals above a size floor could redline.[^operator] Free-text terms need approval before the quote goes out, like any non-standard element.[^gitorder]

**Size floors in public handbooks:** one product-led, usage-priced company considers redlines only above $20,000 a year and the customer's paper above about $200,000;[^phrules] a public sales-led company makes no changes below $25,000 and considers customer paper above $100,000;[^gitstages] the same company's legal guidance expects minimal changes at about $30,000.[^gitneg]

**Standard terms in practice.** In one vendor's benchmark of signed agreements, mostly smaller technology companies on standard templates: 62% net-30 payment, 70% annual term, 90% auto-renewal, 29% an automatic increase (most often 5–8%).[^cpaper]

**What good looks like**

- Fixed paper per segment; a written redline floor and a higher one for customer paper.[^atlassian][^operator][^phrules][^gitstages]
- Free-text terms on order forms limited and always reviewed.[^gitorder][^operator]
- **By company type:** usage-based sellers put commitment, overage and drawdown terms on the order form template;[^snowflake] marketplace sellers attach their own licence to private offers.[^awspo]

**Common issues, root causes and fixes**

- **Every buyer can redline:** no floor. Fix: publish floors, enforce at the deal desk.[^phrules][^gitstages] See [redlines on every deal](../failure-modes/redlines-on-every-deal.md).
- **Hidden side terms:** terms typed into order forms or emails. Fix: free text goes to review; financially significant terms reach finance before signature.[^evolv][^gitorder] See [side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).
- **Terms finance never saw:** one public company reported a material weakness partly because off-contract terms weren't considered in revenue recognition; its fix included a deal desk policy and contract attestations.[^evolv]

**Metrics teams usually watch**

- [Contract cycle time](../metrics/contract-cycle-time.md) by paper and size band; [non-standard deal share](../metrics/non-standard-deal-share.md), including free-text order forms.

### Data-processing agreements and sub-processors

When a customer sends personal data for the seller to process, GDPR Article 28 requires a written contract setting out the subject, duration, nature and purpose of processing, data types and categories of people; the processor acts only on documented instructions, needs authorisation for sub-processors, deletes or returns data at the end, and allows audits.[^gdpr] That contract is the DPA. **Sub-processors** are the seller's own suppliers that touch the data, such as hosting; sellers keep a list and a change notice because the customer must authorise them.[^gdpr]

One public company's data-processing terms apply automatically under its subscription agreement;[^gitneg] at one mid-market company a standard DPA was offered on request.[^operator] Health data may need its own agreement, asked about at qualification.[^phsales] AI vendor contracts claim data-use rights beyond the service far more often than the market (figures under redlines below), so privacy teams negotiate that clause in AI deals.[^codex]

**What good looks like**

- A standard DPA referenced by the standard terms, and a published sub-processor list with a notice process.[^gitneg][^gdpr]
- Qualification asks whether a custom DPA or health-data agreement is needed.[^phsales]
- **By company type:** AI sellers state plainly whether customer data trains models.[^codex]

**Common issues, root causes and fixes**

- **DPA negotiated from scratch:** no standard DPA. Fix: publish one.[^gitneg]
- **DPA asked for at signature:** fix: ask at qualification.[^phsales]
- **Custom data products outside the DPA:** fix: the custom-product review checks data terms too.[^operator]

**Metrics teams usually watch**

- [Contract cycle time](../metrics/contract-cycle-time.md) for deals with a custom DPA.

### Redlines and the legal playbook

**Redlines** are the buyer's proposed contract changes. Limitation of liability is the most negotiated term, then price and indemnification; price is the most disputed term later, then scope; only 16% of negotiators in that survey thought they negotiated the right things.[^wccterms]

**A legal playbook** gives, per clause, the standard position, accepted fallbacks and who approves each. Illustrative, not a sourced standard:[^unsourced]

| Clause | Standard | Deal desk fallback | Legal or executive |
|---|---|---|---|
| Limitation of liability | cap tied to fees | higher multiple | uncapped |
| Indemnification | IP only | named extra cases | broad |
| Payment terms | net 30[^gitdd][^cpaper] | net 45 or 60 under the matrix[^gitdd] | longer |
| Auto-renewal and uplift | auto-renew, maybe uplift[^cpaper] | lower uplift | no auto-renewal |
| Data processing | standard DPA[^gitneg] | playbook fallbacks | new terms |

In contract-rating data (Stanford CodeX, March 2025, sample size not stated), AI vendor contracts differ from the market on liability caps (88% against 81%), data use (92% against 63%), IP indemnity (33% offer it) and a commitment to comply with all laws (17% against 36%).[^codex]

**Approval of deviations.** Non-standard terms are approved before the contract goes out; a change re-triggers approval.[^gitorder] Legal review can run in parallel with commercial approval.[^sfappr] Approval bands and service levels live on [deal desk](deal-desk.md) and the [discount approval matrix](../templates/discount-approval-matrix.md).

**Why it matters.** Value lost through weak contract management averages 8.6% (about 3% at best, 15%+ at worst) in one association's work;[^wccmgmt] quote-to-contract leakage is framed as at least 3–5% of revenue.[^mgi]

**What good looks like**

- A written playbook starting with liability, indemnity, payment and renewal.[^wccterms]
- Deviations approved before the contract goes out and recorded on the opportunity.[^gitorder][^evolv]
- The deal desk handles playbook fallbacks; legal handles the rest.[^operator]
- **By company type:** product-led and SMB sellers rarely need it;[^phrules] AI sellers need positions on data use, IP indemnity and liability caps.[^codex]

**Common issues, root causes and fixes**

- **Legal is the bottleneck:** every redline goes to legal. Fix: fallbacks approved at the deal desk.[^operator] See [redlines on every deal](../failure-modes/redlines-on-every-deal.md).
- **Negotiating the wrong things:** fix: focus the playbook on what causes disputes, mainly price and scope.[^wccterms]
- **Quarter-end concessions:** deals timed for commission were discounted 6.2 points more at one on-premise software vendor.[^larkin]

**Metrics teams usually watch**

- [Contract cycle time](../metrics/contract-cycle-time.md); [deal desk turnaround time](../metrics/deal-desk-turnaround-time.md) (one public desk targets six business hours[^gitkpi]); [non-standard deal share](../metrics/non-standard-deal-share.md) by clause.

### New products and legal terms

A new product can need new terms: new data, a new delivery method, usage or credit terms, a service level. One public company requires approval from several stakeholders, including executives, before legal drafts language for a deal that depends on a future product or feature.[^gitdd] A new AI feature can trigger AI-CAIQ questions and an addendum.[^aicaiq][^codex] Before launch, check that terms, DPA, sub-processor list, order form template, security answers and playbook cover the product (the page's suggestion).[^unsourced] Price books and product records are on [CPQ and quoting](cpq-quoting.md).

**What good looks like**

- Legal and privacy sign off before the first quote; future-feature commitments need executive approval.[^gitdd]
- **By company type:** data and API products need this check most.[^operator]

**Common issues, root causes and fixes**

- **Terms don't cover the product:** legal not in the launch plan. Fix: legal on the launch checklist.[^unsourced] See [product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md).
- **Roadmap promises in contracts:** fix: approval before legal drafts them.[^gitdd]

**Metrics teams usually watch**

- [Contract cycle time](../metrics/contract-cycle-time.md) for the first deals on a new product.

### Buying through cloud marketplaces

Buyers with a committed cloud spend can count marketplace purchases toward it: on Azure, 100% of the pre-tax amount of eligible purchases, but only through the Azure portal on a subscription tied to the agreement, not by card.[^macc] AWS private offers become the contract and quote: custom pricing, a custom licence of up to five documents, instalments, net terms, future dates and auto-renewal with uplift; channel partners can make the offer.[^awspo]

Examples: Claude is on all three clouds' AI platforms (Feb 2026);[^anthropic] Confluent customers draw down cloud commitments through marketplaces;[^cflt] Elastic sells on all three;[^elastic] Datadog warns marketplaces could cut direct relationships and margins.[^datadog25] In a vendor survey (sample not stated), 74% of cloud sellers call access to committed spend a significant benefit.[^tackle]

**What good looks like**

- Qualification asks about cloud commitments;[^tackle] private offers use the same terms and bands as direct deals;[^awspo] the buyer gets buying instructions so the purchase counts.[^macc]
- **By company type:** data infrastructure vendors sell through several clouds.[^cflt][^elastic]

**Common issues, root causes and fixes**

- **Private offers outside the deal desk:** fix: the same approval matrix. See [side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md).[^awspo]
- **Purchase doesn't count toward the commitment:** fix: send buying instructions.[^macc]
- **Margin surprise:** fix: price with the fee known.[^datadog25]

**Metrics teams usually watch**

- [Contract cycle time](../metrics/contract-cycle-time.md) for marketplace against direct deals.

## Metrics

- [Contract cycle time](../metrics/contract-cycle-time.md) and [security review cycle time](../metrics/security-review-cycle-time.md): the two clocks this area owns.
- [Close-date push rate](../metrics/close-date-push-rate.md) and [commit slip rate](../metrics/commit-slip-rate.md): unplanned reviews show up here first.
- [Sales cycle length](../metrics/sales-cycle-length.md): procurement can add three to four months to an enterprise deal, by one consultant's account.[^abel]
- [Deal desk turnaround time](../metrics/deal-desk-turnaround-time.md) and [non-standard deal share](../metrics/non-standard-deal-share.md): redlines add to both.

## Failure modes

- [Security review found late](../failure-modes/security-review-found-late.md): found after price is agreed; the deal slips.
- [Redlines on every deal](../failure-modes/redlines-on-every-deal.md): no size floor; legal becomes the bottleneck.
- [Stale pipeline left open](../failure-modes/stale-pipeline.md): deals stuck in procurement pushed again and again.
- [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md): close-plan and review fields left empty.
- [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md) and [booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md): negotiated terms never reach finance or billing.
- [Product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md): terms, DPA and security answers not ready.

## Auditor questions

- **PSC-Q01** For a large deal, walk me through the steps from the buyer saying yes to a signed contract. Who on their side has to agree?
  - Ask if: [Enterprise](../segments/enterprise.md), [Mid-market](../segments/mid-market.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Security review found late](../failure-modes/security-review-found-late.md), [Stale pipeline left open](../failure-modes/stale-pipeline.md)
- **PSC-Q02** Do you build a close plan or mutual action plan with the buyer? What steps does it list, and can a deal be in commit without one?
  - Ask if: [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Security review found late](../failure-modes/security-review-found-late.md), [Stage requirements that aren't enforced](../failure-modes/unenforced-stage-requirements.md)
- **PSC-Q03** When in a deal do you find out the buyer will run a security review or needs a DPA? Where is that recorded?
  - Listen for: [Security review found late](../failure-modes/security-review-found-late.md)
- **PSC-Q04** Who answers security questionnaires, how long do they take, and how much is reused from past answers?
  - Ask if: [Sensitive data](../segments/sensitive-data.md), [Enterprise](../segments/enterprise.md), [Data product](../segments/data-product.md), [API product](../segments/api-product.md), [Software platform](../segments/software-platform.md)
  - Listen for: [Security review found late](../failure-modes/security-review-found-late.md)
- **PSC-Q05** What security documents can a buyer get without asking? Do you have a SOC 2 report, ISO 27001 certificate or a trust centre?
  - Listen for: [Security review found late](../failure-modes/security-review-found-late.md)
- **PSC-Q06** What paper does each segment sign? Who can change the terms, and above what deal size?
  - Listen for: [Redlines on every deal](../failure-modes/redlines-on-every-deal.md)
- **PSC-Q07** Can reps add terms to an order form? What happens when they do?
  - Ask if: [Mid-market](../segments/mid-market.md), [SMB](../segments/smb.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [Redlines on every deal](../failure-modes/redlines-on-every-deal.md)
- **PSC-Q08** Which clauses are negotiated most? Is there a written playbook with fallback positions, and who can approve each?
  - Ask if: [Enterprise](../segments/enterprise.md), [Complex deal](../segments/complex-deal.md)
  - Listen for: [Redlines on every deal](../failure-modes/redlines-on-every-deal.md)
- **PSC-Q09** How long does a contract take from first draft to signature, by deal size? Do you measure it?
  - Listen for: [Redlines on every deal](../failure-modes/redlines-on-every-deal.md)
- **PSC-Q10** Do you have a standard DPA and a published sub-processor list? Who keeps them current?
  - Ask if: [Sensitive data](../segments/sensitive-data.md), [Data product](../segments/data-product.md), [API product](../segments/api-product.md)
  - Listen for: [Security review found late](../failure-modes/security-review-found-late.md), [Redlines on every deal](../failure-modes/redlines-on-every-deal.md)
- **PSC-Q11** How do negotiated terms reach finance, billing and onboarding after signature?
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md), [Booked deal differs from the contract](../failure-modes/booked-deal-differs-from-contract.md)
- **PSC-Q12** What vendor onboarding forms do buyers ask for, and who fills them in? Has a first invoice ever been held up by them?
  - Ask if: [Enterprise](../segments/enterprise.md), [Physical product](../segments/physical-product.md)
  - Listen for: [Security review found late](../failure-modes/security-review-found-late.md)
- **PSC-Q13** When you launch a new product, who checks whether the terms, DPA and security answers cover it?
  - Ask if: [Data product](../segments/data-product.md), [API product](../segments/api-product.md), [Software platform](../segments/software-platform.md)
  - Listen for: [Product launched before it can be quoted](../failure-modes/product-launched-before-quoting-ready.md)
- **PSC-Q14** When a self-serve customer grows and its procurement team asks for a contract or a security review, who handles it?
  - Ask if: [Product-led growth](../segments/plg.md), [Hybrid motion](../segments/hybrid-motion.md)
  - Listen for: [Security review found late](../failure-modes/security-review-found-late.md)
- **PSC-Q15** Do buyers ask to purchase through a cloud marketplace? Who creates private offers, and do they follow the deal desk's terms and bands?
  - Ask if: [Enterprise](../segments/enterprise.md), [Partner and channel](../segments/partner-channel.md)
  - Listen for: [Side terms agreed outside the deal desk](../failure-modes/side-terms-outside-deal-desk.md)

## Maturity rubric

- **0, none:** each deal is handled ad hoc. No standard paper or DPA; security questionnaires answered from scratch; legal sees every contract or none.[^unsourced]
- **1, basic:** standard terms and a standard DPA exist. A SOC 2 report or security summary can be sent on request. Reviews are found when the buyer sends them.[^unsourced]
- **2, defined:** paper is fixed by segment, with written size floors for redlines and customer paper. A trust page and trust centre exist. Qualification asks about security review and DPA.[^phrules][^gitstages][^phsales]
- **3, managed:** enterprise deals carry a close plan with every review dated. A playbook covers the most negotiated clauses with fallbacks and approvers. Contract and security review cycle times are measured by segment.[^sfcat][^wccterms]
- **4, optimised:** review and contract times are falling and forecast slips from procurement are rare. The answer library and playbook are updated from each quarter's deals. Legal, security and privacy sign off new products before launch.[^unsourced]

## Handoffs

Handoff rules and service-level conventions live on [handoffs](../connective/handoffs.md).

- **PSC-H01** Sales to security or trust team.
  - Trigger, owner and data: qualification shows a review is expected, or a questionnaire arrives; the rep raises it and the security team answers; buyer, deal size and stage, questionnaire type and file, due date, data processed and products in scope travel with it.[^unsourced]
  - Service level and failure signal: acknowledged in one business day, standard questionnaires answered within a week; failing when questionnaires arrive after commit or the security team learns of a deal from an urgent message.[^unsourced]
- **PSC-H02** Sales or deal desk to legal.
  - Trigger, owner and data: a redline or customer paper above the floor, or a clause outside the playbook; the deal desk routes and legal decides; the redlined document, deal size, clauses changed, playbook position requested and close-plan date travel.[^operator][^unsourced]
  - Service level and failure signal: playbook fallbacks decided at the deal desk the same day, as in the operator's practice, others by an agreed legal turnaround;[^operator] failing when legal reviews deals below the floor or contract cycle time grows.[^unsourced]
- **PSC-H03** Legal or privacy to the buyer (DPA and sub-processors).
  - Trigger, owner and data: a DPA request or a sub-processor change; legal or privacy owns it; the standard DPA, sub-processor list and agreed changes travel.[^gdpr]
  - Service level and failure signal: standard DPA sent the same day;[^unsourced] failing when DPAs are negotiated from scratch or customers aren't told of sub-processor changes.[^gdpr]
- **PSC-H04** Finance or RevOps to the buyer (vendor onboarding).
  - Trigger, owner and data: supplier forms arrive; finance owns them; tax forms, banking details, insurance certificates, supplier portal registration and purchase order requirements travel.[^gitproc]
  - Service level and failure signal: returned within a few business days;[^unsourced] failing when a first invoice is rejected or unpaid because the supplier isn't set up.[^gitproc]
- **PSC-H05** Procurement and review to the [closed-won handoff](closed-won-handoff.md).
  - Trigger, owner and data: signature; the rep, checked by the deal desk or RevOps; the signed contract and order form, terms version, every approved deviation, the DPA, security commitments made in answers, purchase order number and invoicing instructions travel.[^evolv]
  - Service level and failure signal: complete before the deal is marked won; failing when finance, billing or onboarding find terms they didn't know about.[^evolv][^mgi]
- **PSC-H06** Product to legal, privacy and security (new product).
  - Trigger, owner and data: a release is scheduled; product owns it, with RevOps coordinating launch readiness; what the product does, data processed, delivery method, pricing model and launch date travel.[^unsourced]
  - Service level and failure signal: sign-off before the first quote;[^unsourced] failing when the first deals on a new product wait for terms or security answers.[^gitdd]

## Evidence gaps

- **Buying groups:** from public summaries of paywalled Forrester surveys; method not visible.[^forr24][^forr26]
- **Review timings:** one public company's buy side and one consultant's self-reported "3–4 months".[^gitproc][^abel] No cross-company benchmark of seller-side review time.
- **Questionnaire effort and trust centres:** only a vendor article, its hours figure unsourced.[^csavanta] Nothing independent shows trust centres shorten reviews.
- **Contract cycle time:** only vendor figures, one unverifiable; see [contract cycle time](../metrics/contract-cycle-time.md).
- **AI contract terms:** one rating dataset, sample size not stated.[^codex]
- **Cloud marketplaces:** platform docs and one vendor survey; no independent data on speed.[^tackle]
- **Size floors:** three public examples from two companies plus the operator.
- **Playbook fallbacks, launch checklist, most handoff service levels, maturity levels 0, 1 and 4:** marked unsourced; no source gives them.
- **DPAs outside the EU and data-product licence terms:** not covered by a source page.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised. Includes the December 2026 follow-up interview.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitproc]: GitLab Handbook, "Procurement", modified 2026-11-04.
[^gitassure]: GitLab Handbook, "Customer assurance activities", modified 2026-11-04.
[^gitneg]: GitLab Handbook, "Sales guide to collaborating with legal", modified 2026-11-19.
[^gitstages]: GitLab Handbook, "Go to market" (opportunity types and stages), modified 2026-12-01.
[^gitdd]: GitLab Handbook, "Deal Desk", modified 2026-10-12.
[^gitorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^gitkpi]: GitLab Handbook, "Deal desk and order management KPI results", 2024-08-16.
[^gitwin]: GitLab Handbook, "Technical win", modified 2025-08-04.
[^phrules]: PostHog Handbook, "Contract rules", undated.
[^phsales]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^cpaper]: Common Paper, "Contract benchmark", second edition, 2024 (vendor).
[^wccterms]: World Commerce & Contracting, "Most negotiated terms", 2024.
[^wccmgmt]: Guyer and Cummins, World Commerce & Contracting, contract management whitepaper, 2025-08.
[^gdpr]: EU General Data Protection Regulation, Article 28, 2016.
[^sig]: Shared Assessments, "What's new in the 2025 SIG", 2024-10-31.
[^caiq]: Cloud Security Alliance, "What is CAIQ?", 2021-09-01.
[^sfcat]: Salesloft, "Defining sales forecast categories", 2021-12-20.
[^pocus]: Pocus, "Product-led sales AMA with Kyle Poyar", 2023-02-20.
[^atlassian]: Atlassian, F-1 registration statement, 2015.
[^slack]: Slack Technologies, S-1, 2019.
[^evolv]: Evolv Technologies, 10-K for fiscal 2025, filed 2026-03.
[^mgi]: MGI Research, "Revenue leakage", 2025-12-19.
[^jolt]: Dixon and McKenna, "Stop losing sales to customer indecision", Harvard Business Review, 2022-06-24.
[^sfappr]: Salesforce Trailhead, "Configure sales approval steps", undated.
[^snowflake]: Snowflake, 10-K for fiscal 2026, filed 2026-03-20.
[^larkin]: Larkin, "The cost of high-powered incentives", Harvard Business School working paper, 2013-02-20.
[^a16zcio]: Andreessen Horowitz, survey of 100 enterprise CIOs on gen AI, 2025-06-10.
[^aicaiq]: Cloud Security Alliance, AI-CAIQ v1.1.0, 2025-10-16.
[^codex]: Stanford CodeX, AI vendor contracts (TermScout data), 2025-03-21.
[^awspo]: AWS Marketplace docs, private offers, undated.
[^macc]: Microsoft Learn, "Azure consumption commitment benefit", 2025-10-24.
[^tackle]: Tackle, "2025 State of cloud GTM report", 2025-10 (vendor survey).
[^anthropic]: Anthropic, "Anthropic raises $30 billion Series G", 2026-02-12.
[^cflt]: Confluent, 10-K for 2025, filed 2026-02-11.
[^elastic]: Elastic, 10-K for the fiscal year ended 2026-04-30.
[^datadog25]: Datadog, 10-K for the year ended 2025-12-31.
[^forr24]: Forrester, "The State Of Business Buying, 2024", blog summary, 2024-12-04 (survey of more than 16,000 buyers).
[^forr26]: Forrester, "The State Of Business Buying" 2026, blog summary, 2026-01-21 (survey of nearly 18,000 buyers).
[^csavanta]: Vanta article on security questionnaires, republished by the Cloud Security Alliance, 2025-04-02 (vendor).
[^abel]: Jen Abel on Lenny's Podcast, "The ultimate guide to founder-led sales", 2024-11-24 (practitioner, self-reported).

[^gitlab-assure]: GitLab Handbook, Customer Assurance Activities.
