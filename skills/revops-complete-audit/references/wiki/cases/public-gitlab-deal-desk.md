---
type: Case Study
title: "Public case: GitLab's published deal desk process and its service levels"
description: "How GitLab runs its deal desk in the open: case-based intake, written service levels, approval rules and quarterly results against target, including a missed quarter."
status: stable
tags: [case, public, deal-desk]
x-revops-case-profile: { size: enterprise, offering: software-platform, complexity: complex-deal, ownership: public, era: 2023 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: gitkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: gitorder, resource: /sources/gitlab-order-processing.md }
  - { id: gitstages, resource: /sources/gitlab-handbook-gtm-stages.md }
  - { id: gitsys, resource: /sources/gitlab-sales-systems.md }
x-revops-relations:
  - { rel: illustrates, to: /areas/deal-desk.md }
  - { rel: illustrates, to: /connective/handoffs.md }
  - { rel: illustrates, to: /failure-modes/side-terms-outside-deal-desk.md }
  - { rel: illustrates, to: /failure-modes/sla-breaches-not-tracked.md }
  - { rel: illustrates, to: /failure-modes/redlines-on-every-deal.md }
  - { rel: illustrates, to: /metrics/deal-desk-turnaround-time.md }
  - { rel: illustrates, to: /metrics/booking-accuracy.md }
---

# Public case: GitLab's published deal desk process and its service levels

This is a public case. Every fact comes from GitLab's public handbook. It is the company's own description of its process and results.

## Situation

GitLab publishes its sales operations handbook, including how its deal desk works. Sellers raise requests to the deal desk, from basic quotes to complex deals, and order management approves or rejects closing opportunities.[^gitdd] The deal desk also produces a monthly bookings report and has month-end close duties.[^gitdd]

## What was wrong

The handbook reports results against its own targets, including a miss:

- Deal desk case resolution has a 6-hour target. In one quarter the average was 8 hours 16 minutes over 12,278 cases, missing the target.[^gitkpi]
- The handbook does not describe an earlier state. Its rules do show the gap it closes: GitLab requires requests to go through a support case on the opportunity, not direct messages, so no request or approval sits outside the record.[^gitdd]

## What changed

The handbook sets out the rules that the desk runs on:

- **Intake:** every request is a support case on the opportunity.[^gitdd]
- **Service levels:** a response within 6 business hours, with escalation of unresolved requests at 24 hours. Resolution targets run from 8 hours for a basic quote to 48 hours for complex requests. Targets assume the request is complete.[^gitdd]
- **Cut-off:** complex requests sent after about 4pm local time are picked up the next business day, except at month and quarter end. Current-quarter and revenue requests take priority at those times.[^gitdd]
- **Standards:** net 30 is the standard payment term. Other terms must show on the quote and need approval under the approval matrix. Ramp deals whose periods aren't 12 months are non-standard.[^gitdd]
- **Approval before the quote goes out:** discounts and unusual payment terms are approved before a quote is sent, and a changed quote is approved again. Requests carry the reason for the discount, the previous discount and what the company gets in return.[^gitorder]
- **Where legal effort goes:** standard terms can't be changed below $25,000, and the customer's own paper is only considered above $100,000.[^gitstages]
- **Future features:** a deal that depends on a future product release needs approval from several stakeholders, including executives, before legal drafts contract language.[^gitdd]
- **Order review:** order management approves or rejects closing opportunities within 12 business hours.[^gitdd]
- **System changes:** every CRM change starts as an issue, is built and tested in a sandbox, signed off by the person who asked for it, and shipped in a weekly release.[^gitsys]

## Results

- In another quarter, case resolution averaged 4 hours 15 minutes against the 6-hour target, over 9,339 cases.[^gitdd]
- Opportunity approval accuracy has a target of 95% of opportunities approved by finance without rejection. One quarter reached 95.64%, with 137 rejections.[^gitkpi]
- These are GitLab's own published figures. They show the targets being met in some quarters and missed in others, not a before-and-after change.

## Lessons

- Publish the service levels and measure them every quarter, including the quarters you miss.[^gitkpi]
- Put every request on the record, tied to the opportunity, so approvals can be audited.[^gitdd]
- Use deal-size floors to decide where legal effort goes, rather than negotiating every contract.[^gitstages]
- Measure accuracy as well as speed. A fast desk that sends deals back to be fixed is not fast.[^gitkpi]
- Templates to reuse: [Deal desk intake form and SLA](../templates/deal-desk-intake-form.md) and [Discount approval matrix](../templates/discount-approval-matrix.md).

## How it transfers

- **What carries over:** Every deal-desk request goes through a case on the opportunity, with written response and resolution targets, and results against those targets are published each quarter, including misses.[^gitdd][^gitkpi]
- **What was specific to this case:** GitLab is a large, sales-led company selling to enterprises, handling over 12,000 deal-desk cases in a quarter, with legal thresholds of $25,000 and $100,000 set for its own deal sizes.[^gitdd][^gitkpi][^gitstages]
- **For a smaller or differently priced company:** Keep, for a company with a few hundred deals a quarter, the case-on-the-opportunity rule and one response target, set the legal-review floor near its own median deal size, and count finance rejections as well as turnaround.

[^gitdd]: GitLab Handbook, Deal Desk.
[^gitkpi]: GitLab Handbook, deal desk and order management KPI results.
[^gitorder]: GitLab Handbook, sales order processing.
[^gitstages]: GitLab Handbook, go-to-market resources (opportunity types and stages).
[^gitsys]: GitLab Handbook, sales systems change management.
