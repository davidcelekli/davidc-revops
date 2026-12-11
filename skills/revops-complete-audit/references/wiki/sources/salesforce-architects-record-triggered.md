---
type: Source
title: "Salesforce Architects: record-triggered automation decision guide"
description: "A CRM vendor's guide to choosing and ordering automation tools on one object (live page)."
status: stable
tags: [source, operations]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
resource: https://architect.salesforce.com/docs/architect/decision-guides/guide/record-triggered
x-revops-published: "undated"
x-revops-read: "2026-12-11"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Salesforce Architects: record-triggered automation decision guide

## What it is

Architecture guidance published by Salesforce.

## What it supports

- Choose the tool by how much automation an object carries: low density suits flows; high density (more than about 30 automations, large record volumes) suits a coded trigger framework.
- Keep one entry point per object and don't mix tool types on it; the platform doesn't guarantee the order of several triggers.
- Several small flows in a set order beat one giant flow.
- Run tests and code analysis on changes and use source control.

## Limits and bias

- Vendor guidance about its own product.
