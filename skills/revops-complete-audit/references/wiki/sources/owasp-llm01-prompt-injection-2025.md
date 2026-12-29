---
type: Source
title: "OWASP Top 10 for LLM Applications 2025: LLM01 Prompt Injection"
description: "The OWASP Gen AI Security Project's entry on prompt injection, direct and indirect, with mitigations (18 November 2024)."
status: stable
tags: [source, ai]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://genai.owasp.org/llmrisk/llm01-prompt-injection/
x-revops-published: "2024-11-18"
x-revops-read: "2026-12-29"
x-revops-evidence: standard
x-revops-licence: "CC BY-SA 4.0 (copyleft): summarised in our own words only, no text copied"
---

# OWASP Top 10 for LLM Applications 2025: LLM01 Prompt Injection

## What it is

The first entry in OWASP's 2025 list of risks for applications built on large language models.

## What it supports

- Indirect injection: content from outside sources such as websites or files changes the model's behaviour, on purpose or by accident.
- Injected text need not be visible to people, only parsed by the model.
- Mitigations: constrain the model, validate output formats in code, filter input and output, least privilege, human approval for high-risk actions, separate and label untrusted content, adversarial testing.
- It is unclear whether fool-proof prevention exists.

## Limits and bias

- A consensus document with no measured effect sizes.
- Licensed CC BY-SA 4.0: never copy its text into this wiki.
