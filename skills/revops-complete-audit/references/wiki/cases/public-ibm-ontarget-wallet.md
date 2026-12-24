---
type: Case Study
title: "Public case: IBM estimates each account's wallet and moves sellers to it (2010)"
description: "IBM's OnTARGET and MAP tools found sales opportunities at existing accounts and non-customers, estimated each account's wallet, and moved part of the sales force to accounts with higher expected revenue."
status: draft
tags: [case, public, expansion]
x-revops-case-profile: { era: 2010 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: ibm, resource: /sources/informs-ibm-ontarget-edelman.md }
  - { id: law, resource: /sources/lawrence-2010-ibm-sales-productivity.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/unclear-expansion-ownership.md }
  - { rel: illustrates, to: /connective/icp-segmentation-territories.md }
  - { rel: illustrates, to: /metrics/expansion-headroom.md }
---

# Public case: IBM estimates each account's wallet and moves sellers to it (2010)

This is a public case, read in a professional society's prize fact sheet and the abstract of the paper behind it.

## Situation

IBM sold to a very large base of existing accounts and prospects, with sellers spread across them.[^ibm]

## What was wrong

Sellers' time didn't follow where the remaining spend was: the opportunity at each account wasn't estimated.[^ibm]

## What changed

OnTARGET identified sales opportunities at existing accounts and non-customers. MAP estimated each account's wallet, and IBM redeployed a subset of its sales resources to accounts with higher expected revenue.[^ibm]

## Results

The authors estimate the business impact at hundreds of millions of dollars a year.[^law]

## Lessons

- Headroom is the gap between what an account could spend and what it spends with you; estimate it per account before assigning plays.[^ibm]
- Moving effort to headroom is a capacity decision, made per seller, not a list handed out once.[^ibm]
- **Check to apply:** headroom is computed per account on named axes, and each rep's weekly plays point at the largest headroom with a first-party signal.
- **Evidence boundary:** a prize summary and an abstract. The impact is the authors' own estimate, and the authors were IBM staff.

## How it transfers

- **What carries over:** Estimate each account's wallet, find the gap to current spend, and move seller time toward accounts with the higher expected revenue; IBM's MAP tool did this and redeployed a subset of its sales resources.[^ibm]
- **What was specific to this case:** IBM sold to a very large base of existing accounts and prospects, and the impact of hundreds of millions of dollars a year is the estimate of authors who were IBM staff.[^ibm][^law]
- **For a smaller or differently priced company:** Without a modelling team, estimate wallet from one or two public proxies such as employee count or number of sites times a typical spend per unit, rank accounts by the gap to current spend, and check that each rep's top ten accounts by gap have an open opportunity or a planned play. A usage-priced company can use consumption by peer accounts of similar size as the wallet estimate.

[^ibm]: INFORMS, fact sheet on IBM's Edelman Prize entry (professional society).
[^law]: Lawrence et al., Interfaces 40(1), 2010, abstract (research).
