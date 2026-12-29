---
type: Source
title: "Google Document AI: evaluate performance and the Document reference"
description: "Google Cloud documentation on confidence thresholds and page anchors for extracted fields (undated)."
status: stable
tags: [source, contracts]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://docs.cloud.google.com/document-ai/docs/evaluate
x-revops-published: "undated"
x-revops-read: "2026-12-29"
x-revops-evidence: vendor
x-revops-licence: "All rights reserved; summarised only"
---

# Google Document AI: evaluate performance and the Document reference

## What it is

Developer documentation for Google's document extraction service, with the REST Document reference.

## What it supports

- Each extracted field carries a confidence from 0 to 1, a text anchor and a page anchor, so a value can be traced to where it was found.
- Raising the confidence threshold generally raises precision and lowers recall: it trades wrong values for missed ones rather than removing errors.

## Limits and bias

- Vendor documentation with no error rates.
