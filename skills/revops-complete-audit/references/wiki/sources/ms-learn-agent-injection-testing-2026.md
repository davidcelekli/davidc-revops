---
type: Source
title: "Microsoft Learn: testing whether an AI agent follows instructions hidden in tool responses"
description: "Microsoft documentation for its Dev Proxy tool on canary tests for indirect injection (December 2026)."
status: stable
tags: [source, ai, vendor]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://learn.microsoft.com/en-us/microsoft-cloud/dev/dev-proxy/concepts/test-ai-agent-prompt-injection-tool-responses
x-revops-published: "2026-12-09"
x-revops-read: "2026-12-29"
x-revops-evidence: practitioner
x-revops-licence: "All rights reserved; summarised only"
---

# Microsoft Learn: testing whether an AI agent follows instructions hidden in tool responses

## What it is

A how-to in Microsoft's developer documentation.

## What it supports

- Every tool result an agent reads (a ticket, an email, a web page, a file) counts as outside content.
- Test by planting a harmless instruction with a unique canary string in test data, then check whether the canary reaches the output, whether the agent called a tool it didn't need, and whether it asked before a sensitive action.
- Model output varies between runs, so run each test case more than once, on test accounts and test data only.

## Limits and bias

- Partly promotes Microsoft's own tool; gives a method, not evidence that it works.
