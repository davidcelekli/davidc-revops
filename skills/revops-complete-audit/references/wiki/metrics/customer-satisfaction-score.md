---
type: Metric
title: "Customer satisfaction score (CSAT)"
description: "Share of surveyed customers who rate a resolved support ticket as satisfactory, reported by tier and ticket type."
status: stable
tags: [customer-support, customer-success]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.customer_satisfaction_score
x-revops-synonyms: ["CSAT"]
x-revops-hint: "Satisfied responses (top two of five points) / all responses in the period; report the response rate beside it."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: period, cohort: closed_in_period, grain: survey_response, excludes: [spam_or_no_reply_tickets], splits: [tier, request_type], direction: higher_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: phsupport, resource: /sources/posthog-customer-support.md }
  - { id: freshworks, resource: /sources/freshworks-cx-benchmark-2026.md }
  - { id: glhealth, resource: /sources/gitlab-customer-health-scoring.md }
  - { id: klarna, resource: /sources/klarna-ai-2024.md }
  - { id: onramp, resource: /sources/onramp-2026.md }
  - { id: gartner, resource: /sources/cxtoday-gartner-self-service-2024.md }
  - { id: dixon, resource: /sources/dixon-freeman-toman-hbr-2010-effort.md }
  - { id: brynjolfsson, resource: /sources/brynjolfsson-li-raymond-genai-at-work-2023.md }
  - { id: lemkin13, resource: /sources/saastr-csm-hire-early-2013.md }
x-revops-relations:
  - { rel: measures, to: /areas/customer-support.md }
  - { rel: measures, to: /areas/customer-success.md }
  - { rel: reviewed_in, to: /connective/reporting-dashboards.md, note: "board and all-hands deck metric" }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "support operations, where it exists, often sits in CS ops" }
---

# Customer satisfaction score (CSAT)

## Definition

CSAT is the share of customers who say they were satisfied with a support interaction, asked in a
short survey after a ticket is resolved. It measures one interaction. [Net promoter score (NPS)](net-promoter-score.md), which
asks how likely the customer is to recommend the company, is a more holistic relationship measure,
and the Customer Effort Score (CES: how much effort the customer had to spend, rated 1–5) is a third
option.[^dixon] The operator's teams watched CSAT or NPS.[^operator]

Read CSAT as a service-quality score, not a loyalty forecast. In a study of more than 75,000
customers, satisfaction and loyalty barely related: 20% of "satisfied" customers intended to leave
and 28% of "dissatisfied" ones intended to stay. CSAT predicted loyalty poorly, NPS better, and CES
best in service interactions.[^dixon] One practitioner also calls NPS of little use as a CS metric.[^lemkin13]

## Formula

This is the wiki's working definition:[^unsourced]

- CSAT: satisfied responses (for example the top two points on a five-point scale) ÷ all responses, in the period.
- Report the response rate next to it: responses ÷ surveys sent.
- Excluded: tickets closed as spam, duplicates or with no customer reply.

## When and how it is measured

A survey goes out on each resolved ticket after a short delay; one company waits until the ticket
has been resolved for at least a day.[^phsupport] Responses are stored on the ticket and the account,
so they can feed the health score, as customer feedback does in one public company's score.[^glhealth]

## Benchmarks

No B2B benchmark by tier was found. The figures below use different scales and samples, so they
can't be ranked against each other.

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Software and internet companies on one help-desk platform | Median satisfaction 88.6% | 2026, vendor platform data, consumer firms included | Freshworks[^freshworks] | vendor |
| One fintech company's AI assistant | Satisfaction on par with human agents; resolution time from 11 minutes to under 2 | First month, 2024, company release | Klarna[^klarna] | company |
| Customers who began in self-service | 45% felt the company did not understand their needs | 2024, survey of 5,728 customers | Gartner via CX Today[^gartner] | research |
| Service customers, mixed B2B and B2C | 20% of satisfied customers intended to leave; 28% of dissatisfied intended to stay; 84% said expectations were not exceeded in their last interaction | 2010, more than 75,000 customers; CEB sold the CES method | Dixon et al.[^dixon] | research |
| After onboarding | Target 4.5 out of 5 or more (asserted, not measured) | 2026 | OnRamp[^onramp] | vendor |

## What good looks like

- Every resolved ticket gets one survey, after a set delay.[^phsupport]
- AI-handled and human-handled conversations get the same survey and are compared, as Klarna did.[^klarna]
- Self-service journeys are surveyed too, since ticket CSAT misses customers who gave up there.[^gartner]
- An effort question or a repeat-contact rate sits next to CSAT, because effort predicted loyalty better in service interactions.[^dixon]
- Where agents use AI assistance, CSAT is read with escalation requests: in one large field study, AI suggestions cut customers' requests to speak to a manager by almost 25%.[^brynjolfsson]

## Pitfalls

- Low response rates skew the score towards customers with strong views.[^unsourced]
- High CSAT does not mean customers will stay; satisfied customers still leave.[^dixon]
- CSAT and NPS are often mixed up; a low NPS usually reflects product or value, not one ticket.[^dixon]
- Agents can steer who gets surveyed; send surveys automatically on every resolved ticket.[^unsourced]

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^phsupport]: PostHog Handbook, "Customer support", undated.
[^freshworks]: Freshworks, "Customer service benchmark report 2026", 2026 (vendor).
[^glhealth]: GitLab Handbook, "Customer health scoring", undated.
[^klarna]: Klarna, "Klarna AI assistant handles two-thirds of customer service chats in its first month", 2024-02-27.
[^onramp]: OnRamp, "The state of onboarding 2026", undated (vendor survey of 161 onboarding and CS leaders).
[^gartner]: CX Today, "Only 1 in 7 customer service queries resolved with self-service, Gartner study finds", 2024-08-19.
[^dixon]: Dixon, Freeman and Toman, "Stop trying to delight your customers", Harvard Business Review, July-August 2010 (CEB sold the CES method).
[^brynjolfsson]: Brynjolfsson, Li and Raymond, "Generative AI at work", NBER/arXiv working paper, revised 2024-11 (one firm; assist tool, not autonomous agent).
[^lemkin13]: Lemkin, "Customer success managers: hire early and no squishy goals", SaaStr, c. 2013.
