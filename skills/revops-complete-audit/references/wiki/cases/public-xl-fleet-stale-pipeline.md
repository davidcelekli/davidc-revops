---
type: Case Study
title: "Public case: XL Fleet tells investors its CRM pipeline supports its forecast, and the SEC finds most of it speculative or stale (2023)"
description: "The SEC found in 2023 that over 90% of the $220 million sales pipeline XL Fleet promoted in its 2020 SPAC merger was speculative, including stale CRM entries, and that it never used the conversion rate it claimed."
status: draft
tags: [case, public, pipeline, forecasting]
x-revops-case-profile: { offering: physical-product, industry: "hybrid systems for commercial fleet vehicles", ownership: public, era: 2023 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: sec, resource: /sources/sec-spruce-power-xl-fleet-order-2023.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/stale-pipeline.md }
  - { rel: illustrates, to: /failure-modes/fixed-coverage-rule.md, note: "claimed a one-third conversion rate it never measured; reps told to build 3-5x the target" }
  - { rel: illustrates, to: /connective/pipeline-management.md }
  - { rel: illustrates, to: /metrics/pipeline-coverage.md }
---

# Public case: XL Fleet tells investors its CRM pipeline supports its forecast, and the SEC finds most of it speculative or stale (2023)

This is a public case, read in the SEC's settled order. The facts are the SEC's findings; the company neither admitted nor denied them.

## Situation

XL Fleet sold hybrid and plug-in hybrid systems for commercial fleet vehicles. In September 2020 it agreed to go public by merging with a SPAC, Pivotal Investment Corporation II, and the merger closed in December 2020.[^sec] From September 2020 to January 2021 the two companies said XL Fleet had a 12-month sales pipeline of over $220 million, which they said supported revenue growth from $21 million in 2020 to $75 million in 2021.[^sec] They also said management applied a historical conversion rate of one-third to the pipeline to project revenue, up to $1.4 billion by 2024.[^sec]

## What was wrong

- The SEC found over 90% of the $220 million was speculative: prospects with little or no contact, past customers with no stated interest, California customers XL Fleet could not legally sell certain products to, and stale opportunities that had not been updated.[^sec]
- Some entries were stale records created by salespeople who had been terminated in the first half of 2020, still counted in the pipeline.[^sec]
- Only about $20 million was existing sales or purchase orders as of August 2020, nearly 70% of it from two customers. Of the remaining $200 million, $194 million (97%) was weighted by the reps at 5% ($133 million) or 25% ($61 million).[^sec]
- The pipeline came from a CRM used to organise and motivate the sales team, not designed to project revenue.[^sec]
- XL Fleet did not use any historical conversion rate. Officers had told reps to build pipeline of three to five times a given annual revenue target, as a sales tool.[^sec]

## What changed

The order says the SEC considered remedial acts and cooperation, but it doesn't describe them or any change to how pipeline was kept.[^sec] By December 2022 the company, renamed Spruce Power, had sold or ceased the XL Fleet business.[^sec]

## Results

On 28 September 2023, without admitting or denying the findings, Spruce Power consented to a cease-and-desist order and an $11,000,000 civil penalty for violating antifraud, proxy and reporting provisions.[^sec]

## Lessons

- A CRM pipeline that nobody closes out is a motivation tool, not evidence. Entries owned by people who have left, and opportunities with no buyer contact, inflate the total until someone outside the sales team relies on it.[^sec]
- A coverage multiple or conversion rate is only as good as its history. Claiming a one-third conversion rate that was never measured turned an inflated pipeline into an inflated forecast.[^sec]
- **Check to apply:** before any pipeline figure leaves the sales team, list open opportunities owned by inactive users, with no logged buyer contact in the last 90 days, or at the lowest probability band, and show the total with and without them; then compare the conversion rate used with the measured rate from closed periods.
- **Evidence boundary:** settled SEC findings about a SPAC disclosure. The order names stale entries but does not size them apart from the other speculative opportunities, and it says nothing about the company's pipeline hygiene rules or what was fixed.

## How it transfers

- **What carries over:** Before a pipeline figure leaves the sales team, take out opportunities owned by people who have left or with no recent buyer contact, and use only a conversion rate measured on closed periods.[^sec]
- **What was specific to this case:** XL Fleet's pipeline was quoted to investors in a SPAC merger, came from a CRM built to organise and motivate reps, and reps were told to build three to five times their target.[^sec]
- **For a smaller or differently priced company:** Run the same check before each board or lender meeting in a private company: show the pipeline total with and without inactive-owner and no-contact opportunities, next to the conversion rate measured over the last four quarters.

[^sec]: US Securities and Exchange Commission, order in the matter of Spruce Power Holding Corporation (formerly XL Fleet), Release No. 33-11247, 2023-09-28.
