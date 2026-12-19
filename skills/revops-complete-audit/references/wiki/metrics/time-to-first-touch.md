---
type: Metric
title: "Time to first touch"
description: "Time from a lead's hand-raise or MQL to the first real contact attempt by a rep, measured per intent tier."
status: stable
tags: [lead-lifecycle]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
x-revops-id: revops.marketing-demand.time_to_first_touch
x-revops-synonyms: ["speed to lead", "lead response time"]
x-revops-hint: "From the workable timestamp (hand-raise or MQL) to the first rep call, email or message, ignoring automated sends; median and share within SLA per intent tier, business hours only if the SLA says so."
x-revops-spec: { kind: duration, unit: hours, aggregation: median, stats: [median, share_meeting_target], clock: calendar, window: period, cohort: entered_in_period, grain: lead, excludes: [automated_activities], splits: [tier, owner, source], direction: lower_better }
sources:
  - { id: hbr, resource: /sources/hbr-2011-short-life-online-leads.md }
  - { id: insidesales, resource: /sources/insidesales-mit-lead-response-2007.md }
  - { id: pedguide, resource: /sources/pedowitz-sla-guide.md }
  - { id: ped2026, resource: /sources/pedowitz-sla-blog-2026.md }
  - { id: shoutex, resource: /sources/shoutex-marketing-sales-sla.md }
  - { id: workato, resource: /sources/workato-lead-response.md }
  - { id: gitsla, resource: /sources/gitlab-sales-development-sla.md }
x-revops-relations:
  - { rel: owned_by, to: /roles/sales-operations.md, note: "reports it; the SLA itself lives on the lead lifecycle page" }
  - { rel: measures, to: /connective/lead-lifecycle.md }
  - { rel: measures, to: /areas/sdr-bdr.md }
  - { rel: leading_indicator_of, to: /metrics/lead-stage-conversion-rate.md, note: "faster first contact goes with higher qualification rates (see the lead-response sources)" }
---

# Time to first touch

## Definition

The time between the moment a lead becomes workable (a hand-raise, or reaching MQL) and the first
contact attempt by a person: a call, email or message from a rep, not an automated email. This is
the wiki's working definition; the response-time studies below time the first attempt after a web
inquiry.[^hbr] The targets themselves are set on
[Lead lifecycle](../connective/lead-lifecycle.md).

## Formula

- Per lead: first rep activity timestamp minus the workable timestamp.
- Report the median and the share within the SLA, per intent tier (hand-raiser, other MQL).
- Exclude automated sends. Count business hours only if the SLA is written in business hours, and
  say so.

## When and how it is measured

Weekly, from the CRM's activity history, by tier, rep and source.

## Benchmarks

| Cohort | Value | Date and sample | Source | Evidence type |
|---|---|---|---|---|
| US companies' web leads | Trying within an hour: nearly 7x as likely to qualify as an hour later, 60x+ as likely as after a day | 2011; 1.25M leads at 42 companies | [^hbr] | research |
| US companies sent a test lead | 37% replied within an hour, 23% never; responders averaged 42 hours | 2011; audit of 2,241 companies | [^hbr] | research |
| Six companies' web leads | Odds of contact 100x lower at 30 minutes than at 5; odds of qualifying 21x lower (odds ratios) | 2007; 15,000+ leads, 100,000+ calls | [^insidesales] | vendor |
| B2B companies sent demo requests | 1 of 114 emailed within 5 minutes, none called within 5; average email 11h54m; 31% called, averaging 14h29m | 2026; 114 companies | [^workato] | vendor |
| Same, by tooling | With a routing tool 3h32m on average; without, nearly 13 hours | 2026; 114 companies | [^workato] | vendor |
| GitLab (target) | New MQLs within 2 working hours; inbound replies within 8; lower priority 24 hours or 2 days; ≤10% of tasks past due | 2026 handbook | [^gitsla] | company |
| Consultancy and vendor templates (targets) | Hot 15 minutes, standard 2 business hours;[^pedguide] demo requests 4 hours, other MQLs 24 hours;[^ped2026] high intent within 1 business hour[^shoutex] | 2026 and undated | see notes | vendor |

The 2011 42-hour figure is an old average among companies that replied, not a current median.[^hbr]

## What good looks like

- A written SLA sets response times per intent tier, fastest for hand-raisers.[^pedguide][^shoutex]
- Hand-raisers are contacted within an hour, where research found the biggest gain.[^hbr]
- Routing is automated; tooled teams replied about four times faster in one vendor audit.[^workato]
- The SLA is reviewed quarterly, with consequences for both sales and marketing.[^ped2026]
- **By company type:** a written, signed SLA is needed above about 20 salespeople;[^ped2026] another guide says at the first SDR or sales hire.[^shoutex]

## Pitfalls

- Measuring from lead creation rather than from MQL penalises leads that took weeks to qualify.
- A logged "attempt" that was an automated email flatters the number.
- Odds ratios from the 2007 study are often restated as conversion rates; they aren't.[^insidesales]

[^hbr]: Oldroyd, McElheran and Elkington, "The Short Life of Online Sales Leads", Harvard Business Review, March 2011.
[^insidesales]: Elkington (InsideSales.com) with Oldroyd (MIT), "Lead Response Management Study", October 2007 (vendor summary).
[^pedguide]: The Pedowitz Group, "What SLAs should exist between sales and marketing", undated.
[^ped2026]: The Pedowitz Group, "How to write a sales and marketing SLA", 2026-04-23.
[^shoutex]: ShoutEx, "Marketing and sales SLA", data checked 2026-09-26.
[^workato]: Workato, "B2B lead response times across 114 companies", 2026-03-19 (vendor).
[^gitsla]: GitLab Handbook, sales development response targets, modified 2026-12-01.
