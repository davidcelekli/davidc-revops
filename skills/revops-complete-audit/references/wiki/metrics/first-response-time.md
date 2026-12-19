---
type: Metric
title: "First response time"
description: "Time from a customer raising a support ticket to the first human reply, reported by support tier against that tier's target."
status: stable
tags: [customer-support]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.delivery-customer-success.first_response_time
x-revops-synonyms: ["FRT", "first reply time"]
x-revops-hint: "Ticket creation to first human reply; automatic acknowledgements do not count. Use business or calendar hours to match how each tier's target is written; report the median per tier plus the share answered within target."
x-revops-spec: { kind: duration, unit: business_hours, aggregation: percentile, stats: [median, share_over_target], clock: business_hours, window: period, cohort: created_in_period, grain: ticket, excludes: [spam_or_no_reply_tickets, duplicates, test_accounts], splits: [tier, contact_channel], direction: lower_better }
sources:
  - { id: phsupport, resource: /sources/posthog-customer-support.md }
  - { id: freshworks, resource: /sources/freshworks-cx-benchmark-2026.md }
  - { id: glkpi, resource: /sources/gitlab-deal-desk-kpis.md }
  - { id: klarna, resource: /sources/klarna-ai-2024.md }
  - { id: finmetrics, resource: /sources/intercom-fin-metrics-2026.md }
  - { id: brynjolfsson, resource: /sources/brynjolfsson-li-raymond-genai-at-work-2023.md }
  - { id: unsourced, resource: "needs a source", x-revops-evidence: none }
x-revops-relations:
  - { rel: measures, to: /areas/customer-support.md }
  - { rel: owned_by, to: /roles/customer-success-operations.md, note: "support operations, where it exists, often sits in CS ops" }
---

# First response time

## Definition

The time from when a customer raises a support ticket to the first reply from a person. Automatic
acknowledgements don't count.[^unsourced] It is reported per support tier, against the target that
tier was promised.[^phsupport]

## Formula

- Per ticket: time of first human reply − time the ticket was created.[^unsourced]
- Reported as the median per tier per month, plus the share of tickets answered within the tier's target.
- Business hours or calendar hours must match how the target is written; one company's targets count working days only.[^phsupport]
- Excluded: spam, duplicates merged into another ticket, and tickets raised by staff.[^unsourced]

## When and how it is measured

Weekly, from ticket timestamps in the help desk or CRM case object, split by tier and by channel,
because phone and chat run in minutes while email runs over an hour at the median.[^freshworks]

## Benchmarks

Vendor platform figures mix consumer and business support, so they are not a B2B norm. Note the
shape: enterprise customers wait longest at the median, yet the top 20% answer in minutes in every
size band.[^freshworks]

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| One product-led, usage-priced company | Targets of 72 hours (pay-as-you-go), 48 and 24 hours (two paid tiers), 8 hours (enterprise), working days | Undated handbook | PostHog[^phsupport] | company |
| Software and internet companies on one help-desk platform | Median about 30 minutes | 2026, vendor platform data | Freshworks[^freshworks] | vendor |
| SMB customer companies, same platform | Median 1h 4m 48s; top 20% 3m 29s | 2026 | Freshworks[^freshworks] | vendor |
| Mid-market, same platform | Median 54m 58s; top 20% 1m 44s | 2026 | Freshworks[^freshworks] | vendor |
| Enterprise, same platform | Median 1h 39m 54s; top 20% 5m 35s | 2026 | Freshworks[^freshworks] | vendor |
| By channel, same platform | Median phone 6m 25s, chat 17m 38s, email 1h 14m 10s | 2026 | Freshworks[^freshworks] | vendor |
| One fintech company's AI assistant | Resolution time from 11 minutes to under 2 (resolution, not first response) | First month, 2024 | Klarna[^klarna] | company |
| 5,172 chat agents at one software firm, with an AI reply assistant | 15% more issues resolved per hour on average; about 30% for less experienced agents | 2023–2024 field study; assist tool, not autonomous | Brynjolfsson et al.[^brynjolfsson] | research |
| One company's internal deal-desk cases | 6-hour resolution target; about 8 hours average over 12,278 cases | Fiscal 2023 (a resolution time) | GitLab[^glkpi] | company |

## What good looks like

- Each tier has a written target, and the report shows the median and the share within target for each.[^phsupport]
- Breaches are reviewed weekly with an owner, and missed targets are reported, not hidden, as GitLab does for its deal-desk cases.[^glkpi]
- The median sits near the top-20% band for the company's size on a comparable platform, or the gap is explained by a slower contractual target.[^freshworks][^phsupport]
- AI assistance is judged on human agents' throughput and quality, not only speed: in the one large field study, experienced agents gained little speed and saw small quality declines.[^brynjolfsson]

## Pitfalls

- One overall average hides that enterprise tickets wait as long as everyone else's.[^freshworks]
- Fast first replies that don't help move the problem to resolution time; watch both.[^freshworks]
- Business-hours and calendar-hours figures can't be compared.[^phsupport]
- **AI replies.** An AI agent answers instantly. Decide whether its reply counts as a first response, and report automation rate separately, as Intercom defines it.[^finmetrics]

[^phsupport]: PostHog Handbook, "Customer support", undated.
[^freshworks]: Freshworks, "Customer service benchmark report 2026", 2026 (vendor).
[^glkpi]: GitLab Handbook, "Deal desk and order management KPIs", fiscal 2023 data.
[^unsourced]: The maintainer's or the agent's reasoning; needs a source.
[^klarna]: Klarna, "Klarna AI assistant handles two-thirds of customer service chats in its first month", 2024-02-27.
[^finmetrics]: Intercom, "Update to Fin performance metrics", 2026-08-31.
[^brynjolfsson]: Brynjolfsson, Li and Raymond, "Generative AI at work", NBER/arXiv working paper, revised 2024-11 (one firm; assist tool, not autonomous agent).
