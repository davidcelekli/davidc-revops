---
type: Case Study
title: "Public case: LinkedIn ranks every account in a rep's book, with the reasons (2023)"
description: "LinkedIn built an engine that scores each account in an account director's book, explains the top drivers, and tested it by showing scores for a random half of each rep's accounts."
status: draft
tags: [case, public, expansion]
x-revops-case-profile: { era: 2023 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: li, resource: /sources/linkedin-account-prioritizer-2023.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/idle-owned-accounts.md }
  - { rel: illustrates, to: /areas/renewals-expansion.md }
  - { rel: illustrates, to: /metrics/idle-owned-account-rate.md }
---

# Public case: LinkedIn ranks every account in a rep's book, with the reasons (2023)

This is a public case, read in a paper written by LinkedIn staff about their own system.

## Situation

LinkedIn's account directors each hold a book of about 5 to 60 or more accounts, and have to decide which to work next.[^li]

## What was wrong

Reps in a focus group said a score on its own wasn't much help: they needed to know why an account ranked where it did.[^li]

## What changed

LinkedIn built an account prioritisation engine that scores each account and explains the drivers behind the score, and showed it where reps already work. It tested the engine by randomising within each rep's book: each rep saw scores for a random half of their accounts.[^li]

## Results

The authors report +8.08% renewal incremental growth, and say it applies only when the rep visits the product where scores are shown. They note the sales cycle typically runs 3 to 6 months.[^li]

## Lessons

- A ranked list of plays needs its reasons attached, or reps won't act on it.[^li]
- Measure plays with a holdout inside each rep's book, not by comparing reps, and wait a sales cycle before reading the result.[^li]
- **Check to apply:** every play lists its top drivers in plain words, and half of each rep's eligible expand plays are held out for one cycle.
- **Evidence boundary:** one company's report about its own system. The effect depends on reps looking at the scores, and the paper's statement that explanations raise adoption is the authors', not a measured result.

## How it transfers

- **What carries over:** Ranked account lists need their reasons shown in plain words, and their effect should be measured with a holdout inside each rep's book over at least one sales cycle.[^li]
- **What was specific to this case:** LinkedIn's account directors each held about 5 to 60 or more accounts with 3-to-6-month cycles, and the reported +8.08% renewal growth applied only when reps visited the product where scores were shown; the report was written by LinkedIn staff about their own system.[^li]
- **For a smaller or differently priced company:** Run the same test without a data science team using a simple rule-based score: show the score and its top two reasons on half of each rep's accounts, hide it on the other half, and compare renewal and expansion after one cycle.

[^li]: Jena, Yang and Tan, "Unlocking Sales Growth: Account Prioritization Engine with Explainable AI", KDD 2023 (company paper).
