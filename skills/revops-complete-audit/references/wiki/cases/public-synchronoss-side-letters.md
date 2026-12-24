---
type: Case Study
title: "Public case: Synchronoss books licence revenue while side letters change the deal (2016)"
description: "An SEC order and press release describe Synchronoss deals in 2016 where side letters and separately dated agreements meant the booked licence differed from what the customer had actually agreed, leading to a restatement of about $190 million."
status: draft
tags: [case, public, closed-won, revenue-recognition, enforcement]
x-revops-case-profile: { offering: software-platform, industry: "software and services for telecommunications companies", ownership: public, era: 2016 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: secpr, resource: /sources/sec-synchronoss-2022.md }
  - { id: order, resource: /sources/sec-synchronoss-bandini-order-2022.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/booked-deal-differs-from-contract.md }
  - { rel: illustrates, to: /failure-modes/quote-order-mismatch.md }
  - { rel: illustrates, to: /metrics/booking-accuracy.md }
  - { rel: illustrates, to: /areas/closed-won-handoff.md }
  - { rel: illustrates, to: /areas/finance-revenue-recognition.md }
---

# Public case: Synchronoss books licence revenue while side letters change the deal (2016)

This is a public case, read in an SEC press release and in one settled SEC order against a former salesperson. The facts are the SEC's findings in settled proceedings: neither the company nor the salesperson admitted or denied them, and the order's findings bind only that respondent.

## Situation

Synchronoss sold software and services to telecommunications companies.[^secpr] In the second quarter of 2016 it sought to bring revenue forward by turning existing multi-year SaaS arrangements into perpetual licences, with hosting and support agreed separately, because licence revenue could in some cases be recognised upfront while SaaS revenue is spread over the term.[^order]

## What was wrong

- **Terms agreed together, signed apart.** With Customer A, the licence was signed on 30 June 2016. The hosting and support agreements negotiated at the same time were executed in January 2017 and made retroactive to 1 July 2016.[^order]
- **Prices moved between documents.** Shortly before signature an employee switched the values between the licence and an audit services agreement, so the licence carried $6.15 million and the audit services $600,000. The total price to the customer did not change. Synchronoss recognised $5.25 million of licence revenue in the quarter.[^order]
- **A side letter outside the contract.** In late 2016 Synchronoss forecast a further, separate licence sale to Customer A. When Customer A said it would not close until 2017, a subcontractor that had never bought or resold the software signed a $3.6 million reseller agreement on 31 December 2016. The agreement showed no contingency. Side letters said the subcontractor need not pay until it resold the software and would be made whole for any loss. The salesperson told the auditor in early 2017 that he knew of no side letters.[^order]
- **Promises that never reached accounting.** For Customer B, a side letter sent by email promised that the hosting and services terms would not change before they were signed the next quarter; the $1.3 million licence was signed on 29 December 2016. Neither the side letter nor the hosting and services agreements were given to the accounting department when the revenue was recognised.[^order]
- The salesperson was entitled to a bonus tied to revenue on the reseller and Customer B deals; he did not receive it.[^order]

## What changed

In July 2018 Synchronoss restated its fiscal 2015 and 2016 results and selected 2013 and 2014 data, about $190 million of revenue in total, and reported material weaknesses in internal control over financial reporting.[^secpr] The revenue on the three deals above was reversed in the restatement.[^order] The SEC sources don't describe the company's process changes.[^secpr]

## Results

Without admitting or denying the findings, Synchronoss agreed to cease and desist and to pay a $12.5 million civil penalty, and several employees settled charges for taking part in at least one side letter arrangement.[^secpr] The salesperson in the order agreed to a $75,000 penalty.[^order]

## Lessons

- The signed contract is not the whole deal if other documents negotiated at the same time change payment, contingency or price. The SEC order puts the rule plainly: every material term of the arrangement counts, wherever it is written.[^order]
- A booking check that compares only the order form with the opportunity will miss terms in side letters, separately dated statements of work and emails. Finance needs every document exchanged in the negotiation, not only the one that is signed first.[^order]
- Each deal was shaped to land revenue in a quarter, and on two of them the salesperson's bonus was tied to the revenue.[^order]
- **Check to apply:** for each large deal closed in the last two weeks of a quarter, list every agreement, amendment, statement of work and side email with the same customer dated within 90 days either side, and confirm finance saw each one before the deal was booked.
- **Evidence boundary:** settled SEC findings about deliberate concealment in three deals. They don't show how common such mismatches were, and they say nothing about how Synchronoss changed its order review afterwards.

## How it transfers

- **What carries over:** Every document negotiated with a deal counts toward its terms, so finance needs the side letters, separately dated agreements and emails, not only the first contract signed.[^order]
- **What was specific to this case:** Synchronoss turned existing SaaS arrangements into perpetual licences to recognise revenue upfront, while side letters changed payment and contingency; it later restated about $190 million of revenue and paid a $12.5 million SEC penalty.[^order][^secpr]
- **For a smaller or differently priced company:** Collect, for each large deal booked in the last two weeks of a quarter, every agreement and side email with that customer within 90 days and confirm finance saw them; a subscription company that recognises revenue over the term should still look for side promises on payment, refunds or free periods.

[^secpr]: US Securities and Exchange Commission, "SEC Charges Synchronoss Technologies and Senior Employees" (press release 2022-101), 2022-06-07.
[^order]: US Securities and Exchange Commission, "In the Matter of Marc Bandini" (Exchange Act Release No. 95051), 2022-06-07.
