---
type: Source
title: "Salesforce CPQ help: discount schedules and block pricing"
description: "Salesforce CPQ help documentation on Range and Slab discount schedules, bounds and block prices (undated PDF)."
status: stable
tags: [source, cpq, pricing]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://resources.docs.salesforce.com/rel1/doc/en-us/static/pdf/salesforce_cpq_help_doc.pdf
x-revops-published: "undated"
x-revops-read: "2026-12-29"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Salesforce CPQ help: discount schedules and block pricing

## What it is

Salesforce's CPQ help, read for the discount schedule and block pricing sections; with the Trailhead module 'Discounting Tools in Salesforce CPQ'.

## What it supports

- Range gives every unit the rate of the tier the quoted quantity reaches; Slab gives each band its own tier's discount.
- Upper bounds are not inclusive: to include units 5 to 10, the upper bound is 11.
- The quantity that picks the tier can be one line, the quote, a group, previously bought quantities (cross orders) or all products together.
- Trailhead example: 250 cards at $1.00 with 10% from 100 and 20% from 200 cost $200.00 under Range and $229.80 under Slab.

## Limits and bias

- Salesforce CPQ gets no new features; Revenue Cloud may differ.
