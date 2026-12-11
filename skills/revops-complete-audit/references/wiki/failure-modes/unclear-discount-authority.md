---
type: Failure Mode
title: "Unclear discount authority"
description: "Nobody can say in writing who may approve which discount or term, or the CRM doesn't enforce it, so discounts are set by whoever answers first and drift deeper at quarter end."
status: stable
tags: [deal-desk, pricing, approvals]
x-revops-severity: high
x-revops-effort: M
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: larkinwp, resource: /sources/larkin-hbs-wp-2013.md }
  - { id: larkin, resource: /sources/larkin-gaming-enterprise-software-2014.md }
  - { id: informs, resource: /sources/informs-central-pricing-2015.md }
  - { id: sfappr, resource: /sources/salesforce-advanced-approvals.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: posthog, resource: /sources/posthog-contract-rules.md }
  - { id: mgi, resource: /sources/mgi-revenue-leakage-2025.md }
  - { id: saastrdisc, resource: /sources/saastr-confounding-discounting.md }
  - { id: baker, resource: /sources/baker-marn-zawada-pricing-2010.md }
  - { id: revopscoop, resource: /sources/revopscoop-deal-desk-2025.md }
x-revops-relations:
  - { rel: occurs_in, to: /areas/deal-desk.md }
  - { rel: occurs_in, to: /areas/cpq-quoting.md }
  - { rel: signalled_by, to: /metrics/average-discount-by-band.md }
  - { rel: signalled_by, to: /metrics/non-standard-deal-share.md, note: "share of deals approved above the rep's band" }
  - { rel: fix_verified_by, to: /metrics/average-discount-by-band.md }
  - { rel: causes, to: /failure-modes/side-terms-outside-deal-desk.md, note: "when approval is unclear, terms get agreed informally" }
---

# Unclear discount authority

## What happens

A rep wants to give a discount or a special term. Nobody can point to a written rule that says how much the rep may give alone, and who must approve more. So the answer depends on who is asked, or on who replies first in a chat channel, as on a desk where the first free reviewer answers.[^operator]

The effects:

- **Discounts deeper than needed.** In one study, salespeople with pricing discretion gave larger discounts than needed. Central pricing earned about 20% more. The study was of a consumer auto lender, read as a press release, not of B2B software.[^informs]
- **Deeper discounts at quarter end.** At one enterprise software vendor, deals pulled into a quarter for commission reasons carried 6.2 percentage points more discount on average. Lower-than-needed prices cost an estimated 6–8% of revenue.[^larkinwp][^larkin] See [Compensation plan that pays for the wrong behaviour](comp-pays-wrong-behaviour.md).
- **Leakage.** One analyst firm names bypassed approvals as a cause of revenue lost between quote, contract and billing.[^mgi]
- **Lost profit.** For the largest public companies, a 1% price change moves operating profit about 8.7%; in one disguised manufacturer, uncontrolled discounts and allowances left about a quarter of orders below break-even.[^baker] A recurring discount recurs: $75K off a $200K deal is about $300K over four years.[^saastrdisc]

## Signal

- Nobody can produce the approval matrix (who approves what, by discount level and term).[^unsourced]
- Approvals happen in chat or email and leave no record on the quote or opportunity; hard-to-reach approvers and unautomated approvals are a practitioner's triggers for a formal desk.[^revopscoop]
- The average discount rises in the last weeks of the quarter.[^larkinwp]
- Many deals sit just under an approval threshold.[^unsourced]
- Approved quotes are edited after approval without a new approval.[^gitorder]

## How to check

- Ask DDK-Q01 and DDK-Q02 on [Deal desk](../areas/deal-desk.md). Ask for the written approval matrix and compare it with three recent approved deals.
- Pull closed-won deals for the last four quarters. Measure [average discount by band](../metrics/average-discount-by-band.md) by approval level, segment and week of the quarter, the cut where one study found the gap.[^larkinwp]
- Check whether the quoting tool blocks a quote above the rep's band until it is approved.[^gitorder]

