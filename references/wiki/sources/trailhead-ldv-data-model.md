---
type: Source
title: "Design Your Data Model (Large Data Volumes)"
description: "Salesforce Trailhead module on data skew and large-volume data model design"
status: stable
tags: [source, deep-research]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
resource: https://trailhead.salesforce.com/content/learn/modules/large-data-volumes/design-your-data-model
x-revops-published: "undated"
x-revops-read: "2026-12-11"
x-revops-evidence: standard
x-revops-licence: "All rights reserved; summarised only"
---

# Design Your Data Model (Large Data Volumes)

## What it is

Platform vendor guidance on account, ownership and lookup skew.

## What it supports

- Data skew: more than 10,000 child records on one parent record
- Account skew example: parking unassigned contacts under one 'Unassigned' account; causes lock failures and slow sharing recalculation
- Ownership skew: if unavoidable, give the skewed owner no role
- Lookup skew has no dedicated detection tool; watch high-volume objects with concurrent writes
- External objects retrieve large external datasets on demand without copying into the org

## Limits and bias

Salesforce-specific platform limits.
