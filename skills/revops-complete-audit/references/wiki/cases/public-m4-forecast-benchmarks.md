---
type: Case Study
title: "M4 competition: Benchmarking time-series forecasts"
description: "The M4 researchers wanted comparable empirical evidence on forecasting approaches."
status: stable
tags: [case, public]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/m4-forecast-benchmarks.md }
x-revops-relations:
  - { rel: illustrates, to: /connective/revenue-forecasting.md }
  - { rel: illustrates, to: /connective/gtm-planning-quotas.md }
---

# M4 competition: Benchmarking time-series forecasts

## Situation

The M4 researchers wanted comparable empirical evidence on forecasting approaches.[^public-record]

## What was wrong

More sophisticated approaches needed to show an advantage against common benchmarks across many forecasting tasks.[^public-record]

## What changed

The competition compared point forecasts and intervals across 100,000 time series using common evaluation rules.[^public-record]

## Results

M4 published comparative performance within its own setup. Its outcomes do not establish the best method for an internal sales pipeline or justify transferring a published accuracy number.[^public-record]

## Lessons

**Check to apply.** Freeze data by cutoff, use repeated historical origins when feasible, and compare the same horizon against a simple benchmark such as last period or the same seasonal period. Report bias and interval coverage where applicable.

**Evidence boundary.** A primary experiment in one company and period. Its design and finding do not establish a target for another business.[^public-record]

[^public-record]: [Source notes and original publication](../sources/m4-forecast-benchmarks.md).
