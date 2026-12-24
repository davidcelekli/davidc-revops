---
type: Case Study
title: "Public case: Jackson, Mississippi residents report no water bills after a meter and billing rollout (2020)"
description: "Jackson's contract with Siemens, signed at the end of 2012, for new meters and a billing system was followed by residents reporting months or years without bills; the city sued and announced an $89.8 million settlement in 2020."
status: draft
tags: [case, public, billing, usage-based, revenue-leakage]
x-revops-case-profile: { model: usage-based, industry: "municipal water utility", ownership: public-sector, era: 2020 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: mfp, resource: /sources/mfp-jackson-siemens-settlement-2020.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/unbilled-usage.md }
  - { rel: illustrates, to: /metrics/unbilled-usage-rate.md }
  - { rel: illustrates, to: /areas/billing-collections.md }
  - { rel: illustrates, to: /connective/systems.md }
---

# Public case: Jackson, Mississippi residents report no water bills after a meter and billing rollout (2020)

This is a public case, read in a local news explainer. The account of what went wrong rests on residents' reports and the city's lawsuit claims, which Siemens disputed; no court ruled on them. It is a municipal water utility, not a software company, but the mechanism is the same: metered usage delivered and never invoiced.

## Situation

At the end of 2012 the City of Jackson signed a $90 million performance contract (reported as the January 2013 contract) with Siemens that included new water meters and a new automated water and sewer billing system.[^mfp]

## What was wrong

- Residents reported receiving no bills, sometimes for months or years. Others received inaccurate and unusually high bills, which they often did not pay.[^mfp]
- The city's lawsuit claimed Siemens had never successfully paired the two systems, meters and billing, before, and had used Jackson as a $90 million test case for an unproven system.[^mfp]
- The public works director reported 34,804 active accounts with balances over $100 more than 30 days in arrears, totalling $43,541,780.35.[^mfp] That figure is billed but unpaid; the report gives no figure for usage that was never billed.[^mfp]
- A councilman said the city's losses exceeded $60 million.[^mfp]

## What changed

The city sued Siemens and several subcontractors for more than $450 million.[^mfp] On 19 February 2020 the mayor announced an $89.8 million settlement with Siemens; Siemens said it disagreed strongly with the mayor's characterisation and that the settlement was not yet final.[^mfp] The report does not describe fixes to the meters or the billing system.[^mfp]

## Results

The report gives the settlement and the arrears but no measure of billing accuracy after the settlement.[^mfp]

## Lessons

- When the meter and the billing system are new together, the link between them is the risk. The city's central claim was that the two had never been made to work together before.[^mfp]
- Missing bills and wrong bills came together in this case, and wrong bills went unpaid, so lost revenue showed up partly as arrears rather than as unbilled usage.[^mfp]
- **Check to apply:** each billing period, count active metered accounts with usage recorded and no invoice issued, and accounts with no meter reading at all; any count above zero gets an owner and a date.
- **Evidence boundary:** a local news explainer drawing on the city's claims, officials' statements and residents' reports. It doesn't say how many accounts went unbilled or for how long, or which part of the system failed, and Siemens disputed the city's account.

## How it transfers

- **What carries over:** Where usage is metered, the link between the meter and the billing system is the risk, so count accounts with recorded usage and no invoice every period.[^mfp]
- **What was specific to this case:** A city water utility installed new meters and a new billing system together under one $90 million contract; the account of the failures rests on residents' reports and the city's claims, which Siemens disputed.[^mfp]
- **For a smaller or differently priced company:** Reconcile the usage export from the metering or product system against invoice lines each billing period; a usage-priced software company runs the same count on its usage records, and a seat-priced one compares active seats with billed seats.

[^mfp]: Seyma Bayram, Jackson Free Press (republished by Mississippi Free Press), "The Siemens Settlement, Explained", 2020-03-04 (news report).
