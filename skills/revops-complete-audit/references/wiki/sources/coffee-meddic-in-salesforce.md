---
type: Source
title: "Coffee: how to implement MEDDIC inside Salesforce"
description: "A sales-software vendor's build guide for MEDDIC fields, scoring and stage gates in Salesforce (April 2026, updated November 2026)."
status: stable
tags: [source, pipeline, methodology]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-10T00:00:00Z" }
resource: https://www.coffee.ai/articles/implement-meddic-in-salesforce
x-revops-published: "2026-04-30"
x-revops-read: "2026-12-10"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Coffee: how to implement MEDDIC inside Salesforce

## What it is

An article by Doug Camplejohn of Coffee, a sales software vendor.

## What it supports

- Fields on the opportunity: free text for metrics, decision criteria, decision process and pain; contact lookups for economic buyer and champion; and a status per element.
- Status values: not started, in progress, identified (the rep has heard it), validated (the buyer has confirmed it with evidence), at risk. Each status maps to points, and a total gives deal health.
- One hard gate: a validation rule blocks moving to proposal without an economic buyer and pain. Other stage moves get soft warnings. A bypass permission covers data loads.

## Limits and bias

- One vendor's design; the thresholds are the author's choice, not tested.
