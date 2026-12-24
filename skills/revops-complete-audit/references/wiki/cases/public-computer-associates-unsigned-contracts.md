---
type: Case Study
title: "Public case: Computer Associates charged over software contracts signed after quarter end (1998–2000, charged 2004)"
description: "The SEC alleged Computer Associates kept its books open after quarter end and recognised over $3.3 billion from at least 363 software contracts not yet executed; the company settled and accepted responsibility."
status: draft
tags: [case, public, closed-won, revenue-recognition, enforcement]
x-revops-case-profile: { size: enterprise, offering: software-platform, industry: "software", ownership: public, era: 2004 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: sec, resource: /sources/sec-computer-associates-2004.md }
  - { id: litrel, resource: /sources/sec-computer-associates-litrel-2004.md }
  - { id: ca8k, resource: /sources/computer-associates-8k-2004-dpa.md }
  - { id: siebel, resource: /sources/siebel-q1-2005-computerworld.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/booked-deal-differs-from-contract.md }
  - { rel: illustrates, to: /metrics/booking-accuracy.md }
  - { rel: illustrates, to: /metrics/signed-paper-coverage.md }
  - { rel: illustrates, to: /areas/closed-won-handoff.md }
  - { rel: illustrates, to: /areas/finance-revenue-recognition.md }
---

# Public case: Computer Associates charged over software contracts signed after quarter end (1998–2000, charged 2004)

This is a public case, read in two SEC releases (a press release and a litigation release) and the company's own 8-K. The account of the practice is the SEC's allegations in its complaints. The company settled with the SEC and the Justice Department and, in its filing, refers to its acceptance of responsibility.

## Situation

Computer Associates sold software under licence contracts.[^sec] In September 2004 the SEC charged the company and former executives, including its former chief executive and its former head of sales.[^sec]

## What was wrong

- The SEC alleged that from 1998 to 2000 the company routinely kept its books open after quarter end, to record revenue from contracts executed after the quarter ended and so meet Wall Street's quarterly estimates.[^litrel]
- It alleged that from 1998 to 2000 the company prematurely recognised over $3.3 billion of revenue from at least 363 software contracts that the company, the customer, or both had not yet executed.[^litrel]
- It alleged the former head of sales took part in extending the fiscal quarters, instructed and allowed subordinates to obtain contracts after quarter end, and failed to alert the Finance or Sales Accounting departments that salespeople reporting to him were obtaining contracts with backdated signature dates.[^litrel]
- It alleged that properly recorded revenue in the fiscal 2000 quarters was inflated by about 25%, 53%, 46% and 22%.[^sec]

## What changed

The company entered a deferred prosecution agreement with the US Attorney's Office and a final consent judgment with the SEC.[^ca8k] It agreed to a $225 million restitution fund for shareholders and to an Independent Examiner who would review its practices, reporting to the prosecutors, the SEC and the board.[^ca8k][^sec] It agreed not to contradict its acceptance of responsibility in public statements.[^ca8k]

## Results

The SEC alleged that after the company substantially stopped the practice in the first quarter of fiscal 2001, it missed its earnings estimate and its stock price dropped over 43% in a single day.[^litrel] The SEC releases don't give the later results of the Independent Examiner's review.[^sec]

## Lessons

- A deal booked in a period must rest on a contract both parties signed in that period. A signature date typed onto the paper is not evidence of when it was signed; the time and route of the signed copy are.[^sec]
- The SEC's account names the gap between sales and the people who record revenue: sales accounting was not told how the contracts were being obtained.[^litrel] A booking review that only reads the paper, and not when it arrived, cannot see this.
- Contracts that miss the quarter-end signature are a forecast problem to report, not a booking to make. In April 2005 Siebel warned that its quarter fell short because it couldn't finalise some contracts in the last days.[^siebel]
- **Check to apply:** for every deal booked in the last week of a period, compare the signature date on the contract with the e-signature audit trail or the time the signed copy reached the company; list any deal where the paper arrived after period end.
- **Evidence boundary:** SEC allegations in a settled case about deliberate backdating at one company over 20 years ago. They show what the gap costs when exploited; they don't measure how often unsigned or late-signed deals are booked by mistake.

## How it transfers

- **What carries over:** A booking must rest on a contract both parties signed within the period, shown by when the signed copy arrived rather than the date typed on it; the SEC alleged at least 363 contracts were booked before they were executed.[^litrel]
- **What was specific to this case:** A listed software company selling licence contracts under pressure to meet Wall Street's quarterly estimates; the SEC alleged its head of sales took part and that Finance and Sales Accounting were not told about the backdated signatures.[^litrel]
- **For a smaller or differently priced company:** Run the check on every deal closed in the last five working days of each month or quarter, comparing the CRM close date with the e-signature completion time. A subscription or usage-priced company should also check that no contract start date or first invoice comes before the signature.

[^sec]: US Securities and Exchange Commission, press release 2004-134 on Computer Associates International, 2004-09-22.
[^litrel]: US Securities and Exchange Commission, Litigation Release No. 18891, Computer Associates International, Sanjay Kumar, Stephen Richards and Steven Woghin, 2004-09-22.
[^ca8k]: Computer Associates International, Form 8-K on the deferred prosecution agreement and final consent judgment, 2004-09-22.
[^siebel]: Computerworld, "Update: Siebel quarterly results come up short", 2005-04-05 (news report).