## Fix

- **Write the matrix.** Set discount bands per approver, by segment, using the [discount approval matrix](../templates/discount-approval-matrix.md). A practitioner's order: bright-line rules first, then enforce them in CPQ, with reps deciding nothing outside a small range.[^saastrdisc] A published example from 2013: reps up to 20% off list; three management levels up to 30%, 40% and 60%; above that, the chief executive.[^larkinwp] A vendor training example: above 25% to the sales manager, above 50% to a senior vice president, legal in parallel.[^sfappr] One operator ran rep, then sales manager, then sales VP, with different bands for mid-market and enterprise.[^operator] These are examples, not benchmarks.
- **Tie discount to something the company gets.** A product-led company publishes a ladder: the discount rises with yearly spend, is only given for upfront payment, and adjusts for more years paid upfront or longer payment terms.[^posthog] Approval requests should state the reason, the previous discount and what the company gets in return.[^gitorder]
- **Enforce it in the quoting tool.** A quote above the rep's band can't be sent until approved, and an edited quote needs approval again.[^gitorder]
- **Give it teeth.** At one company, going beyond the levels without approval means the deal may not count towards quota.[^posthog]
- **Owner:** the deal desk or sales operations writes and maintains the matrix, often starting as part of one RevOps person's job;[^revopscoop] in one operator's chain the sales VP held the final say.[^operator]
- **Common snag:** large buyers wait for period end to ask for the biggest discount, 7–8 times in 10 in a practitioner's estimate. Automate small planned discounts, such as for annual prepayment.[^saastrdisc] Review the bands against actual discounts each quarter.[^unsourced]

## How to verify the fix

- Average discount by band stops rising in the last weeks of the quarter.[^larkinwp]
- Every discount above the rep's band has an approval record on the quote.[^gitorder]
- No quote is sent with a discount above its approval level.[^gitorder]

## What good looks like

- A written approval matrix names each approver and the discount and term each can approve, by segment.[^larkinwp][^operator]
- The quoting tool routes approvals and blocks sending until they are granted; edits re-trigger approval.[^gitorder]
- Each approval request states the reason, the previous discount and what the company gets in return.[^gitorder]
- Average discount is reviewed by band and by week of quarter at least quarterly.[^unsourced]
- **By company type:** product-led and SMB companies can publish a fixed ladder so reps need no approval inside it.[^posthog] Enterprise teams need more levels and a legal step for terms, as in one vendor's training example and one operator's chain.[^sfappr][^operator]

## Varies by segment

- **SMB and transactional:** fixed ladders and few exceptions work.[^posthog]
- **Enterprise and complex deals:** more levels, larger discounts and terms as well as price, so the matrix and its record matter more.[^larkinwp][^operator]
- **Usage-based:** the discount on committed credits and the overage price both need rules; one operator priced overage 40–50% above the committed credit price.[^operator]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^larkinwp]: Larkin, "The cost of high-powered incentives" (working paper), Harvard Business School, 2013-02-20.
[^larkin]: Larkin, "The cost of high-powered incentives: employee gaming in enterprise software sales", Journal of Labor Economics, 2014 (abstract).
[^informs]: INFORMS, press release on Phillips, van Ryzin and Şimşek's study of sales-force pricing discretion, 2015-08-13.
[^sfappr]: Salesforce Trailhead, "Configure sales approval steps", undated.
[^gitorder]: GitLab Handbook, "Sales order processing", modified 2026-12-01.
[^posthog]: PostHog Handbook, "Contract rules", undated.
[^mgi]: MGI Research, revenue leakage research note, 2025-12-19.
[^saastrdisc]: Lemkin, "The confounding logic of discounting", SaaStr (practitioner; estimates are the author's).
[^baker]: Baker, Marn and Zawada, "The payoff from investing in pricing capabilities", IndustryWeek, 2010 (consultants' analysis).
[^revopscoop]: RevOps Co-op, "Building a deal desk function in B2B", 2025-05-13 (practitioner).
