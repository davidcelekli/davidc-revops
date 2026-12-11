---
type: Source
title: "Kellblog: A fresh look at how to measure SaaS churn rates"
description: "Dave Kellogg on churn and retention definitions (Dec 2016, revised Mar 2017)"
status: stable
tags: [source, research-v2]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
resource: https://kellblog.com/2016/12/27/a-fresh-look-at-how-to-measure-saas-churn-rates
x-revops-published: "2016-12-27"
x-revops-read: "2026-12-11"
x-revops-evidence: practitioner
x-revops-licence: "All rights reserved; summarised only"
---

# Kellblog: A fresh look at how to measure SaaS churn rates

## What it is

Defines gross, net and account-level churn, ATR and ATR+ denominators, timing rules and cohort retention.

## What it supports

- Measure CSMs against ARR available to renew (ATR) at its value entering the period, including along-the-way upsell; ATR+ adds off-cycle accounts that shrink or churn.
- Account-level churn (expansion offsets shrinkage only within the same account) is the author's primary churn metric and ties to reported churn ARR.
- Don't remove ARR on a churn notice; count churn after the contract ends without renewal. A late renewal counts as renewed if the customer still uses the product and signals intent.
- Recognise non-payment churn when the receivable is written off, for example at 90 days past due.
- Build cohorts forward from the starting group to avoid survivorship bias; use ARR not MRR for enterprise SaaS; avoid bookings-based metrics such as TCV.
- In multi-product companies, each product leader owns that product's churn.

## Limits and bias

One executive's definitions; enterprise annual-contract lens.
