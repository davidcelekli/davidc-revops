---
type: Case Study
title: "Gainsight: Retrospective renewal signal analysis"
description: "Gainsight wanted to check whether the risks it tracked were associated with renewal."
status: stable
tags: [case, public]
x-revops-case-profile: { offering: software-platform, era: 2017 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/gainsight-renewal-signals.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/customer-success.md }
  - { rel: illustrates, to: /areas/renewals-expansion.md }
  - { rel: illustrates, to: /failure-modes/health-score-not-validated.md }
---

# Gainsight: Retrospective renewal signal analysis

## Situation

Gainsight wanted to check whether the risks it tracked were associated with renewal.[^public-record]

## What was wrong

Anecdotal risk categories could miss useful measures or capture accounts that had not yet reached a decision.[^public-record]

## What changed

The team selected customers with a renewal outcome and analyzed indicators observed in advance, including feature usage and active-user share.[^public-record]

## Results

The company reported associations for its own customers. This was retrospective and did not demonstrate prospective accuracy or intervention lift.[^public-record]

## Lessons

**Check to apply.** Freeze scoring inputs at a fixed lead time, report score coverage and missing data, and test on later matured cohorts. Evaluate the effect of acting on the score separately.

**Evidence boundary.** The company describes its own process and reported results. Independent outcome evaluation is unavailable in the source.[^public-record]

## How it transfers

- **What carries over:** Test a health or risk score against accounts whose renewal outcome is known, using indicators recorded before the decision, such as feature usage and active-user share.[^public-record]
- **What was specific to this case:** This was the company's own retrospective analysis of its own customers; it reported associations, not prospective accuracy or the effect of acting on the score.[^public-record]
- **For a smaller or differently priced company:** Check the sample first: a company with a few dozen renewals a year can compare renewal rates above and below one or two usage thresholds, but has too few outcomes to fit a model. A usage-priced company can test the change in consumption over the 90 days before renewal as its first indicator.

[^public-record]: [Source notes and original publication](../sources/gainsight-renewal-signals.md).
