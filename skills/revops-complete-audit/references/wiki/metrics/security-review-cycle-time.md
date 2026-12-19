---
type: Metric
title: "Security review cycle time"
description: "Days from the buyer's security or vendor-risk request to the buyer's approval, and how early in the deal the request arrived."
status: stable
tags: [procurement, security]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.security_review_cycle_time
x-revops-synonyms: ["infosec review cycle time"]
x-revops-hint: "Calendar days from the buyer's review request to the buyer's written approval, not to the seller's completed answers; report median and 80th percentile and split seller time from buyer time."
x-revops-spec: { kind: duration, unit: days, aggregation: percentile, stats: [median, p80], clock: calendar, window: period, cohort: completed_in_period, grain: review, excludes: [lost_before_start], splits: [request_type], direction: lower_better }
sources:
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: gitproc, resource: /sources/gitlab-procurement.md }
  - { id: gitassure, resource: /sources/gitlab-customer-assurance.md }
  - { id: sig, resource: /sources/sig-2025.md }
  - { id: caiq, resource: /sources/csa-caiq.md }
  - { id: phsales, resource: /sources/posthog-sales-handbook.md }
  - { id: csavanta, resource: /sources/csa-vanta-security-questionnaires-2025.md }
x-revops-relations:
  - { rel: measures, to: /areas/procurement-security-review.md }
  - { rel: input_to, to: /metrics/sales-cycle-length.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "the request field and reporting; the security or trust team owns the answers" }
---

# Security review cycle time

## Definition

The time from the buyer's request for a security, privacy or vendor-risk review (a questionnaire, a report request or an assessment call) to the buyer's written approval. A companion measure, the late-find rate, records when in the deal the request arrived.[^unsourced]

## Formula

- Cycle time per review: buyer approval date minus request date, in calendar days; report the median and 80th percentile.[^unsourced]
- Seller time: request to the seller's completed answers. Buyer time: completed answers to approval. The split matters because one buyer starts its own review only once the questionnaire is complete.[^gitproc]
- Late-find rate: reviews requested after the deal entered commit or the contract stage ÷ all reviews in the period.[^unsourced]
- Group by type: trust-centre documents only, a standard questionnaire (SIG, CAIQ) or the customer's own, the three forms the operator met.[^operator]
- Exclude deals lost before the review started.[^unsourced]

## When and how it is measured

Per review, from a request record (a ticket or an opportunity field) owned by the security or trust team and linked to the opportunity. Reviewed monthly, and in the weekly pipeline review for open late-stage deals.[^unsourced]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One public company as buyer | supplier often takes 1–2 weeks to complete the questionnaire; security, compliance and privacy reviews then take 4–14 days each | handbook, 2026-11-04; one company's buy-side process | GitLab[^gitproc] | company |
| Questionnaire effort | 5–15 hours per questionnaire | 2025; vendor article, no source given for the figure | Vanta via CSA[^csavanta] | vendor |
| SIG questionnaire size (not a time) | SIG Lite 128 questions, SIG Core 627, full SIG 1,936 | 2024-10-31 | Shared Assessments[^sig] | standard |
| CAIQ questionnaire size (not a time) | CAIQ v4 261 questions; CAIQ-Lite 124 | 2021-09-01 | Cloud Security Alliance[^caiq] | standard |

No cross-company benchmark of seller-side security review time was found.

## What good looks like

- Every review has a request date, a completion date and an approval date, linked to the opportunity.[^unsourced]
- Most reviews are requested before commit, because qualification asks whether one is needed.[^phsales]
- Standard documents come from a trust centre without a call, so simple reviews close quickly.[^gitassure][^gitproc]
- Seller time is watched separately from buyer time.[^gitproc]

## Pitfalls

- The request date is lost when the questionnaire arrives by email to the rep. Log it on arrival.[^unsourced]
- Counting only from the seller's completed answers measures the buyer, not the seller's own delay.[^unsourced]

[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^gitproc]: GitLab Handbook, "Procurement", modified 2026-11-04.
[^gitassure]: GitLab Handbook, "Customer assurance activities", modified 2026-11-04.
[^sig]: Shared Assessments, "What's new in the 2025 SIG", 2024-10-31.
[^caiq]: Cloud Security Alliance, "What is CAIQ?", 2021-09-01.
[^phsales]: PostHog Handbook, "Product-led lead qualification" and "New sales", undated.
[^csavanta]: Chase Lee, Vanta, republished by the Cloud Security Alliance, "Why security questionnaires are a familiar but ineffective norm for assessing risk", 2025-04-02 (vendor).
