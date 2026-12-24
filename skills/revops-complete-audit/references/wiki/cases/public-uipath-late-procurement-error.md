---
type: Case Study
title: "Public case: UiPath cuts guidance after large deals shrink, slip and hit a late procurement error (2024)"
description: "UiPath's first quarter fiscal 2025 call: large expansion deals closed smaller or slipped out of the quarter, one deal hit a procurement error late in the quarter, and management promised more deal scrutiny."
status: draft
tags: [case, public, forecasting, sales]
x-revops-case-profile: { offering: software-platform, complexity: complex-deal, industry: "automation software", ownership: public, era: 2024 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: uipath, resource: /sources/uipath-q1-fy2025-call.md }
  - { id: gitmedd, resource: /sources/gitlab-meddppicc.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/forecast-without-category-rules.md }
  - { rel: illustrates, to: /failure-modes/unenforced-stage-requirements.md }
  - { rel: illustrates, to: /connective/revenue-forecasting.md }
  - { rel: illustrates, to: /metrics/commit-evidence-coverage.md }
---

# Public case: UiPath cuts guidance after large deals shrink, slip and hit a late procurement error (2024)

This is a public case, read from the company's own transcript of its earnings call. It is management's account on the day of a guidance cut, not an internal post-mortem.

## Situation

UiPath sells automation software, with a large share of revenue from multi-year expansion deals at existing customers. On 29 May 2024 it reported its first quarter of fiscal 2025, lowered its outlook and announced a change of CEO.[^uipath]

## What was wrong

- Several large expansion opportunities closed at a smaller size than expected, or were pushed out of the quarter.[^uipath]
- In one deal, a procurement error happened late in the quarter.[^uipath]
- Management also named changes to the sales organisation and compensation earlier in the year.[^uipath]

## What changed

Management said it would improve execution, naming better sales linearity and more deal scrutiny, and set its guidance assuming the same deal variability would continue.[^uipath]

## Results

Guidance was lowered on the call. The transcript doesn't give the result of the new scrutiny; later quarters are outside this case.[^uipath]

## Lessons

- A procurement problem found in the last weeks of a quarter is a paper-process risk that was knowable earlier. A commit rule that asks who signs, what the paper path is and whether there is time to finish it surfaces that risk before the call.[^gitmedd]
- Size changes on large deals matter as much as slips: inspect what the buyer has agreed to buy, not only whether they will buy.[^uipath]
- **Check to apply:** for each commit deal, find the buyer's own words confirming the signer and the paper process, dated within the last two weeks.
- **Evidence boundary:** the transcript names one late procurement error. It doesn't say how many deals lacked paper-process evidence, or that a different review process would have changed the quarter.

## How it transfers

- **What carries over:** Ask, for each commit deal, who signs, what the paper path is and whether there is time to finish it in the quarter, and inspect the deal size as well as the close date.[^gitmedd][^uipath]
- **What was specific to this case:** UiPath relied on large multi-year expansion deals at existing customers and reported the miss on an earnings call, cutting guidance the same day it announced a change of CEO.[^uipath]
- **For a smaller or differently priced company:** Apply the paper-process questions, in a company with fewer and smaller deals, to any deal above its median size due to close in the last three weeks of the quarter, and record the buyer's confirmation of signer and process.

[^uipath]: UiPath, first quarter fiscal 2025 earnings call transcript, 2024-05-29 (company investor material).
[^gitmedd]: GitLab Handbook, MEDDPPICC, paper process questions (page modified 2026-04-28).
