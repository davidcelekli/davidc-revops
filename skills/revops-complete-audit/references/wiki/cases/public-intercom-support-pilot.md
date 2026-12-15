---
type: Case Study
title: "Intercom: Narrow AI support pilot and escalation"
description: "Intercom wanted to meet growing support demand while improving coverage."
status: stable
tags: [case, public]
generated: { by: "agent/codex", at: "2026-12-15T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/intercom-support-pilot.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/customer-support.md }
  - { rel: illustrates, to: /failure-modes/untiered-support-load.md }
  - { rel: illustrates, to: /failure-modes/sla-breaches-not-tracked.md }
---

# Intercom: Narrow AI support pilot and escalation

## Situation

Intercom wanted to meet growing support demand while improving coverage.[^public-record]

## What was wrong

Its existing support commitments were already difficult to meet. Automation needed a controlled starting scope.[^public-record]

## What changed

It piloted on a subset of customers and began with high-volume informational requests, then expanded knowledge and human routing.[^public-record]

## Results

Intercom reports a substantial share of volume resolved by its system. Its example is self-reported, and the estimated staffing counterfactual is not independently verified.[^public-record]

## Lessons

**Check to apply.** Measure eligible ticket volume, genuinely resolved issues, repeat contacts and escalations. Audit human-response SLA using expired deadlines and hold expansion if service deteriorates in protected tiers.

**Decision gate to test locally.** Assign a named role to approve eligibility and escalation tracking, and another accountable role for any blocking economic calculation. Predefine the amount or precision of mature evidence required to expand. Hold the current scope if the guardrails fail or the result is still inconclusive.

**Evidence boundary.** The company describes its own process and reported results. Independent outcome evaluation is unavailable in the source.[^public-record]

[^public-record]: [Source notes and original publication](../sources/intercom-support-pilot.md).
