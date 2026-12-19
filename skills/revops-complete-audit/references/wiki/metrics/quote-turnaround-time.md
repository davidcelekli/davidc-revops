---
type: Metric
title: "Quote turnaround time"
description: "Time from a rep starting a quote to the quote being ready to send, including any approval wait."
status: stable
tags: [cpq, quoting]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.sales-deal-execution.quote_turnaround_time
x-revops-synonyms: ["quote cycle time"]
x-revops-hint: "Business hours from quote creation to ready to send, for quotes sent in the period; report median and 90th percentile by request type."
x-revops-spec: { kind: duration, unit: business_hours, aggregation: percentile, stats: [median, p90], clock: business_hours, window: period, cohort: sent_in_period, grain: quote, excludes: [drafts_never_sent, post_send_revisions], splits: [request_type], direction: lower_better }
sources:
  - { id: operator, resource: "operator interview, anonymised", x-revops-evidence: operator }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
  - { id: gitdd, resource: /sources/gitlab-deal-desk.md }
  - { id: lemkin, resource: /sources/saastr-confounding-discounting.md }
x-revops-relations:
  - { rel: measures, to: /areas/cpq-quoting.md }
  - { rel: owned_by, to: /roles/sales-operations.md, note: "the deal desk owns the approval-wait part" }
---

# Quote turnaround time

## Definition

The elapsed time from a rep creating a quote to the quote being approved (if needed) and ready to
send. Report it in two parts: building time, and approval wait. Approval wait is the deal desk's own
measure: see [Deal desk turnaround time](deal-desk-turnaround-time.md).

## Formula

- Numerator: business hours from quote creation to "ready to send", for quotes sent in the period.
- Denominator: quotes sent in the period.
- Split by request type, as one public deal desk sets separate business-hour targets for basic and
  complex requests.[^gitdd]
- Report the median and 90th percentile, and exclude drafts never sent and revisions the customer
  asks for after sending (count those as revisions per deal).[^unsourced]

## When and how it is measured

Weekly, from quote status timestamps in the quoting tool; it can't be measured for quotes made
outside the system. The operator watched the count of quotes waiting for approval alongside it.[^operator]

## Benchmarks

No published benchmark for full quote turnaround was found. Deal-desk response times are on
[Deal desk turnaround time](deal-desk-turnaround-time.md); contract time-to-sign on
[Contract cycle time](contract-cycle-time.md).

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One large, enterprise-leaning software company | resolution targets from 8 hours for a basic quote request to 48 hours for complex requests; targets assume the request is complete | handbook, modified 2026-10 | GitLab deal desk page[^gitdd] | company |
| Same company | complex requests after about 4pm local time picked up the next business day, except at month and quarter end | same | GitLab deal desk page[^gitdd] | company |
| Mid-market and enterprise, sales-led | non-standard approvals usually back the same business day | 2026 interview | operator[^operator] | operator |

## What good looks like

- Standard quotes need no one's help, because small standard discounts are automated and reps
  decide only within a small range.[^lemkin]
- Non-standard quotes clear approval within a stated service level, measured weekly.[^gitdd]
- Quotes waiting for approval are visible as a queue with their age.[^operator]
- **By company type:** enterprise and complex deals take longer because of more approvers and
  legal review, so the service level is set per segment.[^operator] Usage and data products with calculators should quote as fast as seat
  products; slow quotes there point to missing calculators.[^operator]

## Pitfalls

- Fast quotes aren't good if they are wrong; read alongside [Quote data integrity](quote-data-integrity.md).[^unsourced]
- Time spent before the quote exists (asking someone for a price in chat) is invisible to this
  metric, which is one reason to require requests through a case on the opportunity.[^gitdd]
- Published targets assume a complete request,[^gitdd] so say whether the clock starts at submission or at completeness.

[^operator]: Operator interviews, 2026-12-10 and 2026-12-11, generalised.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^gitdd]: GitLab Handbook, "Deal Desk", modified 2026-10-12.
[^lemkin]: Lemkin, "The confounding logic of discounting", SaaStr (practitioner), c. 2015.
