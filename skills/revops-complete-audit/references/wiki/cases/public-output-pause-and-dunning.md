---
type: Case Study
title: "Output: Subscription pause and failed-payment dunning"
description: "A music software subscription company wanted to retain customers facing different reasons for leaving."
status: stable
tags: [case, public]
x-revops-case-profile: { offering: software-platform, industry: "music software" }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: public-record, resource: /sources/output-pause-and-dunning.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/renewals-expansion.md }
  - { rel: illustrates, to: /areas/billing-collections.md }
---

# Output: Subscription pause and failed-payment dunning

## Situation

A music software subscription company wanted to retain customers facing different reasons for leaving.[^public-record]

## What was wrong

Payment failures and customers wanting a temporary break called for different treatment.[^public-record]

## What changed

Output extended its dunning window and offered pauses as an alternative to cancellation.[^public-record]

## Results

The vendor reports improved involuntary churn and customers returning from pause. It does not establish the effect of a win-back campaign on fully canceled customers.[^public-record]

## Lessons

**Check to apply.** Measure resumed paid subscriptions from pause separately from canceled-account reactivation and payment recovery. Use fixed windows and report persistence and margin after resumption.

**Evidence boundary.** The vendor took part in or sells into this workflow. Its customer account is evidence of the reported process. Outcomes and counterfactuals need independent verification.[^public-record]

## How it transfers

- **What carries over:** Treat failed payments and customers who want a break as different problems: a longer dunning window for the first, a pause option for the second, each measured separately.[^public-record]
- **What was specific to this case:** This was a music software subscription company, and the account is Recurly's case, which does not establish the effect on fully canceled customers.[^public-record]
- **For a smaller or differently priced company:** Run the same split at a company with annual contracts rather than monthly plans: count renewals lost to payment failure separately from customers who ask to stop, and track how many paused accounts resume paying within a fixed window, such as 90 days.

[^public-record]: [Source notes and original publication](../sources/output-pause-and-dunning.md).
