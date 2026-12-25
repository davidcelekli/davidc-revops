---
type: Case Study
title: "Public case: Wells Fargo keeps raising sales goals its own staff called unattainable (2002–2016)"
description: "Wells Fargo admitted that its Community Bank set sales plans seen internally as far above market opportunity, raised them through 2013 despite objections, and cut them mid-year without fixing them, until goals were scrapped in 2016."
status: draft
tags: [case, public, planning, quotas]
x-revops-case-profile: { size: enterprise, industry: "retail banking", era: 2010 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: wfsof, resource: /sources/doj-wells-fargo-statement-of-facts-2020.md }
  - { id: wfdoj, resource: /sources/fdic-oig-wells-fargo-3b-2020.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/quota-without-capacity.md }
  - { rel: illustrates, to: /failure-modes/comp-pays-wrong-behaviour.md }
  - { rel: illustrates, to: /metrics/quota-attainment.md }
  - { rel: illustrates, to: /connective/gtm-planning-quotas.md }
---

# Public case: Wells Fargo keeps raising sales goals its own staff called unattainable (2002–2016)

This is a public case, read in the statement of facts that Wells Fargo admitted as part of a 2020 criminal resolution. It is retail branch banking with product-count goals, not B2B quota setting, but the planning failure is the same.

## Situation

The Community Bank was Wells Fargo's largest unit, contributing more than half of company revenue from 2007 to 2016. Its strategy was to sell more products to existing customers, and branch staff were judged on the number of products sold.[^wfsof] Pay was tied to the same numbers: some executives' compensation depended on cross-sell growth, and employees earned incentive pay for products sold.[^wfsof]

## What was wrong

- From about 2002 to 2013 leadership approved sales plans calling for aggressive annual growth in basic products such as checking accounts and debit cards.[^wfsof]
- By about 2010, given existing product penetration, shifting demand, the economy and regulation, parts of the bank saw the plans as far too high to meet by selling products customers wanted. The gap between plan and market opportunity widened from 2010.[^wfsof]
- By 2012 regional executives were regularly objecting that the goals were too high. In October 2012 the Community Bank's group risk officer questioned why its head was putting together a plan "that we know isn't attainable".[^wfsof]
- Senior staff suggested in 2012 stopping incentive payments for accounts that never funded and debit cards never used; leadership did not fundamentally change the sales model.[^wfsof]
- Plans were still raised nearly every year through 2013. From 2012 goals were regularly lowered during the year as unachievable, and employees still largely missed the lowered goals.[^wfsof]

## What changed

The Community Bank eliminated product sales goals for its employees in 2016.[^wfsof]

## Results

- Unattainable goals and management pressure led thousands of employees to open unauthorized accounts and push products customers did not need.[^wfsof] Between 2011 and 2016 more than 23,000 employees were referred for sales-practices investigation and over 5,300 were terminated for sales ethics violations.[^wfsof]
- In February 2020 Wells Fargo agreed to pay $3 billion to resolve criminal and civil liability, including a three-year deferred prosecution agreement and a $500 million SEC civil penalty.[^wfdoj]

## Lessons

- Retroactive mid-year goal cuts are evidence that the plan was not built from capacity. If sellers still miss the lowered number, the plan is still too high.[^wfsof]
- When the people closest to the market say the number cannot be reached honestly, the question is what evidence the plan rests on: market opportunity, ramped capacity and past attainment.[^wfsof]
- **Check to apply:** for the last two plan years, list every mid-year quota reduction or relief, and the share of sellers who still missed the reduced number. Ask for the capacity model the original quota was built from.
- **Evidence boundary:** admitted facts about retail product goals and misconduct. They show plans set and raised above market opportunity despite objections. They don't give attainment rates, seller capacity figures or a rebuilt planning method.

## How it transfers

- **What carries over:** Repeated mid-year quota cuts, and sellers still missing the lowered number, show that a plan was not built from capacity and market opportunity.[^wfsof]
- **What was specific to this case:** This was a large bank's retail branch network with product-count goals and incentive pay for products sold, where unattainable goals led thousands of employees to open unauthorized accounts and ended in a $3 billion criminal and civil resolution.[^wfsof][^wfdoj]
- **For a smaller or differently priced company:** Run the same check at a smaller B2B company on two plan years: list every mid-year quota reduction and the share of reps who still missed the reduced number, and compare total quota with reps times ramped productivity from past attainment.

[^wfsof]: US Department of Justice, "Exhibit A: Statement of Facts" (Wells Fargo deferred prosecution agreement), 2020-02-21.
[^wfdoj]: US Department of Justice, "Wells Fargo Agrees to Pay $3 Billion to Resolve Criminal and Civil Investigations into Sales Practices", 2020-02-21 (read as reposted by the FDIC Office of Inspector General).
