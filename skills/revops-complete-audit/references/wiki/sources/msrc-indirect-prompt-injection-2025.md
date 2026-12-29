---
type: Source
title: "Microsoft MSRC: how Microsoft defends against indirect prompt injection"
description: "Microsoft Security Response Center blog on where indirect injection comes from and its layered defences (29 July 2025)."
status: stable
tags: [source, ai, vendor]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://www.microsoft.com/en-us/msrc/blog/2025/07/how-microsoft-defends-against-indirect-prompt-injection-attacks
x-revops-published: "2025-07-29"
x-revops-read: "2026-12-29"
x-revops-evidence: company
x-revops-licence: "All rights reserved; summarised only"
---

# Microsoft MSRC: how Microsoft defends against indirect prompt injection

## What it is

A blog post by Microsoft's security response team describing the attack and the defences it uses in its products.

## What it supports

- Injected text can arrive in emails, shared documents or data returned by tools, needs no special format (a plain text file will do) and can be hidden.
- Impacts are data exfiltration and unintended actions, such as phishing links sent from the user's own account.
- Defences: hardened prompts and spotlighting of untrusted text, a classifier, deterministic permissions and blocked exfiltration paths, and a person approving actions (Outlook drafts, the user sends).
- Microsoft calls indirect injection one of the most widely used techniques in AI vulnerabilities reported to it.

## Limits and bias

- Vendor self-description that promotes its own products; no effectiveness figures.
