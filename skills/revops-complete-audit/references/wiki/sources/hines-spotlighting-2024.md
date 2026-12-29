---
type: Source
title: "Hines et al.: defending against indirect prompt injection with spotlighting"
description: "arXiv paper by Microsoft researchers on marking untrusted input so the model knows where it came from (March 2024)."
status: stable
tags: [source, ai]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://arxiv.org/abs/2403.14720
x-revops-published: "2024-03-20"
x-revops-read: "2026-12-29"
x-revops-evidence: research
x-revops-licence: "CC BY 4.0 (attribution required)"
---

# Hines et al.: defending against indirect prompt injection with spotlighting

## What it is

A research paper testing input transformations (delimiting, datamarking, encoding) that signal provenance to the model.

## What it supports

- A model sees one stream of text and can't tell which part came from which source; spotlighting gives it a continuous provenance signal.
- On GPT-family models, spotlighting cut attack success from over 50% to under 2% with little loss of task performance.

## Limits and bias

- The authors' own 2024 tests on one model family; a probabilistic defence, not shown to stop adaptive attackers.
