---
type: Metric
title: "Close-date push rate"
description: "Share of open opportunities whose close date has moved out of its original month or quarter, or into the past."
status: stable
tags: [pipeline, sales]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.close_date_push_rate
x-revops-synonyms: []
x-revops-hint: "Of open opportunities now, the share whose current close date falls in a later period than their first committed close date; report past-due open deals (close date before today) as a separate share."
x-revops-spec: { kind: ratio, unit: percent, aggregation: ratio_of_counts, window: point_in_time, cohort: active_at_date, grain: opportunity, splits: [owner, stage], direction: lower_better }
sources:
  - { id: gongpush, resource: /sources/gong-close-date-pushes.md }
  - { id: sfval, resource: /sources/salesforce-opportunity-validation-rules.md }
  - { id: trailheadval, resource: /sources/salesforce-trailhead-validation-practices.md }
  - { id: rcoop, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: revspire, resource: /sources/revspire-pipeline-hygiene.md }
  - { id: khair, resource: /sources/kellblog-rolling-hairball.md }
  - { id: kthisnext, resource: /sources/kellblog-this-next-all-quarter-2021.md }
  - { id: ebsta24, resource: /sources/ebsta-benchmarks-2024.md }
  - { id: ebstagtm, resource: /sources/ebsta-pavilion-gtm-benchmarks-2025.md }
  - { id: gitcmr, resource: /sources/gitlab-commercial-manager-operating-rhythm.md }
  - { id: abel, resource: /sources/lenny-abel-founder-led-2024.md }
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
x-revops-relations:
  - { rel: measures, to: /connective/pipeline-management.md }
  - { rel: measures, to: /areas/sales.md }
  - { rel: reviewed_in, to: /connective/operating-cadences.md, note: "weekly pipeline hygiene review" }
  - { rel: leading_indicator_of, to: /metrics/commit-slip-rate.md, note: "deals pushed repeatedly are less likely to close in the period" }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "runs the push counter and the weekly exception report" }
---

# Close-date push rate

## Definition

Of open opportunities, the share whose close date has been pushed into a later month or quarter, plus the share whose close date is already in the past. Each move is counted, so pushes per deal can be reported too.[^rcoop]

## Formula

- **Pushed:** open opportunities whose current close date is in a later period than their first committed close date ÷ open opportunities.[^gongpush]
- **Past due:** open opportunities with a close date before today ÷ open opportunities.[^ebsta24]
- **Pushes per deal:** for example a scheduled flow that moves overdue dates out 30 days and increments a counter each time.[^rcoop]

## When and how it is measured

Weekly, by rep and stage, from close-date field history.[^revspire] Slips also show in the this/next/all-quarter view: this quarter's pipeline falls, next quarter's rises, and the total stays flat.[^kthisnext]

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| Opportunities analysed by one vendor | win rates fall once close dates move 30 days or more, and further when pushed into the next month or quarter | 2021; 13,439 opportunities | [^gongpush] | vendor |
| Mixed B2B | 44% of deals slipped; slipped deals' win rates fell 67%, especially when delayed more than 8 weeks | 2024; 4.2 million opportunities | [^ebsta24] | vendor |
| Same | 31% of opportunities past their close date | same | [^ebsta24] | vendor |
| Same | close date moved more than three times: win rates 77% lower | same | [^ebsta24] | vendor |
| Late-stage deals | slipping more than two months: win rates down 113% (relative, as the report states it) | 2025; 655,000 opportunities | [^ebstagtm] | vendor |
| Early-stage enterprise deals | procurement can add 3–4 months | 2024, one consultant's clients | [^abel] | practitioner |

No source gives a healthy push rate. The vendor figures agree on direction: every push lowers the chance of winning, and long or repeated pushes lower it most.[^gongpush][^ebsta24][^ebstagtm]

## What good looks like

- Close-date history is kept, so every open deal shows its first committed date and a push count.[^rcoop]
- No open deal has a close date in the past, and a validation rule, applied only to new or changed records, blocks new past dates.[^sfval][^trailheadval]
- A deal pushed twice has its date reconfirmed with the champion, and none is pushed again without a manager review.[^revspire]
- One operator also required a reason and next step with every push and moved a deal pushed out of the quarter to best case.[^operator]
- After the first month of a quarter, deals not in best case or commit move out of the quarter, as at GitLab.[^gitcmr]
- **By company type:** a large enterprise deal that slips two quarters is a suspect and three confirms it; the manager checks real timing with the customer, or shrinks or splits the deal.[^khair]

## Pitfalls

- Without close-date history, the original date is lost.[^rcoop]
- A rule that blocks past dates can push reps to invent new ones; pair it with a push count.[^trailheadval][^rcoop]

[^gongpush]: Gong Labs, "Your CRM close date isn't giving you the full picture", 2021-06-24 (vendor).
[^sfval]: Salesforce Help, "Sample opportunity management validation rules", undated.
[^trailheadval]: Salesforce Trailhead, "Implement best practices" (validation rules), undated.
[^rcoop]: RevOps Co-op, "9 easy fixes for better pipeline hygiene", 2025-05-13.
[^revspire]: Revspire, "Pipeline hygiene: rules, weekly checklist and metrics", updated 2026-10-27.
[^khair]: Kellogg, "Detecting and eliminating the rolling hairball", Kellblog, 2017-07-20.
[^kthisnext]: Kellogg, "Using this/next/all-quarter analysis to understand your pipeline", Kellblog, 2021-04-30.
[^ebsta24]: Ebsta and Pavilion, "B2B sales benchmarks 2024", 4.2 million opportunities, 2024-02 (vendor).
[^ebstagtm]: Ebsta and Pavilion, "GTM Benchmarks 2025", 655,000 opportunities across 387 companies, 2025 (vendor).
[^gitcmr]: GitLab Handbook, "Commercial sales manager operating rhythm", undated (CC BY-SA 4.0; ideas summarised, no text reused).
[^abel]: Lenny's Podcast, "The ultimate guide to founder-led sales", with Jen Abel, 2024-11-24 (self-reported from client work).
[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
