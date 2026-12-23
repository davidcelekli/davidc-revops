---
type: Case Study
title: "eBay: Paid-search incrementality"
description: "eBay needed to distinguish orders credited to search ads from orders caused by those ads."
status: stable
tags: [case, public]
x-revops-case-profile: { era: 2014 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/ebay-paid-search.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/marketing.md }
---

# eBay: Paid-search incrementality

## Situation

eBay needed to distinguish orders credited to search ads from orders caused by those ads.[^public-record]

## What was wrong

Customers already seeking eBay could click a paid result without changing their decision to buy.[^public-record]

## What changed

The researchers varied paid-search exposure through field experiments and examined differences across customer groups.[^public-record]

## Results

The study found no measurable short-term benefit from brand-keyword ads in its setting and reported heterogeneous response to other search ads. The results concern eBay and the study periods.[^public-record]

## Lessons

**Check to apply.** Define the holdout and eligible buyers before launch. Compare incremental orders or contribution within the same window, show uncertainty, and preserve prior customer status.

**Evidence boundary.** A primary experiment in one company and period. Its design and finding do not establish a target for another business.[^public-record]

## How it transfers

- **What carries over:** Orders credited to an ad are not the same as orders caused by it; a holdout that removes ad exposure for some eligible buyers measures what the ads actually add.[^public-record]
- **What was specific to this case:** A field experiment at eBay in its study periods, where customers already looking for eBay clicked paid results without changing their decision to buy, and brand-keyword ads showed no measurable short-term benefit.[^public-record]
- **For a smaller or differently priced company:** Pause brand-keyword ads in some regions or weeks and compare orders or sign-ups with the regions left running; a smaller company with few conversions needs a longer test window, and a sales-led company should compare pipeline created, not clicks.

[^public-record]: [Source notes and original publication](../sources/ebay-paid-search.md).
