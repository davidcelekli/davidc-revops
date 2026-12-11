---
type: Source
title: "Salesforce Trailhead: validation rule best practices"
description: "A CRM vendor's guidance on writing validation rules (live page)."
status: stable
tags: [source, operations]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
resource: https://trailhead.salesforce.com/content/learn/modules/validation-rules/implement-best-practices
x-revops-published: "undated"
x-revops-read: "2026-12-11"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Salesforce Trailhead: validation rule best practices

## What it is

A Salesforce training module.

## What it supports

- Write clear error messages, show them on the field and give each rule a unique code.
- Cover one scenario per rule.
- Use functions that only fire on new or changed records, so old records don't block users.
- Use the prior value of a field to stop records moving out of a locked state such as closed won.
- Example rule: block a close date earlier than today, but only on new opportunities or when the close date is changed, so old records can still be edited.
- Best practices: one rule per scenario, a unique error code in the message, and the error shown on the field.

## Limits and bias

- Vendor guidance about its own product.
