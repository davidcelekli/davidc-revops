---
type: Template
title: "Weekly pipeline hygiene checklist and report spec"
description: "The weekly checklist RevOps runs before the forecast call, and the spec for each exception report it uses."
status: stable
tags: [template, pipeline, hygiene, cadence]
generated: { by: "agent/claude-opus-5-5", at: "2026-12-11T00:00:00Z" }
sources:
  - { id: revspire, resource: /sources/revspire-pipeline-hygiene.md }
  - { id: rcoop, resource: /sources/revopscoop-pipeline-hygiene.md }
  - { id: gongpush, resource: /sources/gong-close-date-pushes.md }
  - { id: hairball, resource: /sources/kellblog-rolling-hairball.md }
  - { id: weflow, resource: /sources/weflow-pipeline-health.md }
  - { id: pn, resource: /sources/pointnine-pipeline-reviews-2020.md }
  - { id: hsfc, resource: /sources/hubspot-forecast-tool.md }
x-revops-relations:
  - { rel: implements, to: /connective/pipeline-management.md }
  - { rel: implements, to: /connective/operating-cadences.md }
  - { rel: implements, to: /failure-modes/stale-pipeline.md }
  - { rel: implements, to: /failure-modes/forecast-call-on-stale-data.md }
  - { rel: implements, to: /failure-modes/reviews-without-actions.md }
  - { rel: implements, to: /metrics/close-date-push-rate.md }
  - { rel: implements, to: /metrics/crm-update-cutoff-compliance.md }
  - { rel: implements, to: /metrics/stage-field-completeness.md }
  - { rel: owned_by, to: /roles/sales-operations.md }
---

# Weekly pipeline hygiene checklist and report spec

## Purpose

Clean the pipeline before anyone forecasts from it. This template gives the weekly checklist, the exception reports RevOps prepares, and the CRM changes each exception must end in. The rules themselves live on [Pipeline management](../connective/pipeline-management.md); the meeting's place in the week is on [Operating cadences](../connective/operating-cadences.md). Recurring exceptions should become rules in the [Validation rule catalogue](validation-rule-catalogue.md).

## Template

### 1. Weekly checklist

| When | Step | Owner |
|---|---|---|
| Day 1, cutoff time ___ | Reps update every open deal: stage, amount, close date, next step, category | reps |
| Cutoff | Snapshot of open pipeline saved | RevOps (automated) |
| Cutoff + 1 hour | Exception reports run from the CRM | RevOps |
| Before review | Each manager reads their team's exceptions | managers |
| Review, 30–45 minutes | Only deals on an exception report are discussed | manager, reps, RevOps |
| End of review | Every exception closed by a CRM change or a dated task | reps |
| Before forecast call | Exception count re-run; remaining items listed | RevOps |

HubSpot can flag users who haven't updated their forecast within a set number of days (8 by default); that is a product setting, not a target.[^hsfc]

### 2. Exception report spec

| Report | Rule (defaults to adapt) | Fix expected |
|---|---|---|
| Past-due close date | close date before today, deal open | new date with reason, or close |
| Pushed this week | close date moved later | push reason and next step; push counter +1 |
| Pushed twice or more | push counter of 2 or more | manager review; lower the category until reconfirmed |
| Stale | no logged activity for ___ days | re-engage, correct the stage, or close |
| Stuck in stage | time in stage above the 75th percentile for won deals | re-qualify or close |
| Missing fields | required fields for the current stage blank | fill, or move the stage back |
| Stage and category mismatch | e.g. early stage in commit | correct one of them |
| Amount change | amount moved more than ___% this week | reason recorded |
| No next step | next-step field blank or dated in the past | add a dated next step, or close |
| Rolling large deal | large deal slipped two quarters | confirm timing with the customer, shrink or split |

Sources for the rules:

- A close date pushed twice or more is a warning sign: reconfirm with the champion and lower the category; no deal pushed more than twice without a manager review; no early-stage deal in commit; flag deals in a stage longer than the 75th percentile for won deals.[^revspire]
- Win rates fall once a close date is pushed by 30 days or more, and further when pushed into the next month or quarter (vendor data).[^gongpush]
- A stale deal in one vendor's rule: more than 1.5 times the average time for its stage and no activity for 14–21 days, with 48 hours to act before it goes to the manager.[^weflow]
- A large deal that has slipped two quarters is a suspected "rolling hairball"; the fix is a manager confirming timing with the customer, or making the deal smaller or splitting it.[^hairball]
- Deals with no next step are closed lost, in one investor's review method.[^pn]

### 3. Automations that shrink the list

- A scheduled flow moves overdue close dates out 30 days and adds one to a push counter.[^rcoop]
- Early-stage deals with no recent activity close automatically on last-activity date. If leaders resist this for later stages, send a warning email first and give managers an override checkbox.[^rcoop]

Changes to these automations go through the [Automation change-control checklist](automation-change-control-checklist.md).

### 4. Report header (one per report)

| Field | Fill in |
|---|---|
| Name and question it answers | ___ |
| Filter logic | ___ |
| Owner | ___ |
| Runs | weekly at cutoff + ___ |
| Grouped by | manager, then rep |
| Columns | deal, owner, stage, category, amount, close date, push count, last activity, rule broken |

## How to adapt

- **Short cycles (SMB, transactional):** automate most fixes and keep the meeting to what automation can't handle.
- **Enterprise:** longer stale windows and stage thresholds set from your own won-deal data, not from a fixed number of days.
- **Renewals and expansion:** run a separate list; renewals have a known date and different rules.
- **Small team:** one combined review is fine as long as the clean-up comes before the forecast.

## Pitfalls

- Walking every deal instead of the exceptions.
- Reps updating during the meeting because no cutoff is enforced.
- Agreed fixes that never reach the CRM.
- Thresholds copied from a blog rather than set from your sales cycle.
- The same exceptions every week, never turned into a validation rule.

[^revspire]: Revspire, pipeline hygiene rules, weekly checklist and metrics (vendor).
[^rcoop]: RevOps Co-op, 9 easy fixes for better pipeline hygiene.
[^gongpush]: Gong Labs, close date pushes (vendor).
[^hairball]: Dave Kellogg, detecting and eliminating the rolling hairball.
[^weflow]: Weflow, how to measure sales pipeline health (vendor).
[^pn]: Point Nine, sales forecasts and pipeline reviews, 2020.
[^hsfc]: HubSpot Knowledge Base, set up the forecast tool (vendor).
