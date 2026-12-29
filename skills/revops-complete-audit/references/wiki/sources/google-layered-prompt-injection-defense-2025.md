---
type: Source
title: "Google: mitigating prompt injection with a layered defence"
description: "Google security blog on the layers it uses against indirect injection in Gemini (13 June 2025)."
status: stable
tags: [source, ai, vendor]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://security.googleblog.com/2025/06/mitigating-prompt-injection-attacks.html
x-revops-published: "2025-06-13"
x-revops-read: "2026-12-29"
x-revops-evidence: company
x-revops-licence: "All rights reserved; summarised only"
---

# Google: mitigating prompt injection with a layered defence

## What it is

A post by Google's GenAI security team.

## What it supports

- Emails, documents and calendar invites can carry hidden instructions to exfiltrate data or take rogue actions.
- Layers: injection classifiers, instructions around untrusted content telling the model to ignore commands in it, markdown and URL sanitisation, user confirmation for risky actions, and security notifications.

## Limits and bias

- Vendor self-report without measured rates.
