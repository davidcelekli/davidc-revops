---
type: Source
title: "Amazon Textract: best practices"
description: "AWS documentation on confidence scores and human review for extracted document text (undated)."
status: stable
tags: [source, contracts]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://docs.aws.amazon.com/textract/latest/dg/textract-best-practices.html
x-revops-published: "undated"
x-revops-read: "2026-12-29"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Amazon Textract: best practices

## What it is

Developer documentation for Amazon's document text extraction service.

## What it supports

- Each prediction carries a confidence score from 0 to 100.
- Where errors are costly, set a minimum confidence and send results below it for human review; processes making financial decisions may need 90% or more.
- Scan quality matters: at least 150 DPI, upright pages, no downsampling; irregular tables extract inconsistently.

## Limits and bias

- Vendor documentation with no error rates.
