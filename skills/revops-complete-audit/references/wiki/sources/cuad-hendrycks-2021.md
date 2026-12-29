---
type: Source
title: "CUAD: the Contract Understanding Atticus Dataset"
description: "Hendrycks et al.'s lawyer-labelled dataset of clause types in commercial contracts (NeurIPS 2021)."
status: stable
tags: [source, contracts]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-29T00:00:00Z" }
resource: https://arxiv.org/abs/2103.06268
x-revops-published: "2021-03-10"
x-revops-read: "2026-12-29"
x-revops-evidence: research
x-revops-licence: "Dataset CC BY 4.0; paper arXiv licence, summarised only"
---

# CUAD: the Contract Understanding Atticus Dataset

## What it is

A research dataset and benchmark for finding clauses in contracts, published with The Atticus Project.

## What it supports

- Over 13,000 labels across 510 commercial contracts, labelled under experienced lawyers' supervision for 41 clause types.
- The task is to highlight the parts of a contract a person must review, so a clause span is the unit of evidence.
- Models of the time showed only early performance with much room to improve.

## Limits and bias

- 2021, before current language models; clause types lean to M&A diligence.
