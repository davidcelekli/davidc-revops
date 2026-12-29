---
type: Source
title: "Greshake et al.: compromising LLM-integrated applications with indirect prompt injection"
description: "The arXiv paper that introduced indirect prompt injection (February 2023)."
status: stable
tags: [source, ai]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://arxiv.org/abs/2302.12173
x-revops-published: "2023-02-23"
x-revops-read: "2026-12-29"
x-revops-evidence: research
x-revops-licence: "All rights reserved; summarised only"
---

# Greshake et al.: compromising LLM-integrated applications with indirect prompt injection

## What it is

A security research paper demonstrating attacks on applications that feed retrieved content to a language model.

## What it supports

- Attackers plant prompts in data likely to be retrieved and so attack an application remotely, without access to it.
- The attacks worked against real systems, including Bing's GPT-4 chat, and can steer which other tools or APIs the model calls.

## Limits and bias

- 2023 systems: models and defences have changed; proof-of-concept demonstrations, not counts of attacks in the wild.
